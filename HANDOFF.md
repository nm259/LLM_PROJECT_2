# HANDOFF: Multi-Agent Research Assistant

Read this file first. It tells you what is done, what is next, and how to run what exists.
Update the status table and the log every time you finish a step.

---

## 1. Project in one paragraph

We build a research assistant that answers questions over 30 to 40 arXiv abstracts. A manager agent
delegates to a researcher agent (search and read tools), then a verifier agent checks each claim with
`check_support`. We compare three conditions (no retrieval, single agent, manager-worker with verifier)
on hallucination rate and citation precision. Full plan: `MSAI_Project_Proposal.md`.

---

## 2. Status

| # | Step | Status | Notes |
|---|---|---|---|
| 1 | Environment and dependencies (`requirements.txt`) | Done | Use a venv; added `python-dotenv`, `.env`, and `.gitignore` (`venv/`, `.env`) |
| 2 | Corpus tools (`tools.py`): search, read, check_support | Done | Offline, tested; stripped `Title:` line before sentence splitting |
| 3 | Offline tests (`test_tools.py`) | Done | 10/10 pass |
| 4 | Corpus files in `docs/` (30 to 40 abstracts) | Done | 35 RAG abstracts (`doc_01` to `doc_35`) in `docs/` |
| 5 | Gold labels in `questions.json` (20 questions) | Done | 20 questions validated across single-paper, multi-paper, and unanswerable sets |
| 6 | Confirm Groq API key works (`test_llm.py`) | Done | Verified with `LiteLLMModel` using `groq/openai/gpt-oss-20b` (`llama-3.3-70b-versatile` returned `model_not_found`) |
| 7 | Researcher, verifier, manager agents (`agents.py`) | Not started | Needs steps 4 to 6 (done). Start Tuesday. |
| 8 | Evaluation runner and metrics (`evaluate.py`) | Not started | Needs step 7 and a token-budget decision (see section 3a) |
| 9 | Charts, error analysis, report | Not started | |
| 10 | Demo recording | Not started | |

---

## 3. How to run what exists

```bash
cd rag_agent_project
python -m venv venv
# Windows: venv\Scripts\activate     Mac/Linux: source venv/bin/activate
pip install -r requirements.txt
python test_tools.py
python test_llm.py
python try_search.py
```

---

## 3a. Environment notes

**smolagents version:** 1.26.0

**ToolCallingAgent signature:**
`(self, tools, model, prompt_templates=None, planning_interval=None, stream_outputs=False, max_tool_threads=None, **kwargs)`

**CodeAgent signature:**
`(self, tools, model, prompt_templates=None, additional_authorized_imports=None, planning_interval=None, executor=None, executor_type='local', executor_kwargs=None, max_print_outputs_length=None, stream_outputs=False, use_structured_outputs_internally=False, code_block_tags=None, **kwargs)`

**Manager-worker link:** pass the worker through `managed_agents=[...]`, which goes into `**kwargs`.

**Model:** `groq/openai/gpt-oss-20b` (via LiteLLM)

**Groq limits (free tier, openai/gpt-oss-20b):**
- Requests per minute: 30
- Requests per day: 1,000
- Tokens per minute: 8,000
- Tokens per day: 200,000

**Token budget risk:** The 180-run plan (3 conditions × 20 questions × 3 repeats) is estimated at 1 to 2.5 million tokens and 1,500+ requests. This exceeds the daily token and request limits, so it cannot finish in one day on the free tier.

**Decision needed before `evaluate.py`:** choose one of these, after measuring the tokens used by one question under conditions B and C on Tuesday:
1. Upgrade to the Developer plan and raise the limits.
2. Keep the free tier and spread runs over several days (likely too long for 18 December).
3. Reduce to 1 repeat per condition, or fewer questions, and state this in the limitations.
4. Switch to `allam-2-7b` (500K tokens per day), and read the results with its weaker quality in mind.

---

## 4. File map

| File | Purpose | Needs API key? |
|---|---|---|
| `tools.py` | `search_corpus`, `read_document`, `check_support`, `set_corpus` | No |
| `test_tools.py` | Offline tests for `tools.py` | No |
| `requirements.txt` | Packages (includes `python-dotenv`) | No |
| `docs/*.txt` | Corpus: 35 abstracts, title on line 1 | No |
| `questions.json` | 20 questions with gold docs and gold facts | No |
| `test_llm.py` | Checks that the Groq key works | Yes |
| `try_search.py` | Runs sample searches on the real corpus | No |
| `make_docs.py` | Helper used to create the corpus files | No |
| `.env` | Stores `GROQ_API_KEY`. **Contains a secret; never share or upload.** | Holds key |
| `.gitignore` | Excludes `venv/` and `.env` from version control | No |
| `agents.py` | Researcher, verifier, manager (to be written Tuesday) | Yes |
| `evaluate.py` | Runs conditions A, B, C and writes results (to be written) | Yes |
| `results/` | Saved run logs and CSVs | No |

---

## 5. Design decisions (so nobody reverses them by accident)

- **doc_id = file name without `.txt`.** `docs/doc_01.txt` has doc_id `doc_01`. Gold labels and tool outputs must use the same IDs.
- **Lexical support check, not embeddings.** `check_support` uses content-word overlap with a 0.5 threshold. It is simple and offline. Its known weakness (paraphrases) goes in the limitations, and about 20% of its verdicts get checked by hand.
- **Tools return errors as text, never raise exceptions.** The LLM reads the message and can retry. This is what makes error recovery measurable.
- **Search keeps any document sharing a query term.** BM25 alone gives zero scores in small corpora, so term overlap breaks ties. This was a real bug found by the tests.
- **Titles are stripped before sentence splitting.** Otherwise the title is treated as evidence in `check_support` and inflates support scores.
- **Gold labels are written by hand**, not generated by an LLM, to avoid bias in the evaluation.
- **API key is stored in `.env`** and loaded with `python-dotenv`. It is never written into code.

---

## 6. Log

| Date | Who | What |
|---|---|---|
| 13 Dec | Claude (with user) | Project scaffold, `tools.py`, `test_tools.py`, `requirements.txt`, this file. Fixed BM25 zero-score bug. 10/10 offline tests pass. |
| 14 Dec | Claude (with user) | Topic: RAG, 35 abstracts in `docs/`. Title-stripping fix in `tools.py`. `try_search.py` verified on real corpus. Groq key verified. `questions.json` validated (20 entries). |
| 14 Dec | Claude (with user) | smolagents 1.26.0 signatures recorded. Groq limits recorded. Token budget conflicts with 180-run plan. Decision needed Tuesday. |
| 14 Dec | Claude (with user) | Monday complete. Next: write `agents.py` (Tuesday), after measuring tokens per question and choosing an evaluation option. |

---

## 7. Next actions, in order (Tuesday 15 Dec)

1. Measure tokens for one question under conditions B and C. Record the numbers in section 3a.
2. Choose one evaluation option from section 3a and record the decision in the log.
3. Write `agents.py`: researcher (`ToolCallingAgent` with search and read), verifier (`ToolCallingAgent` with `check_support`), and manager (`CodeAgent` with `managed_agents=[researcher, verifier]`).
4. Test one question from `questions.json` end to end, and save the trace in `results/`.
5. Update the status table and log.

---

## 8. Handing over to someone else

- Read sections 2, 3a, and 6 first, then run section 3.
- Anything marked "(you)" or "Decision needed" needs a human.
- Never commit or share the Groq API key. Keep it in `.env`.