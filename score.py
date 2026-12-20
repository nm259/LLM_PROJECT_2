"""
Score the saved traces in results/ against the gold labels.
Offline: makes no API calls and uses no budget.

Usage:
    python score.py

Writes results/scores.csv (one row per question and condition) and prints a summary.
"""
import ast
import csv
import json
import re
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent
RESULTS_DIR = PROJECT_DIR / "results"
CONDITION_NAMES = {"A": "A_no_retrieval", "B": "B_single_agent", "C": "C_manager"}
ABSTAIN_PATTERN = re.compile(r"does not contain|not contain|not in the corpus|corpus does not|cannot find", re.I)
ERROR_PREFIXES = ("Error", "Search limit", "You already", "Search is closed")


def normalise(text):
    """Make hyphens and spaces comparable, so model output matches gold facts."""
    for ch in "\u2010\u2011\u2012\u2013\u2014":
        text = text.replace(ch, "-")
    return text.replace("\u00a0", " ").lower()


def parse_trace(text):
    """Split one trace into its header fields and one dict per condition."""
    gold_docs = ast.literal_eval(re.search(r"^Gold docs: (.*)$", text, re.M).group(1))
    gold_facts = ast.literal_eval(re.search(r"^Gold facts: (.*)$", text, re.M).group(1))

    conditions = {}
    for section in re.split(r"^## Condition ", text, flags=re.M)[1:]:
        label, _, body = section.partition("\n")
        letter = label.strip()[0]
        tokens = re.search(r"Tokens: input=(\d+), output=(\d+)", body)
        calls_block = re.search(r"```json\n(.*?)\n```", body, re.S)
        answer_part = body.split("\nTokens:", 1)[0].strip()
        conditions[letter] = {
            "answer": answer_part,
            "tokens": int(tokens.group(1)) + int(tokens.group(2)) if tokens else 0,
            "calls": json.loads(calls_block.group(1)) if calls_block else [],
        }
    return gold_docs, gold_facts, conditions


def score_condition(answer, calls, gold_docs, gold_facts):
    """Compute the metrics for one condition on one question."""
    answer_norm = normalise(answer)
    cited = set(re.findall(r"doc_\d+", answer))
    tool_calls = [c for c in calls if c["tool"] not in ("final_answer", "STOPPED")]
    searches = [c for c in tool_calls if c["tool"] == "search_corpus"]
    reads = [c for c in tool_calls if c["tool"] == "read_document"]
    errors = [c for c in tool_calls if str(c.get("result_preview", "")).startswith(ERROR_PREFIXES)]

    # Retrieval hit: share of gold docs that appeared in any search result.
    search_text = " ".join(str(c.get("result_preview", "")) for c in searches)
    if gold_docs:
        retrieval_hit = sum(d in search_text for d in gold_docs) / len(gold_docs)
    else:
        retrieval_hit = None

    stopped = answer.startswith(("STOPPED", "EMPTY_")) or any(c["tool"] == "STOPPED" for c in calls)

    return {
        "gold_fact_coverage": (sum(normalise(f) in answer_norm for f in gold_facts) / len(gold_facts))
        if gold_facts else None,
        "cites_any_doc": bool(cited),
        "citation_precision": (len(cited & set(gold_docs)) / len(cited)) if cited and gold_docs else None,
        "wrong_doc_citations": len(cited - set(gold_docs)) if gold_docs else len(cited),
        "retrieval_hit_rate": retrieval_hit,
        "search_calls": len(searches),
        "read_calls": len(reads),
        "tool_calls_total": len(tool_calls),
        "tool_call_errors": len(errors),
        "abstained": bool(ABSTAIN_PATTERN.search(answer)),
        "stopped_or_empty": stopped,
    }


def main():
    rows = []
    for trace_path in sorted(RESULTS_DIR.glob("trace_q*.md")):
        qid = trace_path.stem.replace("trace_", "")
        gold_docs, gold_facts, conditions = parse_trace(trace_path.read_text(encoding="utf-8"))
        for letter, data in sorted(conditions.items()):
            metrics = score_condition(data["answer"], data["calls"], gold_docs, gold_facts)
            rows.append({
                "question": qid,
                "condition": CONDITION_NAMES.get(letter, letter),
                "unanswerable": not gold_facts,
                "tokens": data["tokens"],
                **metrics,
            })

    if not rows:
        raise SystemExit("No traces found in results/. Run run_one.py first.")

    out = RESULTS_DIR / "scores.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    print(f"Wrote {out} ({len(rows)} rows)\n")
    for name in CONDITION_NAMES.values():
        subset = [r for r in rows if r["condition"] == name]
        if not subset:
            continue
        answerable = [r for r in subset if not r["unanswerable"]]

        def mean(values):
            values = [v for v in values if v is not None]
            return round(sum(values) / len(values), 2) if values else "n/a"

        print(f"{name}  (n={len(subset)})")
        print(f"  gold-fact coverage (answerable): {mean([r['gold_fact_coverage'] for r in answerable])}")
        print(f"  citation precision:              {mean([r['citation_precision'] for r in subset])}")
        print(f"  retrieval hit rate:              {mean([r['retrieval_hit_rate'] for r in subset])}")
        print(f"  mean tool calls:                 {mean([r['tool_calls_total'] for r in subset])}")
        print(f"  tool-call errors (total):        {sum(r['tool_call_errors'] for r in subset)}")
        print(f"  stopped or empty:                {sum(r['stopped_or_empty'] for r in subset)}")
        print(f"  mean tokens:                     {mean([r['tokens'] for r in subset])}")
        print()


if __name__ == "__main__":
    main()