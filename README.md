# FastAPI Docs RAG — with a serious evaluation

A retrieval-augmented assistant that answers questions about **FastAPI** using its official documentation, built to be **measured**: a hand-written evaluation set, a comparison of retrieval strategies (chunking, hybrid search, reranking), a failure analysis, and cost/latency per query.

> Status: **Step 4 done** — baseline measured on the 100-question set: 84% of answerable questions fully retrieved in the top 5, 82% of key facts in the answers, 12/12 unanswerable questions refused. Next: step 5, strategy comparison.

## Roadmap

- [x] **1. Corpus** — pinned, cleaned, citable FastAPI docs
- [x] **2. Baseline RAG** — chunking → local embeddings → pgvector → Claude → FastAPI + web page
- [x] **3. Evaluation set** — 100 questions with expected answer, key facts and gold `doc_id#anchor` sources ([data/eval](data/eval/README.md))
- [x] **4. Baseline metrics** — Recall@k, MRR, answer correctness, faithfulness ([results](#baseline-results))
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
| Metrics | tokens → USD (`rag/pricing.py`), ms for retrieve / generate / total | every query appended to `data/logs/queries.jsonl` |

Each chunk keeps `doc_id`, exact `char_start/char_end` and the section `anchors` it covers, so retrieval can be scored against `doc_id#anchor` gold labels whatever the chunking strategy.

## Baseline results

`fixed-384`, k=5, `claude-haiku-5-5` (effort `low`), on all 100 questions. Brackets are 95% bootstrap intervals; with 88 answerable questions, differences of a few points are noise.

**Retrieval** (88 answerable questions; free to compute, no API calls)

| k | Fully retrieved | Requirement recall | Evidence in context |
|---|---|---|---|
| 1 | 47.7% [37.5, 58.0] | 54.1% | 41.9% |
| 3 | 70.5% [60.2, 79.5] | 77.0% | 59.9% |
| **5** | **84.1% [76.1, 90.9]** | **87.8%** | **73.3%** |
| 10 | 93.2% [87.5, 97.7] | 94.5% | 83.3% |
| 20 | 93.2% [87.5, 97.7] | 94.5% | 90.0% |

MRR 0.742. *Fully retrieved*: every part of the answer has a matching section in the top k. *Evidence in context*: the literal quote that answers it is inside a retrieved chunk. The 11-point gap at k=5 is the step-2 JWT failure at scale: the right section, but not the passage with the answer. At k=5, fully retrieved by category: factual 38/38, how-to 21/25, multi-section 9/15, vague 6/10.

**Answers**

| | |
|---|---|
| Unanswerable → "I don't know" | 12/12 |
| Answerable → wrongly "I don't know" | 4/88 (q056, q058, q070, q095) |
| Key facts stated (judge) | 82.0% [74.8, 88.1] |
| No unsupported claims (judge) | 86.9% [79.7, 92.9] of 84 answers |
| Citations present and in range | 84/84 |

Cost of the run: $0.043 generation + $0.057 judge.

**The judge** is `claude-haiku-5-5` (effort `high`) with a JSON-schema output: it marks each key fact present or missing and lists claims the retrieved passages don't support. Its prompt was fixed twice on a 5-question smoke run, where it flagged supported paraphrases and remarks about the context as unsupported. A person then checked 15 verdicts from the full run, chosen to over-represent failures (6 unfaithful, 5 partially correct, 2 zero, 2 perfect), and agreed with all 15 (`data/eval/runs/judge-check.md`). This is a small sample, so the judge numbers carry more uncertainty than their intervals show.

Run it: `python scripts/evaluate.py --retrieval-only` (free), `python scripts/evaluate.py` (about $0.10). Per-item records are in `data/eval/runs/`. The run was made with the code committed as `9c31397`; its summary records the previous commit, because the code was not yet committed when it ran.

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
