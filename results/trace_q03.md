# Trace q03 (19 Dec 2026 21:52)
Question: Which descriptive dataset of surahs is used to study RAG in Quranic studies?
Gold docs: ['doc_06']
Gold facts: ['quranic studies', '114 surahs', 'context relevance']

## Condition A: no retrieval
I’m not aware of a specifically named “descriptive dataset of surahs” that is commonly cited for Retrieval‑Augmented Generation (RAG) work in Quranic studies. Researchers who experiment with RAG on the Qur’an often build their own collections that include the text of each surah together with metadata such as the surah name, number, number of verses, thematic summaries, and sometimes tafsir (exegesis) excerpts. These ad‑hoc corpora are sometimes referred to simply as a “surah metadata dataset” or “Qur’an surah description dataset,” but there isn’t a single, widely recognized public dataset with a formal name that I know of.

If you are looking for publicly available resources that can be used to construct such a dataset, you might start with:

- **The Quranic Arabic Corpus** – provides verse‑level text, morphological tags, and structural information (surah/verse numbers, etc.).
- **Qur’an (English) translations and tafsīr collections** – many open‑source translations (e.g., Saheeh International) and tafsir databases (e.g., al‑Tafsir.com) can be combined with the basic surah metadata.
- **Wikipedia’s “List of Surahs of the Qur’an”** – contains brief thematic descriptions and other attributes that can be scraped for a descriptive layer.

By merging these sources you can create a descriptive dataset of surahs suitable for RAG experiments. If a more specific, named dataset exists that you had in mind, I don’t have knowledge of it.
Tokens: input=124, output=570

Tool calls:
```json
[]
```

## Condition B: single agent
STOPPED: litellm.BadRequestError: GroqException - Tool choice is required, but model did not call a tool
Tokens: input=1937, output=229

Tool calls:
```json
[
  {
    "agent": "single",
    "tool": "search_corpus",
    "args": {
      "k": 5,
      "query": "descriptive dataset of surahs RAG Quranic studies"
    },
    "result_preview": "doc_06 (score 17.35): Accurate and contextually faithful responses are critical when applying large language models (LLMs) to sensitive and domain-specific tasks, such as answering q\ndoc_25 (score 5.6"
  },
  {
    "agent": "single",
    "tool": "search_corpus",
    "args": {
      "k": 10,
      "query": "Quranic RAG dataset surah descriptive dataset"
    },
    "result_preview": "doc_06 (score 10.89): Accurate and contextually faithful responses are critical when applying large language models (LLMs) to sensitive and domain-specific tasks, such as answering q\ndoc_25 (score 7.8"
  },
  {
    "agent": "single",
    "tool": "read_document",
    "args": {
      "doc_id": "doc_06",
      "end": -1,
      "start": 1
    },
    "result_preview": "[1] General-purpose LLMs often struggle with hallucinations, where generated responses deviate from authoritative sources, raising concerns about their reliability in religious contexts.\n[2] This chal"
  }
]
```

## Condition C: manager + researcher + verifier
The corpus does not contain the answer.
Tokens: input=12838, output=2159

