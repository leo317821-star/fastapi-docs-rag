# FastAPI Docs RAG — with a serious evaluation

A retrieval-augmented assistant that answers questions about **FastAPI** using its official documentation, built to be **measured**: a hand-written evaluation set, a comparison of retrieval strategies (chunking, hybrid search, reranking), a failure analysis, and cost/latency per query.

> Status: **All 7 steps done.** Baseline (k=5): 84% of answerable questions fully retrieved in the top 5, 82% of key facts stated, 12/12 unanswerable questions refused, about 1.9 s and $0.0004 per query. **Default is now k=8**: 87% of key facts stated, same latency, $0.0006 per query ([why](#more-context-k8-the-new-default)). See [strategy comparison](#strategy-comparison), [failure analysis](#when-it-fails-and-why) and [cost and latency](#cost-and-latency).

## Roadmap

- [x] **1. Corpus** — pinned, cleaned, citable FastAPI docs
- [x] **2. Baseline RAG** — chunking → local embeddings → pgvector → Claude → FastAPI + web page
- [x] **3. Evaluation set** — 100 questions with expected answer, key facts and gold `doc_id#anchor` sources ([data/eval](data/eval/README.md))
- [x] **4. Baseline metrics** — Recall@k, MRR, answer correctness, faithfulness ([results](#baseline-results))
- [x] **5. Strategy comparison** — chunking, hybrid BM25 + vectors, reranking ([results](#strategy-comparison))
- [x] **6. When it fails and why** — repeated baseline, failure stages and hand-annotated causes ([results](#when-it-fails-and-why))
- [x] **7. Cost and latency per query** ([results](#cost-and-latency))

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

## Strategy comparison

The matrix was fixed before running it, with no tuning on the evaluation set: 3 chunkings × 5 retrievers.

- **Chunkings:**
  - `fixed-384`: the baseline;
  - `fixed-256`: 256-token windows with 48 tokens of overlap;
  - `section-384`: consecutive sections packed into chunks of up to 384 tokens. It breaks only at headings, and windows a long section on its own.
- **Retrievers:**
  - `dense`: the baseline;
  - `bm25`: pure Python, and keeps identifiers like `response_model_exclude_unset` whole;
  - `hybrid`: reciprocal rank fusion of the dense and BM25 top 50 (k=60);
  - `+rerank`: `BAAI/bge-reranker-base`, a local cross-encoder, reorders the top 20.

**Retrieval** on the 88 answerable questions. The Δ columns are percentage points against `fixed-384/dense`, with 95% paired-bootstrap intervals; **bold** means the interval is above zero. ms/query is the retrieval time on this laptop's CPU.

| Chunking | Retriever | Full@1 | Full@3 | Full@5 | Full@10 | Evidence@5 | Evidence@10 | MRR | Δ full@5 vs base | Δ evidence@5 vs base | ms/query |
|---|---|---|---|---|---|---|---|---|---|---|---|
| fixed-384 | dense | 47.7% | 70.5% | 84.1% | 93.2% | 73.3% | 83.3% | 0.742 | +0.0 [+0.0, +0.0] | +0.0 [+0.0, +0.0] | 17 |
| fixed-384 | bm25 | 42.0% | 65.9% | 78.4% | 81.8% | 70.8% | 77.1% | 0.648 | -5.7 [-14.8, +3.4] | -2.5 [-11.7, +7.0] | 2 |
| fixed-384 | hybrid | 54.5% | 75.0% | 84.1% | 86.4% | 79.5% | 85.8% | 0.766 | +0.0 [-8.0, +8.0] | +6.2 [-2.3, +14.8] | 19 |
| fixed-384 | dense+rerank | 53.4% | 77.3% | 87.5% | 88.6% | 78.1% | 82.7% | 0.751 | +3.4 [-3.4, +11.4] | +4.8 [-4.0, +13.9] | 6989 |
| fixed-384 | hybrid+rerank | 53.4% | 76.1% | 83.0% | 88.6% | 77.0% | 83.8% | 0.746 | -1.1 [-10.2, +6.8] | +3.7 [-5.7, +13.1] | 8764 |
| fixed-256 | dense | 45.5% | 76.1% | 79.5% | 84.1% | 68.9% | 77.3% | 0.693 | -4.5 [-11.4, +2.3] | -4.4 [-11.7, +3.4] | 27 |
| fixed-256 | bm25 | 46.6% | 68.2% | 73.9% | 78.4% | 62.7% | 70.4% | 0.647 | -10.2 [-20.5, +0.0] | -10.6 [-19.7, -0.6] | 2 |
| fixed-256 | hybrid | 47.7% | 70.5% | 78.4% | 84.1% | 68.2% | 80.5% | 0.693 | -5.7 [-13.6, +2.3] | -5.1 [-14.2, +4.5] | 26 |
| fixed-256 | dense+rerank | 58.0% | 71.6% | 79.5% | 86.4% | 73.3% | 81.2% | 0.769 | -4.5 [-13.6, +4.5] | +0.0 [-8.5, +8.0] | 5672 |
| fixed-256 | hybrid+rerank | 59.1% | 72.7% | 77.3% | 86.4% | 71.3% | 81.2% | 0.775 | -6.8 [-15.9, +2.3] | -2.0 [-10.8, +7.4] | 5651 |
| section-384 | dense | 45.5% | 68.2% | 76.1% | 85.2% | 75.5% | 83.3% | 0.676 | -8.0 [-14.8, -1.1] | +2.2 [-6.3, +11.0] | 25 |
| section-384 | bm25 | 40.9% | 62.5% | 70.5% | 77.3% | 66.8% | 74.6% | 0.634 | -13.6 [-23.9, -4.5] | -6.5 [-17.3, +5.1] | 2 |
| section-384 | hybrid | 46.6% | 69.3% | 79.5% | 86.4% | 74.6% | 85.4% | 0.681 | -4.5 [-13.6, +3.4] | +1.3 [-8.5, +11.9] | 21 |
| section-384 | dense+rerank | 52.3% | 71.6% | 79.5% | 89.8% | 79.4% | 85.6% | 0.741 | -4.5 [-13.6, +4.5] | +6.1 [-3.6, +15.9] | 7177 |
| section-384 | hybrid+rerank | 51.1% | 75.0% | 81.8% | 90.9% | 82.2% | 89.0% | 0.750 | -2.3 [-11.4, +6.8] | +8.9 [-0.8, +18.8] | 6913 |

**Answers** for the baseline and the two best configurations by evidence@5 (same generator and judge as step 4, about $0.10 per run):

| Configuration | Evidence@5 | Key facts stated | Δ vs base | No unsupported claims | Δ vs base | Wrongly "I don't know" | Unanswerable refused |
|---|---|---|---|---|---|---|---|
| fixed-384 / dense (base) | 73.3% | 82.0% | | 86.9% | | 4/88 | 12/12 |
| fixed-384 / hybrid | 79.5% | 80.3% | -1.7 [-8.1, +4.7] | 81.7% | -4.9 [-13.6, +2.5] | 6/88 | 12/12 |
| section-384 / hybrid+rerank | 82.2% | 79.3% | -2.7 [-9.9, +4.0] | 80.5% | -6.2 [-16.2, +3.8] | 6/88 | 12/12 |

**What this shows**

- **No configuration is a confident improvement.**
  - The largest gain in evidence@5 is `section-384/hybrid+rerank`, +8.9 points, but its interval is [-0.8, +18.8]. With 88 questions, differences under about 9 points cannot be told apart from noise.
  - `fixed-384/hybrid` gets most of that gain (+6.2) for 2 ms extra.
  - BM25 alone, and 256-token chunks, are clearly worse. `fixed-256/bm25` loses 10.6 points of evidence@5, with an interval entirely below zero.
- **Better retrieval did not mean better answers.**
  - Both candidates put the answer passage in the context more often, yet scored slightly lower on key facts and on faithfulness. Every difference is inside its interval.
  - Answer-level scores also move between runs, because generation is not deterministic. That run-to-run noise was not measured separately.
- **Hybrid trades depth for precision.** With `fixed-384`, hybrid raises full@1 from 47.7% to 54.5%, but lowers full@10 from 93.2% to 86.4%. Fusion pushes BM25 matches into the top 10 and displaces dense hits.
- **Reranking is too slow on CPU for this app.** At 6–9 s per query, it would add more latency than generation does (1–4 s). It would only make sense on a GPU, or with a smaller model.
- **The defaults stay `fixed-384` + `dense`.** No alternative earned a change.

**Caveats**

- The same 100 questions were used to choose and to measure. There is no held-out set, so even the best row is optimistic.
- `section-384` produces some heading-only chunks of a few tokens: a short section before a long one is not merged. This was found in review after the run and left as it was, so the results describe the strategy as tested.

Reproduce: index each strategy with `python scripts/index.py --strategy <name>`. Then run `python scripts/compare.py` (free; about 25 minutes, mostly reranking) and `python scripts/evaluate.py --strategy <name> --retriever hybrid [--rerank]` (about $0.10 per run).

## When it fails and why

The baseline (`fixed-384` + `dense`, k=5) was evaluated a second time with the same configuration (about $0.10), to separate real failures from noise. Retrieval is deterministic; generation and judging are not.

**Run-to-run noise**

| | Run 1 | Run 2 | Agreement |
|---|---|---|---|
| Key facts stated | 82.0% | 82.0% | same score on 78/88 questions |
| No unsupported claims | 86.9% | 89.2% | same verdict on 74/83 answers |
| Questions fully right | 71/100 | 71/100 | same failure stage on 85/100 |

15 questions change outcome between two identical runs. That puts the step-5 answer comparison in perspective. The two alternative configurations "broke" 13 and 18 questions that the baseline got right, and 5 and 9 of those are among the 14 questions that also flip between baseline runs. Differences of 2–6 points in answer metrics are within what this noise produces on its own.

**Where each question breaks.** Each question is assigned the first stage that fails, in pipeline order:
1. `retrieval`: a gold section is missing from the top 5.
2. `passage`: the section is retrieved, but the sentence holding the answer is in a chunk outside the top 5.
3. `false_idk`: the model says "I don't know" with the evidence in front of it.
4. `incomplete`: the answer misses key facts.
5. `unsupported`: the answer has claims the passages don't support.

A question whose answer has every key fact and no unsupported claim counts as right, even when retrieval missed a gold section.

| Stage | Run 1 | Run 2 |
|---|---|---|
| ok (incl. 12/12 unanswerable refused) | 71 | 71 |
| retrieval | 12 | 11 |
| passage | 5 | 6 |
| incomplete | 8 | 7 |
| unsupported | 4 | 5 |

The model never refused a question while holding the evidence (`false_idk` is 0). Every "I don't know" on an answerable question came after a retrieval miss.

**Causes of the 22 stable failures** (fail in both runs). Each was read and annotated by hand in [`data/eval/failure-notes.jsonl`](data/eval/failure-notes.jsonl); the full report, with each question, its retrieved chunks and the missing facts, is in [`data/eval/failures.md`](data/eval/failures.md).

| Cause | Count | What happens |
|---|---|---|
| similar page outranks | 5 | another page on a nearby topic fills the top slots |
| answer split across chunks | 4 | the right section is retrieved, but the key sentence is in a neighbouring chunk |
| multi-part question | 4 | one part of the question is retrieved and answered, the other is not |
| judge error | 3 | the answer is right; the judge wanted an implied fact stated, or penalised a fair inference |
| vocabulary gap | 3 | the question's words never meet the docs' words |
| omits key fact | 2 | the evidence is in the context, but the answer leaves it out |
| adds knowledge | 1 | the answer adds details that are not in the passages |

16 of the 22 are retrieval problems; 3 of the remaining 6 are the judge being strict, not wrong answers.

**Examples**

- **q021**: *"In the JWT login example, how are user passwords stored and checked?"* (vocabulary gap)
  - The docs call it "hash and verify". The section is first found at rank 7, behind other chunks of the same page.
  - The answer explains hashing in general but never names pwdlib or Argon2.
- **q056**: *"How do I make my app send anyone who comes in over plain http to https?"* (similar page)
  - The HTTPS deployment page fills all five slots, and `HTTPSRedirectMiddleware` is not in the top 20.
  - The model correctly says it doesn't know.
- **q087**: *"Can going from FastAPI 0.112.0 to 0.112.1 break my code?"* (omits key fact)
  - The answer is right that patch releases shouldn't break code.
  - It leaves out that below 1.0.0, minor releases can break it, even though the same chunk says so.
- **q079**: Docker shutdown takes 10 seconds (judge error)
  - The answer recommends exec-form `CMD`, as the docs do.
  - The judge counted "your CMD is probably in shell form" as unsupported.

**What this suggests**

- **The weak point is reaching the right section, not generation.**
  - Questions phrased in the user's words ("squeeze", "swagger page", "stored and checked") would benefit from query rewriting before search, such as HyDE or asking the model for the docs' terms.
  - Multi-part questions would benefit from splitting the question and retrieving for each part.
- **Hybrid search and reranking help some of these but not all.** Hybrid fixes q054 and q095; the reranker on section chunks also fixes q034, q045 and q079. They break other questions, and many of those breaks are within run-to-run noise. Measuring that properly would take several runs per configuration.
- **The judge is a source of error too.** 3 of 22 stable failures are judge strictness, so the key-fact score probably understates answer quality by a few points.

Reproduce: `python scripts/failures.py` (free; reads the runs in `data/eval/runs/`).

## More context: k=8 (the new default)

Step 4 showed the right section often sits just below the cut: fully retrieved rises from 84% at k=5 to 93% at k=10. So one change was decided in advance and measured once: send the model 8 chunks instead of 5, everything else unchanged (`fixed-384`, dense, `claude-haiku-5-5`, effort `low`).

| | k=5 (run 1) | k=5 (run 2) | **k=8** |
|---|---|---|---|
| Key facts stated | 82.0% | 82.0% | **87.0%** [80.8, 92.2] |
| Faithful | 86.9% | 89.2% | 88.2% |
| Fully correct answers | 71 | 71 | 73 |
| "I don't know" when answerable | 4 | 5 | 3 |
| Unanswerable refused | 12/12 | 12/12 | 12/12 |
| Input tokens / query | 2,694 | 2,694 | 4,171 |
| $ / 1000 queries | $0.43 | $0.42 | $0.58 |
| Total latency p50 / p95 | 1.90 / 4.46 s | 1.74 / 3.38 s | 1.78 / 3.52 s |

- **Key facts: +5.0 points against each k=5 run**, paired 95% interval [+1.1, +9.2]. Two identical k=5 runs differed by +0.0 [-2.7, +2.7], so this is above run-to-run noise. It is the only change in the project whose interval excludes zero.
- **Faithfulness does not drop**: the difference is within noise against both runs. More context did not make the model add more unsupported claims.
- **It fixes 3 of the 22 stable failures** (q045, q063, q087), and *"What does Path() do?"*, which said "I don't know" at k=5 because the right page ranks 6th.
- **Cost +35%**, still under a tenth of a cent per query; latency is unchanged, because generation time depends mostly on output length.
- **Caveat:** the same 100 questions chose and measured this change. It was one pre-declared change based on the step-4 retrieval curve, not the best of many tries, so the risk of overfitting is small, but a fresh question set would confirm it.

The k=8 run cost $0.125 (generation $0.058, judge $0.067). Reproduce: `python scripts/evaluate.py --k 8` (paid).

## Cost and latency

All figures come from the evaluation runs already recorded (100 questions each), so measuring them cost nothing. Latency is this laptop's CPU plus the round trip to the Claude API. The judge runs only during evaluation and is left out.

| Configuration | Retrieve p50 | Generate p50 | Total p50 | Total p95 | $ / query | $ / 1000 queries |
|---|---|---|---|---|---|---|
| fixed-384 / dense (run 1) | 35 ms | 1.87 s | 1.90 s | 4.46 s | $0.00043 | $0.43 |
| fixed-384 / dense (run 2) | 30 ms | 1.72 s | 1.74 s | 3.38 s | $0.00042 | $0.42 |
| fixed-384 / hybrid | 36 ms | 1.60 s | 1.63 s | 3.48 s | $0.00042 | $0.42 |
| section-384 / hybrid+rerank | 4.33 s | 1.74 s | 6.11 s | 7.81 s | $0.00037 | $0.37 |

- **Generation is the time and the money.**
  - With dense or hybrid retrieval, retrieval is about 2% of the wait.
  - A query sends about 2,700 input tokens (five 384-token chunks plus the prompt) and gets about 300 back.
  - The slowest query took 13 s in run 1 and under 6 s in run 2, so the tail is API variance, not the pipeline.
- **The reranker more than triples latency for no measurable gain** (step 5). It scores 20 passages with a cross-encoder on CPU. Its slightly lower token cost comes from shorter section chunks, not from reranking.
- **Haiku keeps it cheap.** The same tokens would cost $8.57 per 1000 queries on Sonnet 5.5 and $17.14 on Opus 5.5, against $0.43 on Haiku 5.5. That is only the price side: another model would also answer differently, and that was not measured.
- **Cold start is small:**
  - the embedding model loads in 1.0 s;
  - the BM25 index builds in 0.1 s;
  - the reranker loads in 2.4 s, after a one-time download of about 1 GB.
- **Evaluation cost.** The four 100-question runs cost $0.38 in total, generation and judge together; the judge accounts for about 57% of that.

Full tables, including the 15 retrieval configurations, are in [`data/eval/costs.md`](data/eval/costs.md). Reproduce them with `python scripts/costs.py` (free; needs the database for the BM25 timing).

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
