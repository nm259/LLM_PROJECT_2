"""
Agents for the research assistant, written as plain tool-calling loops.

We call the Groq model directly with tool_choice="auto". The model may call a
tool or answer in plain text, and both outcomes are handled. This replaces
smolagents, whose internal tool_choice settings caused repeated Groq errors.

Condition A: run_no_retrieval(question)  plain LLM baseline with no tools or corpus.
Condition B: run_single_agent(question)  one agent with search and read tools.
Condition C: run_manager(question)       manager that delegates to researcher and verifier.
"""
import json
import os
import time
from collections import deque
from datetime import datetime, timezone
from pathlib import Path

import litellm
from dotenv import load_dotenv

import tools

PROJECT_DIR = Path(__file__).resolve().parent
load_dotenv(PROJECT_DIR / ".env")

MODEL = "groq/openai/gpt-oss-120b"
MAX_REVISION_ROUNDS = 2
MAX_SEARCHES_PER_RUN = 2

# Groq free tier for openai/gpt-oss-120b, with a safety margin.
RPD_LIMIT_SAFE = 90
TPD_LIMIT_SAFE = 180_000
TPM_LIMIT_SAFE = 7_000
MIN_SECONDS_BETWEEN_CALLS = 12.0

# Tokens used by the current condition. run_one.py resets this before each condition.
USAGE = {"input": 0, "output": 0}


def reset_usage():
    USAGE["input"] = 0
    USAGE["output"] = 0


# Every tool call made during the current condition. run_one.py saves it to the trace.
CALL_LOG = []


def take_call_log():
    """Return and clear the tool-call log for the condition that just ran."""
    entries = list(CALL_LOG)
    CALL_LOG.clear()
    return entries


class DailyBudget:
    """Tracks requests and tokens per UTC day, saved to results/usage_log.json."""

    def __init__(self):
        self.path = PROJECT_DIR / "results" / "usage_log.json"
        self.path.parent.mkdir(exist_ok=True)
        self.window = deque()
        self.last_call_time = 0.0
        self.last_input_tokens = 2000
        self._load()

    def _today(self):
        return datetime.now(timezone.utc).date().isoformat()

    def _load(self):
        data = {}
        if self.path.exists():
            data = json.loads(self.path.read_text(encoding="utf-8"))
        if data.get("date") != self._today():
            data = {"date": self._today(), "requests": 0, "tokens": 0}
        self.data = data
        self._save()

    def _save(self):
        self.path.write_text(json.dumps(self.data, indent=2), encoding="utf-8")

    def status(self):
        return (f"requests today: {self.data['requests']}/{RPD_LIMIT_SAFE}, "
                f"tokens today: {self.data['tokens']:,}/{TPD_LIMIT_SAFE:,}")

    def before_call(self):
        if self.data["requests"] >= RPD_LIMIT_SAFE:
            raise RuntimeError(f"Daily request budget reached. {self.status()}. Resume tomorrow.")
        if self.data["tokens"] + self.last_input_tokens > TPD_LIMIT_SAFE:
            raise RuntimeError(f"Daily token budget reached. {self.status()}. Resume tomorrow.")

        now = time.time()
        wait = MIN_SECONDS_BETWEEN_CALLS - (now - self.last_call_time)
        while self.window and now - self.window[0][0] > 60:
            self.window.popleft()
        used = sum(tokens for _, tokens in self.window)
        if self.window and used + self.last_input_tokens > TPM_LIMIT_SAFE:
            wait = max(wait, 60 - (now - self.window[0][0]))
        if wait > 0:
            print(f"  [pacing] waiting {wait:.0f}s")
            time.sleep(wait)

        self.last_call_time = time.time()
        self.data["requests"] += 1
        self._save()

    def after_call(self, input_tokens, output_tokens):
        total = input_tokens + output_tokens
        self.data["tokens"] += total
        self.last_input_tokens = max(input_tokens + output_tokens, 500)
        self.window.append((time.time(), total))
        self._save()


BUDGET = DailyBudget()