Tool calls:
```json
[
  {
    "agent": "researcher",
    "tool": "search_corpus",
    "args": {
      "k": 5,
      "query": "Retrieval-Augmented Generation Quran dataset surahs"
    },
    "result_preview": "doc_06 (score 7.95): Accurate and contextually faithful responses are critical when applying large language models (LLMs) to sensitive and domain-specific tasks, such as answering q\ndoc_25 (score 6.32"
  },
  {
    "agent": "researcher",
    "tool": "search_corpus",
    "args": {
      "k": 5,
      "query": "Quranic surah dataset Retrieval Augmented Generation arXiv"
    },
    "result_preview": "doc_06 (score 8.73): Accurate and contextually faithful responses are critical when applying large language models (LLMs) to sensitive and domain-specific tasks, such as answering q\ndoc_25 (score 6.32"
  },
  {
    "agent": "researcher",
    "tool": "read_document",
    "args": {
      "doc_id": "doc_06",
      "end": -1,
      "start": 1
    },
    "result_preview": "[1] General-purpose LLMs often struggle with hallucinations, where generated responses deviate from authoritative sources, raising concerns about their reliability in religious contexts.\n[2] This chal"
  },
  {
    "agent": "manager",
    "tool": "ask_researcher",
    "args": {
      "task": "Identify the descriptive dataset of surahs that is used to study Retrieval-Augmented Generation (RAG) in Quranic studies, as mentioned in arXiv abstracts."
    },
    "result_preview": "Error while running ask_researcher: litellm.BadRequestError: GroqException - Tool choice is required, but model did not call a tool"
  },
  {
    "agent": "manager",
    "tool": "ask_researcher",
    "args": {
      "task": "Identify the descriptive dataset of surahs that is used to study Retrieval-Augmented Generation (RAG) in Quranic studies, as mentioned in arXiv abstracts."
    },
    "result_preview": "You already ran this exact call. Use the results you have: read the best doc_id with read_document, or call final_answer."
  },
  {
    "agent": "manager",
    "tool": "ask_researcher",
    "args": {
      "task": "Identify the descriptive dataset of surahs that is used to study Retrieval-Augmented Generation (RAG) in Quranic studies, as mentioned in arXiv abstracts."
    },
    "result_preview": "You already ran this exact call. Use the results you have: read the best doc_id with read_document, or call final_answer."
  },
  {
    "agent": "researcher",
    "tool": "search_corpus",
    "args": {
      "k": 5,
      "query": "Retrieval-Augmented Generation Quranic dataset surahs arXiv"
    },
    "result_preview": "doc_06 (score 12.71): Accurate and contextually faithful responses are critical when applying large language models (LLMs) to sensitive and domain-specific tasks, such as answering q\ndoc_25 (score 6.3"
  },
  {
    "agent": "researcher",
    "tool": "read_document",
    "args": {
      "doc_id": "doc_06",
      "end": 20,
      "start": 1
    },
    "result_preview": "[1] General-purpose LLMs often struggle with hallucinations, where generated responses deviate from authoritative sources, raising concerns about their reliability in religious contexts.\n[2] This chal"
  },
  {
    "agent": "researcher",
    "tool": "read_document",
    "args": {
      "doc_id": "doc_06",
      "end": 40,
      "start": 20
    },
    "result_preview": "Error: start (20) is after end (9). doc_06 has sentences 0 to 9."
  },
  {
    "agent": "researcher",
    "tool": "search_corpus",
    "args": {
      "k": 5,
      "query": "descriptive dataset of Quranic surahs RAG"
    },
    "result_preview": "doc_06 (score 14.53): Accurate and contextually faithful responses are critical when applying large language models (LLMs) to sensitive and domain-specific tasks, such as answering q\ndoc_25 (score 5.6"
  },
  {
    "agent": "researcher",
    "tool": "read_document",
    "args": {
      "doc_id": "doc_06",
      "end": 30,
      "start": 10
    },
    "result_preview": "Error: start (10) is after end (9). doc_06 has sentences 0 to 9."
  },
  {
    "agent": "researcher",
    "tool": "STOPPED",
    "args": null,
    "result_preview": "reached the turn limit"
  },
  {
    "agent": "manager",
    "tool": "ask_researcher",
    "args": {
      "task": "What is the name of the descriptive dataset of surahs used in Retrieval-Augmented Generation (RAG) studies within Quranic research, as reported in arXiv abstracts?"
    },
    "result_preview": "STOPPED: reached the turn limit without a final answer."
  },
  {
    "agent": "researcher",
    "tool": "search_corpus",
    "args": {
      "k": 5,
      "query": "Quran surah dataset RAG"
    },
    "result_preview": "doc_25 (score 4.59): Retrieval Augmented Generation (RAG) systems have seen huge popularity in augmenting Large-Language Model (LLM) outputs with domain specific and time sensitive \ndoc_20 (score 2.98"
  },
  {
    "agent": "researcher",
    "tool": "search_corpus",
    "args": {
      "k": 5,
      "query": "Quran dataset surah retrieval augmented generation"
    },
    "result_preview": "doc_25 (score 6.32): Retrieval Augmented Generation (RAG) systems have seen huge popularity in augmenting Large-Language Model (LLM) outputs with domain specific and time sensitive \ndoc_20 (score 5.34"
  },
  {
    "agent": "researcher",
    "tool": "read_document",
    "args": {
      "doc_id": "doc_25",
      "end": -1,
      "start": 1
    },
    "result_preview": "[1] Very recently a shift is happening from simple RAG setups that query a vector database for additional information with every user input to more sophisticated forms of RAG.\n[2] However, different c"
  },
  {
    "agent": "researcher",
    "tool": "final_answer",
    "args": {
      "answer": "No relevant descriptive dataset of Quran surahs used for Retrieval‑Augmented Generation experiments was found in the available arXiv paper abstracts."
    },
    "result_preview": "No relevant descriptive dataset of Quran surahs used for Retrieval‑Augmented Generation experiments was found in the available arXiv paper abstracts."
  },
  {
    "agent": "manager",
    "tool": "ask_researcher",
    "args": {
      "task": "Find the name of any descriptive dataset of Quran surahs that has been used for Retrieval-Augmented Generation (RAG) experiments, according to arXiv paper abstracts."
    },
    "result_preview": "No relevant descriptive dataset of Quran surahs used for Retrieval‑Augmented Generation experiments was found in the available arXiv paper abstracts."
  }
]
```
