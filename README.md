# FastAPI Docs RAG — with a serious evaluation

A retrieval-augmented assistant that answers questions about **FastAPI** using its official documentation, built to be **measured**: a hand-written evaluation set, a comparison of retrieval strategies (chunking, hybrid search, reranking), a failure analysis, and cost/latency per query.

> Status: **Step 1 — corpus ready.** Retrieval, generation and evaluation come next.

## Roadmap

- [x] **1. Corpus** — pinned, cleaned, citable FastAPI docs
- [ ] 2. Baseline RAG (chunking → embeddings → pgvector → LLM → FastAPI endpoint)
- [ ] 3. Evaluation set (50–100 questions with expected answer + source `doc_id#anchor`)
- [ ] 4. Baseline metrics (Recall@k, MRR, answer correctness, faithfulness)
- [ ] 5. Strategy comparison table (chunking, hybrid BM25 + vectors, reranking)
- [ ] 6. "When it fails and why"
- [ ] 7. Cost and latency per query

## Corpus

| | |
|---|---|
| Source | [`fastapi/fastapi`](https://github.com/fastapi/fastapi) at tag `0.168.1` (sha256 in `data/corpus_version.json`) |
| Documents | 121 pages (English) |
| Sections | 1,117 (each with a stable anchor) |
| Tokens | ~225k (`cl100k_base`); median 1,276 per page, max 13,584 |
| Code share | 35% of characters are in code blocks |
| By area | tutorial 51 · advanced 36 · top level 13 · how-to 12 · deployment 9 |

**What the cleaning does** (`scripts/build_corpus.py`):

- Resolves code includes (`{* ../../docs_src/... ln[a:b] title[...] *}`, `{!...!}`) into real code blocks, respecting line ranges, so examples are part of the text.
- Converts MkDocs admonitions (`/// tip`) and tabs (`//// tab | ...`) to plain Markdown, strips the HTML colouring from terminal output, removes images and keeps `<abbr>`/`<dfn>` explanations as text.
- Keeps Markdown headings and their explicit IDs (`{ #first-steps }`) as **stable anchors**.
- Excludes pages with no value for Q&A: release notes, community and meta pages, and the API `reference/` (generated from docstrings).
- **Fails loudly** on any syntax it does not explicitly handle, so content is never silently lost.

**Outputs** (frozen; the evaluation set will cite `doc_id#anchor`):

- `data/processed/docs.jsonl`: `{doc_id, title, path, url, text}`, one line per page
- `data/processed/sections.jsonl`: `{doc_id, anchor, heading, heading_path, level, char_start, char_end}`
- `data/processed/stats.json`: the statistics above

## Reproduce

```bash
python -m venv .venv
.venv/Scripts/activate        # Windows; use .venv/bin/activate on macOS/Linux
pip install -e .
python scripts/download_corpus.py   # ~18 MB tarball, extracts docs + examples
python scripts/build_corpus.py
python scripts/corpus_stats.py
```

## Attribution

The documentation text and code examples in `data/processed/` come from [FastAPI](https://github.com/fastapi/fastapi) by Sebastián Ramírez, licensed under the MIT License.