def call_model(messages, specs=None, required=False):
    """One model call with pacing, budget checks, and retries for known Groq errors.

    When required is True, the model must call one of the tools offered, which stops it
    from calling a tool that has been removed (for example, search after the limit).
    """
    for _ in range(3):
        BUDGET.before_call()
        kwargs = {
            "model": MODEL,
            "messages": messages,
            "api_key": os.environ["GROQ_API_KEY"],
        }
        if specs:
            kwargs["tools"] = specs
            kwargs["tool_choice"] = "required" if required else "auto"
        try:
            response = litellm.completion(**kwargs)
        except Exception as error:
            text = str(error).lower()
            if "rate limit" in text or "ratelimit" in text or "429" in text:
                print(f"  [rate limit hit] {error}")
                print("  [rate limit hit] waiting 65s, then retrying")
                time.sleep(65)
                continue
            if "not in request.tools" in text:
                print("  [recovery] model called a closed tool; asking it to continue")
                messages.append({
                    "role": "user",
                    "content": "That tool is closed. Use only the tools you are offered: "
                               "read the best doc_id with read_document, or call final_answer now.",
                })
                continue
            raise

        usage = getattr(response, "usage", None)
        input_tokens = getattr(usage, "prompt_tokens", 0) or 0
        output_tokens = getattr(usage, "completion_tokens", 0) or 0
        BUDGET.after_call(input_tokens, output_tokens)
        USAGE["input"] += input_tokens
        USAGE["output"] += output_tokens
        return response.choices[0].message

    raise RuntimeError(f"Model call failed after 3 attempts. {BUDGET.status()}")


def assistant_entry(msg):
    """Convert the model's reply into a message we can send back in the next call."""
    entry = {"role": "assistant", "content": msg.content or ""}
    if msg.tool_calls:
        entry["tool_calls"] = [
            {
                "id": call.id,
                "type": "function",
                "function": {"name": call.function.name, "arguments": call.function.arguments},
            }
            for call in msg.tool_calls
        ]
    return entry


def parse_args(raw):
    if isinstance(raw, dict):
        return raw, None
    try:
        return json.loads(raw or "{}"), None
    except json.JSONDecodeError as error:
        return None, f"Error: tool arguments were not valid JSON ({error}). Send a JSON object."


def execute(name, args, handlers):
    if name not in handlers:
        return f"Error: unknown tool '{name}'. Available tools: {', '.join(handlers)}."
    try:
        return str(handlers[name](**args))
    except TypeError as error:
        return f"Error: wrong arguments for {name}: {error}."
    except Exception as error:
        return f"Error while running {name}: {error}"


def tools_still_allowed(specs, searches):
    """Remove search_corpus from the tool list once the search limit is reached."""
    if searches < MAX_SEARCHES_PER_RUN:
        return specs
    return [s for s in specs if s["function"]["name"] != "search_corpus"]


ANSWER_KEYS = ("answer", "response", "text", "result", "final_answer", "content")


def extract_answer(args, raw):
    """Get the answer text from final_answer arguments, whatever key the model used.

    Never returns a silent blank: if nothing usable is found, the raw arguments are
    returned with a marker, so the trace shows what the model actually sent.
    """
    if isinstance(args, dict):
        for key in ANSWER_KEYS:
            value = args.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
        strings = [v for v in args.values() if isinstance(v, str) and v.strip()]
        if len(strings) == 1:
            return strings[0].strip()
    if isinstance(args, str) and args.strip():
        return args.strip()
    return f"EMPTY_FINAL_ANSWER (raw arguments: {raw})"


