from pathlib import Path
import tools

PROJECT_DIR = Path(__file__).resolve().parent

n = tools.set_corpus(PROJECT_DIR / "docs")
print(f"Loaded {n} documents\n")

queries = [
    "retriever generator passages",
    "evaluation benchmark",
    "hallucination factual accuracy",
    "quantum chromodynamics",   # should find nothing
]

for q in queries:
    print(f"=== SEARCH: {q} ===")
    print(tools.search_corpus(q, 3))
    print()

print("=== READ doc_01, sentences 0 to 1 ===")
print(tools.read_document("doc_01", 0, 1))
print()

print("=== CHECK SUPPORT ===")
print(tools.check_support("retrieval improves factual accuracy", "doc_01"))