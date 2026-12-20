# Multi-Agent Research Assistant with Source Verification

A pilot study of a tool-using research assistant over 35 arXiv abstracts on retrieval-augmented
generation (RAG). It was built as an MS Artificial Intelligence semester project at SEECS, and it
compares three ways of answering the same questions:

- **Condition A (no retrieval):** the model answers from memory, with no tools and no documents.
- **Condition B (single agent):** one agent searches the corpus, reads documents, and answers.
- **Condition C (manager):** a manager agent delegates to a researcher (search and read) and a
  verifier (claim checking), then returns only the claims that were verified.

The model is `openai/gpt-oss-120b`, called through the Groq API with LiteLLM. Each question and its
gold facts were written before any run. Every tool call is saved to a trace file, so each result can
be checked against the evidence.

The full report is `Research_Assistant_Pilot_Report_Final.pdf`.

## Scope and honesty

This is a **pilot**, not a benchmark:

- Six questions, each run once per condition, on a free API tier.
- The results describe what the system did on these questions. They do not show that one
  condition is better than another.
- Four defects found in the pilot were fixed in code and checked with offline tests. The fixes
  have **not** been re-run against the live model, because of the free-tier daily quota. No
  post-fix numbers are reported.

## Pilot results

Figures from `results/summary.json`, computed by `score.py` from the six pilot traces.

| Condition | Gold-fact coverage | Unhedged coverage | Citation precision | Retrieval hit rate | Tool-call errors | Final answer present | Mean tokens |
|---|---|---|---|---|---|---|---|
| A: no retrieval | 0.25 | 0.12 | n/a | 0.00 | 0 | 6 of 6 | 1,309 |
| B: single agent | 0.33 | 0.33 | 1.00 | 1.00 | 1 | 2 of 6 | 3,197 |
| C: manager | 0.33 | 0.33 | 0.67 | 1.00 | 12 | 5 of 6 | 9,477 |

What the figures show:

- **A** gives unsourced answers. Its coverage falls to 0.12 once hedged answers ("I am not sure") are
  excluded, so naming a topic is not counted as answering.
- **B and C** retrieved the gold document on every answerable question. C's one non-gold citation
  (q06) pointed to `doc_18` instead of `doc_12`.
- **C** used about three times the tokens of B and produced far more tool-call errors. It gave a
  final answer on five of six questions; the sixth (q13) stopped at the daily request limit.

## Defects found in the pilot

| Defect | Evidence | Fix in code | Verified |
|---|---|---|---|
| The read tool never showed sentence 0 of a document | Every read started at sentence 1 in the pilot traces | Schema states numbering starts at 0; default start is 0 | `test_tools.py` |
| A forced tool choice stopped runs when the model replied in text | q03, q06 and q19 traces | Fall back to `auto` and retry once | `test_agents.py` |
| The model called a tool that had been removed | q13 trace | Retry with a short instruction | `test_agents.py` |
| The verifier could check claims against documents the researcher never read | q06 trace | Verifier refuses claims citing unread documents | `test_agents.py` |

The pacing change for the provider's rate limit (8,000 tokens per minute) is verified by inspection
only.

## Repository layout

| Path | Contents |
|---|---|
| `tools.py` | Corpus tools: `search_corpus` (BM25), `read_document`, `check_support` |
| `agents.py` | Conditions A, B and C; the agent loop; the guards; the daily budget counter |
| `run_one.py` | Runs one or more questions under all three conditions and writes trace files |
| `score.py` | Computes metrics from the traces; writes `results/scores.csv` and `results/summary.json` |
| `test_tools.py` | 14 offline tests for the corpus tools |
| `test_agents.py` | 6 offline tests for the agent loops, using a scripted fake model |
| `questions.json` | The 20 questions with gold document IDs and gold facts |
| `docs/` | The 35 abstracts, `doc_01.txt` to `doc_35.txt` |
| `results/` | Six pilot traces, `scores.csv`, `summary.json` |
| `requirements.txt` | Python packages |
| `.env.example` | Template for the API key file |

## Setup

Requires Python 3.10 or newer.

**Windows (Command Prompt)**

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

**macOS or Linux**

```
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Run the offline checks

These need no API key and use no quota.

```
python test_tools.py     # expected: 14/14 passed
python test_agents.py    # expected: 6/6 passed
python score.py          # rebuilds results/scores.csv and results/summary.json
```

## Live runs (optional)

Live runs call the Groq API and use your daily free-tier allowance.

1. Create a Groq account and an API key at console.groq.com.
2. Copy `.env.example` to `.env` and replace `your_key_here` with your key.
3. Run one question:

   ```
   python run_one.py q03 --force
   ```

   Several questions can be given in one command. Trace files are written to `results/`.

A full three-condition question uses about 25 to 30 of the 90 requests allowed per day. The code
stops before the daily limits (90 requests and 180,000 tokens) and spaces calls 12 seconds apart,
because the free tier allows 8,000 tokens per minute. Check `results/usage_log.json` before each run.

Never commit `.env`. The `.gitignore` excludes it.

## Method in brief

- **Corpus:** 35 arXiv abstracts on RAG. The title on line 1 of each file is removed before sentence
  splitting, so titles cannot count as evidence.
- **Retrieval:** BM25 with `rank_bm25`. Any document sharing a query term is kept, and term overlap
  breaks ties.
- **Support check:** `check_support` returns the sentence that best matches a claim. A score of at
  least 0.5 counts as supported. This is a word-overlap measure, not a semantic one.
- **Guards:** after two searches the search tool is removed; repeated identical calls are refused;
  the agent is warned two turns before its turn limit; the verifier refuses unread citations.
- **Metrics:** defined in the docstring of `score.py`. Coverage counts gold phrases in the answer.
  Hedged answers are flagged, and an unhedged coverage figure excludes them.

## Known limitations

- Six questions, one run each, one unanswerable question. No statistical comparison.
- Coverage uses phrase matching. It can miss correct paraphrases, and it can credit a topic named in a
  hedged answer. The unhedged column partly corrects for this.
- The verifier is lexical with a 0.5 threshold. It can accept a claim against a document that holds
  only part of it.
- The verifier guard checks which documents were read, not whether the claim is correct.
- All conditions use one model family, so the tool-calling failures may be specific to this provider.
- The fixes are verified offline with scripted responses. They have not been re-run on the live model.

## Reproducing the report

The report is built from `results/summary.json` and the six trace files. Its tables can be checked
against `results/scores.csv` by rerunning `python score.py`.

## Acknowledgements and references

Built with [LiteLLM](https://github.com/BerriAI/litellm), [rank-bm25](https://github.com/dorianbrown/rank_bm25),
[smolagents](https://github.com/huggingface/smolagents) (for its `@tool` decorator), and the Groq API.

Background reading: Lewis et al. (2020), retrieval-augmented generation; Yao et al. (2023), ReAct;
Schick et al. (2023), Toolformer; Thorne et al. (2018), FEVER.

## Team

| Name | Registration number |
|---|---|
| M Mohsin | 537826 |
| Abu Bakar | 536688 |
| Zimal Fatima | 536854 |
| Nida Munir | 536776 |

## Licence

No licence has been chosen yet. Add one (for example MIT) before reusing the code outside the course.
