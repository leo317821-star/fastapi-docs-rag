"""Evaluate the RAG on data/eval/questions.jsonl.

  python scripts/evaluate.py --retrieval-only          # free: retrieval metrics only
  python scripts/evaluate.py --limit 5                 # small paid smoke run
  python scripts/evaluate.py                           # full run: generate + judge

Writes data/eval/runs/<name>.jsonl (one record per item, resumable) and
<name>.summary.json. Never writes to the live query log.
"""

from __future__ import annotations

import argparse
import json
import subprocess
from datetime import datetime, timezone

from rag.config import settings
from rag.evalset import _section_index, load_evalset
from rag.evaluate import evaluate_item, run_eval
from rag.metrics import KS, section_ranges, summarize

EVAL_DIR = settings.processed_dir.parent / "eval"


def git_sha() -> str:
    try:
        # "-dirty" marks a run made with uncommitted code, which no commit reproduces
        return subprocess.run(["git", "describe", "--always", "--dirty"], capture_output=True,
                              text=True, check=True).stdout.strip()
    except Exception:
        return "unknown"


def pct(stat: dict) -> str:
    if stat.get("mean") is None:
        return "n/a"
    return f"{stat['mean']:.1%} [{stat['lo']:.1%}, {stat['hi']:.1%}] (n={stat['n']})"


def rate(r: dict) -> str:
    return "n/a" if r["rate"] is None else f"{r['count']}/{r['n']} ({r['rate']:.1%})"


def print_summary(s: dict, ks) -> None:
    print("\nRetrieval (answerable items)")
    for k in ks:
        a = s["retrieval"]["at"][str(k)]
        print(f"  @{k:<3} full hit {pct(a['full_hit'])} | req recall {a['req_recall']['mean']:.1%}"
              f" | evidence {a['evidence_recall']['mean']:.1%}")
    print(f"  MRR {s['retrieval']['mrr']['mean']:.3f}")
    if "abstention" in s:
        print("\nAnswers")
        print(f"  unanswerable -> IDK       {rate(s['abstention']['unanswerable_idk'])}")
        print(f"  answerable   -> false IDK {rate(s['abstention']['answerable_false_idk'])}")
        print(f"  correctness (key facts)   {pct(s['judge']['correctness'])}")
        print(f"  faithful (no unsupported) {pct(s['judge']['faithful'])}")
        print(f"  cited / citations valid   {rate(s['citations']['cited'])} / {rate(s['citations']['valid'])}")
        print(f"  errors                    {len(s['errors'])}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--name")
    ap.add_argument("--k", type=int, default=settings.top_k)
    ap.add_argument("--judge-model", default="claude-haiku-5-5")
    ap.add_argument("--judge-effort", default="high")
    ap.add_argument("--limit", type=int, help="only the first N items (smoke run)")
    ap.add_argument("--retrieval-only", action="store_true")
    ap.add_argument("--strategy", default=settings.strategy)
    ap.add_argument("--retriever", default=settings.retriever, choices=["dense", "bm25", "hybrid"])
    ap.add_argument("--rerank", action=argparse.BooleanOptionalAction, default=settings.rerank)
    args = ap.parse_args()

    from rag.store import PgStore

    p = settings.processed_dir
    docs = [json.loads(l) for l in open(p / "docs.jsonl", encoding="utf-8")]
    sections = [json.loads(l) for l in open(p / "sections.jsonl", encoding="utf-8")]
    items = [it for it in load_evalset(EVAL_DIR / "questions.jsonl") if it["status"] == "approved"]
    if args.limit:
        items = items[:args.limit]
    ranges = section_ranges(sections)
    own_texts = {f"{d}#{a}": t for (d, a), t in _section_index(docs, sections).items()}

    store = PgStore(settings.database_url)
    try:
        run(args, store, items, ranges, own_texts)
    finally:
        store.close()


def run(args, store, items, ranges, own_texts) -> None:
    from rag.embeddings import Embedder
    from rag.generate import Generator
    from rag.judge import Judge
    from rag.pipeline import RAG
    from rag.retrieval import build_retriever

    strategy = args.strategy
    n_chunks = store.count(strategy)
    if not n_chunks:
        raise SystemExit(f"strategy {strategy!r} is not indexed")
    embedder = Embedder()
    retriever = build_retriever(args.retriever, args.rerank, embedder, store, strategy)
    print(f"{len(items)} items · strategy {strategy} ({n_chunks} chunks) · {retriever.name} · k={args.k}")

    if args.retrieval_only:
        rag = RAG(embedder, store, Generator(None, settings.model, settings.effort),
                  strategy=strategy, k=args.k, log_path=None, retriever=retriever)
        records = [evaluate_item(it, rag, None, k=args.k, ranges=ranges, own_texts=own_texts,
                                 ks=KS, generate=False) for it in items]
        s = summarize(records, KS)
        print_summary({"retrieval": s["retrieval"]}, KS)
        return

    import anthropic
    client = anthropic.Anthropic()
    rag = RAG(embedder, store, Generator(client, settings.model, settings.effort),
              strategy=strategy, k=args.k, log_path=None, retriever=retriever)
    judge = Judge(client, args.judge_model, args.judge_effort)
    name = args.name or f"{strategy}-k{args.k}-{settings.model}"
    if retriever.name != "dense":
        name += f"-{retriever.name.replace('+', '-')}"
    if args.limit:
        name += f"-first{args.limit}"
    out = EVAL_DIR / "runs" / f"{name}.jsonl"

    def progress(rec):
        a = rec["answer"]
        flag = "ERR" if rec["error"] else ("IDK" if a and a["idk"] else "ok ")
        print(f"  {rec['id']} {flag} ${sum(rec['cost_usd'].values()):.4f}", flush=True)

    config = {"strategy": strategy, "retriever": args.retriever, "rerank": args.rerank,
              "chunks": n_chunks, "k": args.k,
              "model": settings.model, "effort": settings.effort,
              "judge_model": args.judge_model, "judge_effort": args.judge_effort}
    records = run_eval(items, rag, judge, out_path=out, k=args.k, ranges=ranges,
                       own_texts=own_texts, ks=KS, config=config, progress=progress)
    s = summarize(records, KS)
    s["config"] = {**config, "items": len(items), "git_sha": git_sha(),
                   "finished": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    s["cost_usd"] = {part: round(sum(r["cost_usd"].get(part, 0.0) for r in records), 4)
                     for part in ("generate", "judge")}
    out.with_suffix(".summary.json").write_text(json.dumps(s, indent=1), encoding="utf-8", newline="\n")
    print_summary(s, KS)
    print(f"\ncost: generate ${s['cost_usd']['generate']:.4f} · judge ${s['cost_usd']['judge']:.4f}")
    print(f"wrote {out} and {out.with_suffix('.summary.json').name}")


if __name__ == "__main__":
    main()
