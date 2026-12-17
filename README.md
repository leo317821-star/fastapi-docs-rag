# FastAPI Docs RAG — with a serious evaluation

A retrieval-augmented assistant that answers questions about **FastAPI** using its official documentation, built to be **measured**: a hand-written evaluation set, a comparison of retrieval strategies (chunking, hybrid search, reranking), a failure analysis, and cost/latency per query.

> Status: **Step 3 in progress** — 100 evaluation questions drafted and machine-validated against the frozen corpus; human review pending. Step 2 (baseline RAG) is done and verified end to end.

## Roadmap

- [x] **1. Corpus** — pinned, cleaned, citable FastAPI docs
- [x] **2. Baseline RAG** — chunking → local embeddings → pgvector → Claude → FastAPI + web page
- [ ] **3. Evaluation set** — 100 questions with expected answer, key facts and gold `doc_id#anchor` sources ([data/eval](data/eval/README.md)) *(drafted and validated; human review pending)*
- [ ] 4. Baseline metrics (Recall@k, MRR, answer correctness, faithfulness)
- [ ] 5. Strategy comparison table (chunking, hybrid BM25 + vectors, reranking)
- [ ] 6. "When it fails and why"
- [ ] 7. Cost and latency per query

## Architecture (baseline)

```
question ─► bge-small-en-v1.5 (local, CPU) ─► pgvector exact cosine top-k ─► Claude Haiku 5.5 ─► answer + [n] citations
                                                                                            └─► cost (USD) + latency per stage, logged
```

| Piece | Choice | Why |
|---|---|---|
| Chunking `fixed-384` | 384-token windows, 64 overlap, **measured with the embedding model's own tokenizer**; page title prepended | bge truncates silently at 512 tokens; measuring with another tokenizer would cut code-heavy chunks |
| Embeddings | `BAAI/bge-small-en-v1.5` via fastembed (384-d), query instruction prefix | free, local, reproducible |
| Vector store | Postgres + pgvector, **exact** search (no ANN index) | ~900 rows: exact is milliseconds and never drops neighbours, so strategy comparisons stay unbiased |
| Generation | `claude-haiku-5-5`, effort `low`, answer only from context, cite `[n]`, else "I don't know" | cheap and fast baseline; model is configurable |
| Metrics | tokens → USD (`rag/pricing.py`), ms for embed / search / generate | every query appended to `data/logs/queries.jsonl` |

Each chunk keeps `doc_id`, exact `char_start/char_end` and the section `anchors` it covers, so retrieval can be scored against `doc_id#anchor` gold labels whatever the chunking strategy.

## Baseline smoke test

Four questions through the live API (`fixed-384`, k=5, `claude-haiku-5-5`, effort `low`). This is not the evaluation, just a first look:

| Question | Expected page in top 5 | Answer | Cost | Latency |
|---|---|---|---|---|
| How do I declare an optional query parameter? | yes | correct, cited, with code | $0.00041 | 2.0 s |
| How do I hash passwords when using OAuth2 with JWT tokens? | yes | **partial**: says the hashing code is not in the context | $0.00062 | 3.6 s |
| How do I run FastAPI with multiple worker processes? | yes | correct, cited, with commands | $0.00044 | 1.9 s |
| How do I configure the Django ORM? *(not in the docs)* | n/a | "I don't know based on the FastAPI docs." | $0.00029 | 0.9 s |

Embedding and search take under 60 ms; almost all latency is generation. The second row is the first failure case: the page is retrieved, but the chunk containing the hashing code is not in the top 5. That is a chunking and ranking problem the evaluation will have to measure.

## Tests

Tests come first in this project: the corpus builder has tests checked against deliberate mutations of the code (they caught YAML front matter leaking into two pages), and every module of the RAG was written test-first.

```bash
pytest                 # unit tests: no network, DB or model (default)
pytest -m slow         # loads the embedding model
pytest -m db           # needs the database (docker compose up -d); skipped with the reason otherwise
pytest -m api          # calls the real Claude API (needs credentials)
```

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

## Run it

```bash
python -m venv .venv
.venv/Scripts/activate        # Windows; use .venv/bin/activate on macOS/Linux
pip install -e ".[dev]"
cp .env.example .env

# corpus (already committed in data/processed; only needed to rebuild it)
python scripts/download_corpus.py   # ~18 MB tarball, extracts docs + examples
python scripts/build_corpus.py
python scripts/corpus_stats.py

# index and serve
docker compose up -d                # Postgres + pgvector on localhost:5433
python scripts/index.py --strategy fixed-384
uvicorn rag.api:app                 # open http://127.0.0.1:8000
```

Claude credentials: `ant auth login` (browser sign-in to a Claude Console account), or set `ANTHROPIC_API_KEY` in `.env`.

## Attribution

The documentation text and code examples in `data/processed/` come from [FastAPI](https://github.com/fastapi/fastapi) by Sebastián Ramírez, licensed under the MIT License.
