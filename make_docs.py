import os
import time
import urllib.request
import xml.etree.ElementTree as ET

os.makedirs("docs", exist_ok=True)

queries = [
    "all:%22retrieval+augmented+generation%22",
    "all:%22retrieval-augmented+generation%22",
    "all:%22retrieval+augmented+generation%22+AND+all:evaluation",
    "all:%22retrieval+augmented+generation%22+AND+all:hallucination",
]

seen_titles = set()
if os.path.exists("docs/doc_01.txt"):
    with open("docs/doc_01.txt", encoding="utf-8") as f:
        first = f.readline().replace("Title:", "").strip().lower()
        if first:
            seen_titles.add(first)

ns = {"atom": "http://www.w3.org/2005/Atom"}
doc_num = 2
target = 35  # 35 files total (doc_01.txt to doc_35.txt)

for q in queries:
    if doc_num > target:
        break
    url = f"http://export.arxiv.org/api/query?search_query={q}&start=0&max_results=15"
    req = urllib.request.Request(url, headers={"User-Agent": "StudentRAGCorpus/1.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        root = ET.fromstring(resp.read().decode("utf-8"))

    for entry in root.findall("atom:entry", ns):
        if doc_num > target:
            break
        t_el = entry.find("atom:title", ns)
        s_el = entry.find("atom:summary", ns)
        if t_el is None or s_el is None or not t_el.text or not s_el.text:
            continue

        title = " ".join(t_el.text.split())
        abstract = " ".join(s_el.text.split())
        if not title or not abstract or title.lower() in seen_titles:
            continue

        seen_titles.add(title.lower())
        path = f"docs/doc_{doc_num:02d}.txt"
        with open(path, "w", encoding="utf-8") as out:
            out.write(f"Title: {title}\n{abstract}\n")
        print(f"Wrote {path}: {title[:65]}")
        doc_num += 1

    time.sleep(3.5)

print(f"Finished. Created files up to doc_{doc_num - 1:02d}.txt")