def run_loop(instructions, task, specs, handlers, max_turns, label="agent"):
    """Run one agent until it calls final_answer, answers in plain text, or runs out of turns."""
    messages = [
        {"role": "system", "content": instructions},
        {"role": "user", "content": task},
    ]
    seen = set()
    searches = 0
    search_closed_notice_sent = False

    for turn in range(max_turns):
        if searches >= MAX_SEARCHES_PER_RUN and not search_closed_notice_sent:
            messages.append({
                "role": "user",
                "content": "Search is now closed. Call read_document on the best doc_id, "
                           "then call final_answer.",
            })
            search_closed_notice_sent = True
        if turn == max_turns - 2:
            messages.append({
                "role": "user",
                "content": "You are almost out of turns. Call final_answer now with your best "
                           "answer from what you have. Only include claims you have verified.",
            })

        search_closed = searches >= MAX_SEARCHES_PER_RUN
        msg = call_model(messages, tools_still_allowed(specs, searches), required=search_closed)
        if not msg.tool_calls:
            text = (msg.content or "").strip()  # a plain-text reply is accepted as the answer
            if text:
                return text
            # Empty reply: ask again instead of accepting a blank answer.
            messages.append({
                "role": "user",
                "content": "You returned no text and no tool call. Call a tool, or call "
                           "final_answer with your answer now.",
            })
            continue

        messages.append(assistant_entry(msg))
        for call in msg.tool_calls:
            name = call.function.name
            args, parse_error = parse_args(call.function.arguments)

            if parse_error:
                result = parse_error
            elif name == "final_answer":
                answer = extract_answer(args, call.function.arguments)
                CALL_LOG.append({"agent": label, "tool": "final_answer", "args": args,
                                 "result_preview": answer[:200]})
                return answer
            elif name == "search_corpus" and searches >= MAX_SEARCHES_PER_RUN:
                result = "Search is closed. Call read_document or final_answer."
            else:
                key = (name, json.dumps(args, sort_keys=True))
                if key in seen:
                    result = ("You already ran this exact call. Use the results you have: "
                              "read the best doc_id with read_document, or call final_answer.")
                else:
                    seen.add(key)
                    if name == "search_corpus":
                        searches += 1
                    result = execute(name, args, handlers)

            CALL_LOG.append({"agent": label, "tool": name, "args": args,
                             "result_preview": str(result)[:200]})
            messages.append({"role": "tool", "tool_call_id": call.id, "name": name, "content": result})

    CALL_LOG.append({"agent": label, "tool": "STOPPED", "args": None,
                     "result_preview": "reached the turn limit"})
    return "STOPPED: reached the turn limit without a final answer."


def spec(name, description, properties, required):
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {"type": "object", "properties": properties, "required": required},
        },
    }


SEARCH_SPEC = spec(
    "search_corpus",
    "Find relevant documents. Returns doc_ids with short snippets.",
    {
        "query": {"type": "string", "description": "Key terms from the question"},
        "k": {"type": "integer", "description": "Number of documents, from 1 to 5"},
    },
    ["query"],
)
READ_SPEC = spec(
    "read_document",
    "Read numbered sentences from one document.",
    {
        "doc_id": {"type": "string", "description": "Document ID such as doc_01"},
        "start": {"type": "integer", "description": "First sentence number"},
        "end": {"type": "integer", "description": "Last sentence number, or -1 for the end"},
    },
    ["doc_id"],
)
CHECK_SPEC = spec(
    "check_support",
    "Check whether one claim is supported by one document.",
    {
        "claim": {"type": "string", "description": "One factual statement"},
        "doc_id": {"type": "string", "description": "The document ID you are citing"},
    },
    ["claim", "doc_id"],
)
FINAL_SPEC = spec(
    "final_answer",
    "Give the final answer. Call this once, when you are done.",
    {"answer": {"type": "string", "description": "The final answer text"}},
    ["answer"],
)
ASK_RESEARCHER_SPEC = spec(
    "ask_researcher",
    "Ask the researcher to find evidence for one sub-question. Returns claims with doc_ids.",
    {"task": {"type": "string", "description": "One focused sub-question"}},
    ["task"],
)
ASK_VERIFIER_SPEC = spec(
    "ask_verifier",
    "Ask the verifier to check claims. Give each claim with its doc_id.",
    {"claims": {"type": "string", "description": "Claims, one per line, each with its doc_id"}},
    ["claims"],
)


