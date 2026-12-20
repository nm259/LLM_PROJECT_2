"""
Run one or more questions from questions.json under conditions A, B, and C.
Saves a trace per question to results/, including every tool call.

Usage:
    python run_one.py q01              run one question
    python run_one.py q01 q05 q09      run several, in order
    python run_one.py q01 --force      rerun even if a trace already exists
"""
import json
import sys
from datetime import datetime
from pathlib import Path

import tools
from agents import (
    BUDGET,
    USAGE,
    reset_usage,
    run_manager,
    run_no_retrieval,
    run_single_agent,
    take_call_log,
)

PROJECT_DIR = Path(__file__).resolve().parent
RESULTS_DIR = PROJECT_DIR / "results"


def load_questions():
    return json.loads((PROJECT_DIR / "questions.json").read_text(encoding="utf-8"))


def run_condition(label, fn, question):
    print(f"=== CONDITION {label} ===")
    reset_usage()
    take_call_log()  # clear anything left from an earlier condition
    try:
        answer = fn(question)
    except Exception as error:
        answer = f"STOPPED: {error}"
    in_tok, out_tok = USAGE["input"], USAGE["output"]
    calls = take_call_log()
    print(answer)
    print(f"[tool calls] {len(calls)}   [tokens] input={in_tok:,} output={out_tok:,}\n")
    return answer, in_tok, out_tok, calls


def run_question(q):
    tools.set_corpus(PROJECT_DIR / "docs")
    print(f"Question {q['id']}: {q['question']}")
    print(f"Gold docs: {q['gold_docs']}")
    print(f"Gold facts: {q['gold_facts']}")
    print(f"Budget before run: {BUDGET.status()}\n")

    lines = [
        f"# Trace {q['id']} ({datetime.now():%d %b %Y %H:%M})",
        f"Question: {q['question']}",
        f"Gold docs: {q['gold_docs']}",
        f"Gold facts: {q['gold_facts']}",
        "",
    ]

    totals = {}
    conditions = [
        ("A: no retrieval", run_no_retrieval),
        ("B: single agent", run_single_agent),
        ("C: manager + researcher + verifier", run_manager),
    ]
    for label, fn in conditions:
        answer, in_tok, out_tok, calls = run_condition(label, fn, q["question"])
        totals[label[0]] = in_tok + out_tok
        lines += [
            f"## Condition {label}",
            str(answer),
            f"Tokens: input={in_tok}, output={out_tok}",
            "",
            "Tool calls:",
            "```json",
            json.dumps(calls, indent=2, ensure_ascii=False),
            "```",
            "",
        ]

    out_path = RESULTS_DIR / f"trace_{q['id']}.md"
    out_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Trace saved to {out_path}")
    print(f"TOTAL tokens: A={totals['A']:,}  B={totals['B']:,}  C={totals['C']:,}")
    print(f"Budget: {BUDGET.status()}\n")


def main():
    args = sys.argv[1:]
    force = "--force" in args
    qids = [a for a in args if not a.startswith("--")] or ["q01"]

    questions = {q["id"]: q for q in load_questions()}
    unknown = [qid for qid in qids if qid not in questions]
    if unknown:
        raise SystemExit(f"Unknown question id(s): {unknown}. Valid ids: {list(questions)}")

    RESULTS_DIR.mkdir(exist_ok=True)
    for qid in qids:
        trace = RESULTS_DIR / f"trace_{qid}.md"
        if trace.exists() and not force:
            print(f"Skipping {qid}: trace already exists (use --force to rerun).\n")
            continue
        run_question(questions[qid])


if __name__ == "__main__":
    main()