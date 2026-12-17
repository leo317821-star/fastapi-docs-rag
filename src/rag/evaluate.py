"""Run the evaluation set through retrieval, generation and the judge; one JSON record per item.

Retrieval is scored on the top max(ks) chunks; the answer is generated from the
top k, exactly as the live pipeline does. Output is appended item by item, so a
crashed or interrupted run resumes without paying again for finished items.
"""

from __future__ import annotations

import json
import time
from dataclasses import asdict
from pathlib import Path

import anthropic

from rag.generate import GenerationError
from rag.judge import Judge, JudgeError
from rag.metrics import KS, citation_check, is_idk, requirement_evidence, score_retrieval
from rag.pricing import cost_usd


def _ms(seconds: float) -> float:
    return round(seconds * 1000, 1)


def evaluate_item(item: dict, rag, judge: Judge | None, *, k: int, ranges, own_texts, ks=KS,
                  generate: bool = True) -> dict:
    answerable = item["category"] != "unanswerable"
    rec = {"id": item["id"], "question": item["question"], "category": item["category"],
           "difficulty": item.get("difficulty"), "answerable": answerable,
           "retrieval": None, "retrieved": [], "context": [], "answer": None, "judge": None,
           "usage": {}, "cost_usd": {"generate": 0.0, "judge": 0.0}, "timings_ms": {}, "error": None}

    t0 = time.perf_counter()
    hits = rag.retrieve(item["question"], max(max(ks), k))
    t1 = time.perf_counter()
    chunks = [h.chunk for h in hits]
    rec["retrieved"] = [{"doc_id": c.doc_id, "chunk_index": c.chunk_index, "char_start": c.char_start,
                         "char_end": c.char_end, "score": round(h.score, 4)} for c, h in zip(chunks, hits)]
    rec["timings_ms"]["retrieve"] = _ms(t1 - t0)
    if answerable:
        rec["retrieval"] = score_retrieval(item, chunks, ranges, requirement_evidence(item, own_texts), ks)

    if not generate:
        return rec
    context = hits[:k]
    rec["context"] = [{"n": i, "doc_id": h.chunk.doc_id, "chunk_index": h.chunk.chunk_index,
                       "title": h.chunk.title} for i, h in enumerate(context, 1)]
    try:
        gen = rag.generator.generate(item["question"], context)
    except (GenerationError, anthropic.APIError) as e:  # one failed item must not stop the run
        rec["error"] = f"{type(e).__name__}: {e}"
        return rec
    t2 = time.perf_counter()
    rec["timings_ms"]["generate"] = _ms(t2 - t1)
    rec["usage"]["generate"] = asdict(gen.usage)
    rec["cost_usd"]["generate"] = cost_usd(rag.generator.model, gen.usage)
    idk = is_idk(gen.text)
    cites = citation_check(gen.text, len(context))
    rec["answer"] = {"text": gen.text, "idk": idk, "cited": cites["cited"], "citations_valid": cites["valid"]}

    if idk:
        rec["judge"] = {"correctness": 0.0, "faithful": None} if answerable else None
        return rec
    try:
        v = judge.judge(item["question"], item["key_facts"], gen.text,
                        [f"{h.chunk.title}\n{h.chunk.content}" for h in context])
    except (JudgeError, anthropic.APIError) as e:
        rec["error"] = f"{type(e).__name__}: {e}"
        return rec
    rec["timings_ms"]["judge"] = _ms(time.perf_counter() - t2)
    rec["usage"]["judge"] = asdict(v.usage)
    rec["cost_usd"]["judge"] = cost_usd(judge.model, v.usage)
    rec["judge"] = {"correctness": v.correctness, "faithful": v.faithful,
                    "facts_present": v.facts_present, "reasons": v.reasons,
                    "unsupported_claims": v.unsupported_claims}
    return rec


def load_records(path: Path) -> dict[str, dict]:
    """Records by id; a later line for the same id replaces an earlier one."""
    if not path.exists():
        return {}
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            out[r["id"]] = r
    return out


def run_eval(items: list[dict], rag, judge: Judge, *, out_path: Path, k: int, ranges, own_texts,
             ks=KS, config: dict | None = None, progress=None) -> list[dict]:
    """Evaluate items not yet in out_path; redo those that errored or ran with another config.

    Retrying an item regenerates its answer, even when only the judge failed.
    """
    config = config or {}
    done = load_records(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    def finished(it):
        r = done.get(it["id"])
        return r is not None and not r.get("error") and r.get("config", {}) == config

    todo = [it for it in items if not finished(it)]
    with open(out_path, "a", encoding="utf-8", newline="\n") as f:
        for it in todo:
            rec = evaluate_item(it, rag, judge, k=k, ranges=ranges, own_texts=own_texts, ks=ks)
            rec["config"] = config
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            f.flush()
            done[it["id"]] = rec
            if progress:
                progress(rec)
    return [done[it["id"]] for it in items]