SINGLE_INSTRUCTIONS = (
    "Answer the question using only the research corpus. Steps: call search_corpus once or "
    "twice with key terms; call read_document on the best doc_id to get exact wording; then "
    "call final_answer with the answer, citing the doc_id for each claim, for example (doc_03). "
    "If the corpus does not contain the answer, say so in final_answer. Do not guess."
)

RESEARCHER_INSTRUCTIONS = (
    "Work in this order: call search_corpus once or twice with key terms from the task; "
    "call read_document on the best doc_id; then call final_answer with short claims, each "
    "followed by its doc_id. Use only text you read in this task. If nothing relevant is "
    "found, say so in final_answer. Never answer from memory."
)

VERIFIER_INSTRUCTIONS = (
    "For each claim you are given, call check_support with the claim and its doc_id. "
    "Then call final_answer listing each claim as SUPPORTED or NOT SUPPORTED."
)

MANAGER_INSTRUCTIONS = """
You answer research questions using a corpus of arXiv abstracts. You have two helpers:
- ask_researcher: finds evidence and returns claims, each with a doc_id.
- ask_verifier: checks each claim against its cited document.

Steps:
1. Send the question to ask_researcher. Split it only if it needs more than one fact.
2. Send all the claims, with their doc_ids, to ask_verifier.
3. For any claim marked NOT SUPPORTED, send it back to ask_researcher once more with a
   rephrased task. You may do this at most {rounds} times in total.
4. Drop any claim that is still NOT SUPPORTED.
5. If no claims remain, say the corpus does not contain the answer.
6. Otherwise, call final_answer with the verified claims. End every claim with its literal
   citation in the form (doc_XX), for example (doc_01). Do not add notes or other text
   without a doc_id.

Do not invent claims. Do not cite a document for a claim the verifier did not confirm.
"""


def run_single_agent(question):
    """Condition B: one agent does search, reading, and answering itself."""
    return run_loop(
        SINGLE_INSTRUCTIONS,
        question,
        [SEARCH_SPEC, READ_SPEC, FINAL_SPEC],
        {"search_corpus": tools.search_corpus, "read_document": tools.read_document},
        max_turns=8,
        label="single",
    )


def run_researcher(task):
    return run_loop(
        RESEARCHER_INSTRUCTIONS,
        task,
        [SEARCH_SPEC, READ_SPEC, FINAL_SPEC],
        {"search_corpus": tools.search_corpus, "read_document": tools.read_document},
        max_turns=5,
        label="researcher",
    )


def run_verifier(claims):
    return run_loop(
        VERIFIER_INSTRUCTIONS,
        claims,
        [CHECK_SPEC, FINAL_SPEC],
        {"check_support": tools.check_support},
        max_turns=4,
        label="verifier",
    )


def run_manager(question):
    """Condition C: manager loop that delegates to the researcher and the verifier."""
    researcher_calls = {"count": 0}

    def ask_researcher(task):
        researcher_calls["count"] += 1
        if researcher_calls["count"] > 1 + MAX_REVISION_ROUNDS:
            return "Error: researcher call limit reached. Call final_answer with what you have."
        return run_researcher(task)

    return run_loop(
        MANAGER_INSTRUCTIONS.format(rounds=MAX_REVISION_ROUNDS),
        question,
        [ASK_RESEARCHER_SPEC, ASK_VERIFIER_SPEC, FINAL_SPEC],
        {"ask_researcher": ask_researcher, "ask_verifier": run_verifier},
        max_turns=8,
        label="manager",
    )


NO_RETRIEVAL_INSTRUCTIONS = (
    "Answer the question from your own knowledge. You have no access to any documents. "
    "If you are not sure, say so. Do not invent document IDs or citations."
)


def run_no_retrieval(question):
    """Condition A: the model answers from memory with no tools and no corpus."""
    messages = [
        {"role": "system", "content": NO_RETRIEVAL_INSTRUCTIONS},
        {"role": "user", "content": question},
    ]
    msg = call_model(messages)
    return (msg.content or "").strip()