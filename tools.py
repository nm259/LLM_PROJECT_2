"""
Corpus tools for the research assistant.

These run fully offline (no API key). The LLM agents call them by name.
Each function is decorated with @tool so smolagents can show the model its
name, arguments, and description.
"""
import re
from pathlib import Path

from rank_bm25 import BM25Okapi
from smolagents import tool

PROJECT_DIR = Path(__file__).resolve().parent
DEFAULT_DOCS_DIR = PROJECT_DIR / "docs"

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "in",
    "is", "it", "of", "on", "or", "that", "the", "this", "to", "was", "were",
    "with", "which", "what", "who", "how", "does", "do", "its", "their",
}

SUPPORT_THRESHOLD = 0.5  # share of claim content words found in the best sentence

# Module-level state. set_corpus() fills these; tests can point them elsewhere.
_DOCS = {}        # doc_id -> full text
_DOC_SENTENCES = {}  # doc_id -> list of sentences
_DOC_IDS = []     # ordered list of doc_ids (parallel to _BM25 corpus)
_BM25 = None


def _tokenize(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def _content_tokens(text):
    return {t for t in _tokenize(text) if t not in STOPWORDS}


def _split_sentences(text):
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    return [p.strip() for p in parts if p.strip()]


def set_corpus(docs_dir=DEFAULT_DOCS_DIR):
    """Load every .txt file in docs_dir and build the BM25 index.

    Call this once before using the tools. The doc_id is the file name
    without the .txt extension, for example 'doc_01'.
    """
    global _DOCS, _DOC_SENTENCES, _DOC_IDS, _BM25
    docs_dir = Path(docs_dir)
    files = sorted(docs_dir.glob("*.txt"))
    if not files:
        raise FileNotFoundError(f"No .txt files found in {docs_dir}")

    _DOCS = {}
    _DOC_SENTENCES = {}
    _DOC_IDS = []
    for path in files:
        doc_id = path.stem
        text = path.read_text(encoding="utf-8")
        _DOCS[doc_id] = text
        body = text.split("\n", 1)[1] if text.startswith("Title:") else text
        _DOC_SENTENCES[doc_id] = _split_sentences(body)
        _DOC_IDS.append(doc_id)

    _BM25 = BM25Okapi([_tokenize(_DOCS[d]) for d in _DOC_IDS])
    return len(_DOC_IDS)


def _ensure_loaded():
    if _BM25 is None:
        set_corpus()


def _unknown_doc_message(doc_id):
    return (
        f"Error: unknown doc_id '{doc_id}'. "
        f"Valid doc_ids are: {', '.join(_DOC_IDS)}."
    )


@tool
def search_corpus(query: str, k: int = 3) -> str:
    """
    Search the document corpus for the most relevant documents to a query.

    Use this first to find which documents might answer a question. It returns
    document IDs with a short snippet. If results look weak, rephrase the query
    using the key terms from the question.

    Args:
        query: Keywords or a short phrase describing what you are looking for.
        k: Number of documents to return. Use 1 to 5.
    """
    _ensure_loaded()
    k = max(1, min(int(k), 5))
    q_tokens = _tokenize(query)
    if not q_tokens:
        return "Error: query is empty. Give a few key terms from the question."

    query_terms = set(q_tokens) - STOPWORDS
    scores = _BM25.get_scores(q_tokens)
    candidates = []
    for doc_id, score in zip(_DOC_IDS, scores):
        overlap = len(query_terms & _content_tokens(_DOCS[doc_id]))
        if overlap > 0:  # keep any document that shares a query term
            candidates.append((doc_id, float(score), overlap))
    # BM25 score first; term overlap breaks ties (BM25 can be 0 in small corpora)
    candidates.sort(key=lambda x: (x[1], x[2]), reverse=True)
    top = [(d, s) for d, s, _ in candidates[:k]]

    if not top:
        return (
            f"No documents matched '{query}'. Rephrase the query with "
            "different key terms from the question."
        )

    lines = []
    for doc_id, score in top:
        first_sentence = _DOC_SENTENCES[doc_id][0] if _DOC_SENTENCES[doc_id] else ""
        snippet = first_sentence[:160]
        lines.append(f"{doc_id} (score {score:.2f}): {snippet}")
    return "\n".join(lines)


@tool
def read_document(doc_id: str, start: int = 0, end: int = -1) -> str:
    """
    Read sentences from one document, with their sentence numbers.

    Use this to get exact wording from a document before you make a claim
    about it. Sentence numbers start at 0.

    Args:
        doc_id: The document ID, for example 'doc_01'.
        start: First sentence number to return.
        end: Last sentence number to return (inclusive). Use -1 for the end of the document.
    """
    _ensure_loaded()
    if doc_id not in _DOC_SENTENCES:
        return _unknown_doc_message(doc_id)

    sentences = _DOC_SENTENCES[doc_id]
    if end == -1 or end >= len(sentences):
        end = len(sentences) - 1
    start = max(0, int(start))
    if start > end:
        return (
            f"Error: start ({start}) is after end ({end}). "
            f"{doc_id} has sentences 0 to {len(sentences) - 1}."
        )

    return "\n".join(f"[{i}] {sentences[i]}" for i in range(start, end + 1))


@tool
def check_support(claim: str, doc_id: str) -> str:
    """
    Check whether a claim is supported by a specific document.

    Returns the sentence in that document that best matches the claim, with a
    support score from 0 to 1. A low score means the document does not support
    the claim, so do not cite it for that claim.

    Args:
        claim: A single factual statement you want to verify.
        doc_id: The document ID that you are citing for the claim.
    """
    _ensure_loaded()
    if doc_id not in _DOC_SENTENCES:
        return _unknown_doc_message(doc_id)

    claim_terms = _content_tokens(claim)
    if not claim_terms:
        return "Error: claim has no content words to check. Restate it as a full factual sentence."

    best_score, best_index = 0.0, -1
    for i, sentence in enumerate(_DOC_SENTENCES[doc_id]):
        overlap = len(claim_terms & _content_tokens(sentence)) / len(claim_terms)
        if overlap > best_score:
            best_score, best_index = overlap, i

    if best_index == -1 or best_score < SUPPORT_THRESHOLD:
        best_text = _DOC_SENTENCES[doc_id][best_index] if best_index != -1 else ""
        return (
            f"NOT SUPPORTED in {doc_id} (score {best_score:.2f}). "
            f"Closest sentence: [{best_index}] {best_text}"
        )

    sentence = _DOC_SENTENCES[doc_id][best_index]
    return f"SUPPORTED in {doc_id} (score {best_score:.2f}) at [{best_index}]: {sentence}"