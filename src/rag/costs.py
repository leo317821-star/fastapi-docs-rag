"""Cost and latency per query, from evaluation records (the per-item output of rag.evaluate).

Production cost and latency are retrieval + generation. The judge only exists
during evaluation, so it is reported apart and left out of the per-query total.
"""

from __future__ import annotations

from statistics import fmean

from rag.pricing import Usage, cost_usd


def percentile(values: list[float], p: float) -> float:
    """p-th percentile (0-100) with linear interpolation between closest ranks."""
    if not values:
        raise ValueError("percentile of an empty list")
    if not 0 <= p <= 100:
        raise ValueError(f"p must be in [0, 100], got {p}")
    xs = sorted(values)
    pos = (len(xs) - 1) * p / 100
    lo = int(pos)
    hi = min(lo + 1, len(xs) - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (pos - lo)


def _ok(records: list[dict]) -> list[dict]:
    return [r for r in records if not r.get("error") and "generate" in r.get("timings_ms", {})]


def _stats(values: list[float]) -> dict:
    return {"p50": percentile(values, 50), "p95": percentile(values, 95), "max": max(values)}


def latency_summary(records: list[dict]) -> dict:
    recs = _ok(records)
    ret = [r["timings_ms"]["retrieve"] for r in recs]
    gen = [r["timings_ms"]["generate"] for r in recs]
    return {"n": len(recs), "retrieve": _stats(ret), "generate": _stats(gen),
            "total": _stats([a + b for a, b in zip(ret, gen)])}


def cost_summary(records: list[dict]) -> dict:
    recs = _ok(records)
    gen = [r["cost_usd"]["generate"] for r in recs]
    total = sum(gen)
    return {
        "n": len(recs),
        "input_tokens": fmean(r["usage"]["generate"]["input_tokens"] for r in recs),
        "output_tokens": fmean(r["usage"]["generate"]["output_tokens"] for r in recs),
        "generate_total": total,
        "generate_per_query": total / len(recs),
        "generate_per_1000": total / len(recs) * 1000,
        "judge_total": sum(r["cost_usd"].get("judge", 0.0) for r in recs),
    }


def what_if(records: list[dict], model: str) -> float:
    """Mean generation cost per query had the same tokens been billed at `model`'s prices."""
    recs = _ok(records)
    return fmean(cost_usd(model, Usage(**r["usage"]["generate"])) for r in recs)
