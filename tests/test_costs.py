"""Cost and latency summaries over evaluation records."""

import pytest

from rag.costs import cost_summary, latency_summary, percentile, what_if
from rag.pricing import Usage, cost_usd


def rec(retrieve=20.0, generate=1000.0, inp=2000, out=200, judge=True, error=None):
    usage = {"generate": {"input_tokens": inp, "output_tokens": out,
                          "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0}}
    cost = {"generate": cost_usd("claude-haiku-5-5", Usage(inp, out)), "judge": 0.0}
    timings = {"retrieve": retrieve, "generate": generate}
    if judge:
        usage["judge"] = {"input_tokens": 3000, "output_tokens": 400,
                          "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0}
        cost["judge"] = cost_usd("claude-haiku-5-5", Usage(3000, 400))
        timings["judge"] = 2000.0
    if error:
        usage, timings = {}, {}
    return {"id": "q", "usage": usage, "cost_usd": cost, "timings_ms": timings,
            "error": error, "config": {"model": "claude-haiku-5-5"}}


# --- percentile ---

def test_percentile_interpolates():
    assert percentile([1, 2, 3, 4], 50) == 2.5
    assert percentile([10], 95) == 10
    assert percentile([0, 100], 95) == pytest.approx(95)
    assert percentile([3, 1, 2], 0) == 1 and percentile([3, 1, 2], 100) == 3


def test_percentile_rejects_empty_and_out_of_range():
    with pytest.raises(ValueError):
        percentile([], 50)
    with pytest.raises(ValueError):
        percentile([1], 101)


# --- latency ---

def test_latency_summary_per_stage_and_total():
    recs = [rec(retrieve=10, generate=1000), rec(retrieve=30, generate=3000)]
    s = latency_summary(recs)
    assert s["n"] == 2
    assert s["retrieve"]["p50"] == 20 and s["generate"]["max"] == 3000
    assert s["total"]["p50"] == pytest.approx(2020)  # retrieve + generate, judge excluded


def test_latency_summary_skips_errors():
    s = latency_summary([rec(), rec(error="APIError: boom")])
    assert s["n"] == 1


# --- cost ---

def test_cost_summary_means_and_per_thousand():
    recs = [rec(inp=2000, out=200), rec(inp=4000, out=400, judge=False)]
    s = cost_summary(recs)
    assert s["n"] == 2
    assert s["input_tokens"] == 3000 and s["output_tokens"] == 300
    total = sum(r["cost_usd"]["generate"] for r in recs)
    assert s["generate_total"] == pytest.approx(total)
    assert s["generate_per_query"] == pytest.approx(total / 2)
    assert s["generate_per_1000"] == pytest.approx(total / 2 * 1000)
    assert s["judge_total"] == pytest.approx(recs[0]["cost_usd"]["judge"])


def test_cost_summary_skips_errors():
    assert cost_summary([rec(), rec(error="x")])["n"] == 1


# --- what-if ---

def test_what_if_same_model_reproduces_actual_cost():
    recs = [rec(inp=2000, out=200), rec(inp=5000, out=300)]
    assert what_if(recs, "claude-haiku-5-5") == pytest.approx(cost_summary(recs)["generate_per_query"])


def test_what_if_other_model_reprices_tokens():
    recs = [rec(inp=1_000_000, out=0)]
    assert what_if(recs, "claude-opus-5-5") == pytest.approx(4.00)


def test_what_if_unknown_model():
    with pytest.raises(KeyError):
        what_if([rec()], "gpt-nothing")
