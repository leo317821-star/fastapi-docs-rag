"""Compare retrieval strategies on the evaluation set (free: no API calls).

  python scripts/compare.py

The matrix is fixed in advance (no tuning on the evaluation set): 3 chunkings x
(dense, bm25, hybrid, dense+rerank, hybrid+rerank). Every strategy must be indexed
first (python scripts/index.py --strategy ...). Writes
data/eval/runs/compare-retrieval.json (per-item results included) and .md.
"""

from __future__ import annotations

import json

from rag.config import settings
from rag.evalset import _section_index, load_evalset
from rag.evaluate import evaluate_item
from rag.metrics import KS, paired_diff_ci, section_ranges, summarize

EVAL_DIR = settings.processed_dir.parent / "eval"
STRATEGIES = ["fixed-384", "fixed-256", "section-384"]
RETRIEVERS = [("dense", False), ("bm25", False), ("hybrid", False), ("dense", True), ("hybrid", True)]
BASELINE = ("fixed-384", "dense")


def main() -> None:
    from rag.embeddings import Embedder
    from rag.generate import Generator
    from rag.pipeline import RAG
    from rag.retrieval import Reranker, build_retriever
    from rag.store import PgStore

    p = settings.processed_dir
    docs = [json.loads(l) for l in open(p / "docs.jsonl", encoding="utf-8")]
    sections = [json.loads(l) for l in open(p / "sections.jsonl", encoding="utf-8")]
    items = [it for it in load_evalset(EVAL_DIR / "questions.jsonl")
             if it["status"] == "approved" and it["category"] != "unanswerable"]
    ranges = section_ranges(sections)
    own_texts = {f"{d}#{a}": t for (d, a), t in _section_index(docs, sections).items()}

    store = PgStore(settings.database_url)
    embedder, reranker = Embedder(), Reranker()
    rows, per_item = [], {}
    try:
        for strategy in STRATEGIES:
            n = store.count(strategy)
            if not n:
                raise SystemExit(f"strategy {strategy!r} is not indexed")
            for kind, rerank in RETRIEVERS:
                retriever = build_retriever(kind, rerank, embedder, store, strategy, reranker=reranker)
                rag = RAG(embedder, store, Generator(None, settings.model, settings.effort),
                          strategy=strategy, k=5, log_path=None, retriever=retriever)
                rag.retrieve("warm up the models", 5)
                recs = [evaluate_item(it, rag, None, k=5, ranges=ranges, own_texts=own_texts,
                                      ks=KS, generate=False) for it in items]
                ms = sum(r["timings_ms"]["retrieve"] for r in recs) / len(recs)  # retrieval only
                s = summarize(recs, KS)["retrieval"]
                key = f"{strategy}/{retriever.name}"
                per_item[key] = {r["id"]: {"full5": float(r["retrieval"]["at"][5]["full_hit"]),
                                           "ev5": r["retrieval"]["at"][5]["evidence_recall"],
                                           "rr": r["retrieval"]["rr"]} for r in recs}
                rows.append({"strategy": strategy, "retriever": retriever.name, "chunks": n,
                             "ms_per_query": round(ms, 1),
                             **{f"full@{k}": s["at"][str(k)]["full_hit"]["mean"] for k in (1, 3, 5, 10)},
                             **{f"evidence@{k}": s["at"][str(k)]["evidence_recall"]["mean"] for k in (5, 10)},
                             "mrr": s["mrr"]["mean"]})
                print(f"{key:28} full@5 {rows[-1]['full@5']:.1%}  ev@5 {rows[-1]['evidence@5']:.1%}  "
                      f"MRR {rows[-1]['mrr']:.3f}  {ms:.0f} ms/q", flush=True)
    finally:
        store.close()

    base = per_item[f"{BASELINE[0]}/{BASELINE[1]}"]
    ids = sorted(base)
    for row in rows:
        cur = per_item[f"{row['strategy']}/{row['retriever']}"]
        for m in ("full5", "ev5"):
            d, lo, hi = paired_diff_ci([base[i][m] for i in ids], [cur[i][m] for i in ids])
            row[f"delta_{m}"] = {"mean": d, "lo": lo, "hi": hi}

    out = EVAL_DIR / "runs" / "compare-retrieval"
    out.with_suffix(".json").write_text(json.dumps({"items": len(items), "rows": rows, "per_item": per_item},
                                                   indent=1), encoding="utf-8", newline="\n")
    out.with_suffix(".md").write_text(render(rows), encoding="utf-8", newline="\n")
    print(f"\nwrote {out.with_suffix('.json')} and .md")


def render(rows: list[dict]) -> str:
    def delta(d):
        sign = "**" if d["lo"] > 0 else ""
        return f"{sign}{d['mean'] * 100:+.1f} [{d['lo'] * 100:+.1f}, {d['hi'] * 100:+.1f}]{sign}"

    lines = ["| Chunking | Retriever | Full@1 | Full@3 | Full@5 | Full@10 | Evidence@5 | Evidence@10 | MRR "
             "| Δ full@5 vs base | Δ evidence@5 vs base | ms/query |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['strategy']} | {r['retriever']} | {r['full@1']:.1%} | {r['full@3']:.1%} | "
                     f"{r['full@5']:.1%} | {r['full@10']:.1%} | {r['evidence@5']:.1%} | {r['evidence@10']:.1%} | "
                     f"{r['mrr']:.3f} | {delta(r['delta_full5'])} | {delta(r['delta_ev5'])} | {r['ms_per_query']:.0f} |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    main()
