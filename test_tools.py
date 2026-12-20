"""
Offline tests for tools.py. No API key or internet needed.

Run with:  python test_tools.py
"""
import tempfile
from pathlib import Path

import tools

SAMPLE_DOCS = {
    "doc_a": (
        "Retrieval-augmented generation combines a retriever with a generator. "
        "The retriever fetches passages from an external corpus. "
        "The generator conditions its output on those passages."
    ),
    "doc_b": (
        "Tool-use benchmarks measure how well language models call external functions. "
        "Success is judged by whether the final answer is correct."
    ),
}


def make_corpus():
    tmp = Path(tempfile.mkdtemp())
    for doc_id, text in SAMPLE_DOCS.items():
        (tmp / f"{doc_id}.txt").write_text(text, encoding="utf-8")
    return tmp


def test_set_corpus_loads_all_docs():
    n = tools.set_corpus(make_corpus())
    assert n == 2, f"expected 2 docs, got {n}"


def test_search_finds_relevant_doc():
    tools.set_corpus(make_corpus())
    out = tools.search_corpus("retriever generator passages", 2)
    assert out.startswith("doc_a"), f"expected doc_a first, got:\n{out}"


def test_search_empty_query_gives_error():
    tools.set_corpus(make_corpus())
    out = tools.search_corpus("   ", 2)
    assert out.startswith("Error"), out


def test_search_no_match_asks_to_rephrase():
    tools.set_corpus(make_corpus())
    out = tools.search_corpus("quantum chromodynamics", 2)
    assert "Rephrase" in out, out


def test_read_returns_numbered_sentences():
    tools.set_corpus(make_corpus())
    out = tools.read_document("doc_a", 0, 1)
    assert out.splitlines()[0].startswith("[0] Retrieval-augmented")
    assert out.splitlines()[1].startswith("[1] The retriever")
    assert len(out.splitlines()) == 2


def test_read_end_minus_one_means_to_end():
    tools.set_corpus(make_corpus())
    out = tools.read_document("doc_a", 2, -1)
    assert len(out.splitlines()) == 1 and out.startswith("[2]")


def test_read_unknown_doc_lists_valid_ids():
    tools.set_corpus(make_corpus())
    out = tools.read_document("doc_zzz")
    assert "Valid doc_ids" in out and "doc_a" in out, out


def test_check_support_supported_claim():
    tools.set_corpus(make_corpus())
    out = tools.check_support("The retriever fetches passages from an external corpus", "doc_a")
    assert out.startswith("SUPPORTED in doc_a"), out


def test_check_support_unsupported_claim():
    tools.set_corpus(make_corpus())
    out = tools.check_support("The model was trained on satellite imagery", "doc_a")
    assert out.startswith("NOT SUPPORTED in doc_a"), out


def test_check_support_claim_cited_to_wrong_doc():
    tools.set_corpus(make_corpus())
    out = tools.check_support("The retriever fetches passages from an external corpus", "doc_b")
    assert out.startswith("NOT SUPPORTED in doc_b"), out


if __name__ == "__main__":
    tests = [v for k, v in dict(globals()).items() if k.startswith("test_")]
    failures = 0
    for test in tests:
        try:
            test()
            print(f"PASS  {test.__name__}")
        except AssertionError as e:
            failures += 1
            print(f"FAIL  {test.__name__}: {e}")
    print(f"\n{len(tests) - failures}/{len(tests)} passed")
    raise SystemExit(1 if failures else 0)
