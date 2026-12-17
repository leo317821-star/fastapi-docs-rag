"""Retrieval and answer metrics: pure functions over synthetic chunks and records."""

from types import SimpleNamespace

import pytest

from rag.generate import IDK
from rag.metrics import (
    chunk_hits_section,
    citation_check,
    is_idk,
    mean_ci,
    requirement_evidence,
    score_retrieval,
    summarize,
)

# doc "d": section a owns [0, 100), section b owns [100, 1100) (long)
RANGES = {("d", "a"): (0, 100), ("d", "b"): (100, 1100), ("e", "x"): (0, 300)}


def chunk(doc, start, end, content=""):
    return SimpleNamespace(doc_id=doc, char_start=start, char_end=end, content=content)


# --- hit rule: overlap >= 25% of min(section own length, chunk length) ---

def test_chunk_containing_whole_short_section_hits():
    assert chunk_hits_section(chunk("d", 0, 900), "d#a", RANGES)


def test_chunk_touching_a_sliver_of_short_section_misses():
    # overlaps 20 of section a's 100 chars; min(100, 400) = 100 -> needs 25
    assert not chunk_hits_section(chunk("d", 80, 480), "d#a", RANGES)


def test_chunk_overlapping_a_quarter_of_short_section_hits():
    assert chunk_hits_section(chunk("d", 75, 475), "d#a", RANGES)


def test_chunk_inside_long_section_hits():
    assert chunk_hits_section(chunk("d", 300, 700), "d#b", RANGES)


def test_chunk_from_other_doc_misses():
    assert not chunk_hits_section(chunk("e", 0, 300), "d#a", RANGES)


def test_unknown_ref_raises():
    with pytest.raises(KeyError):
        chunk_hits_section(chunk("d", 0, 100), "d#nope", RANGES)


# --- evidence grouped by requirement ---

def test_requirement_evidence_maps_quotes_to_their_requirement():
    own = {"d#a": "alpha text here", "d#b": "beta words", "e#x": "gamma"}
    item = {"gold": [["d#a"], ["d#b", "e#x"]], "evidence": ["beta", "alpha", "gamma"]}
    assert requirement_evidence(item, own) == [["alpha"], ["beta", "gamma"]]


# --- per-item retrieval scores ---

ITEM = {"gold": [["d#a"], ["d#b", "e#x"]]}
EVID = [["alpha"], ["beta"]]
CHUNKS = [
    chunk("z", 0, 100, "noise"),            # rank 1: no hit
    chunk("d", 0, 100, "alpha"),            # rank 2: hits req 0
    chunk("z", 100, 200, "noise"),          # rank 3
    chunk("e", 0, 300, "beta inside"),      # rank 4: hits req 1 (alternative e#x)
]


def test_score_retrieval_full_hit_needs_every_requirement():
    s = score_retrieval(ITEM, CHUNKS, RANGES, EVID, ks=(1, 2, 4))
    assert [s["at"][k]["full_hit"] for k in (1, 2, 4)] == [False, False, True]


def test_score_retrieval_requirement_recall_is_fraction():
    s = score_retrieval(ITEM, CHUNKS, RANGES, EVID, ks=(1, 2, 4))
    assert [s["at"][k]["req_recall"] for k in (1, 2, 4)] == [0.0, 0.5, 1.0]


def test_score_retrieval_reciprocal_rank_of_first_gold_chunk():
    s = score_retrieval(ITEM, CHUNKS, RANGES, EVID, ks=(4,))
    assert s["rr"] == 0.5
    assert s["first_hit_rank"] == 2


def test_score_retrieval_rr_zero_when_nothing_hits():
    s = score_retrieval(ITEM, [chunk("z", 0, 10, "x")], RANGES, EVID, ks=(1,))
    assert s["rr"] == 0.0 and s["first_hit_rank"] is None


def test_score_retrieval_evidence_recall_counts_quotes_in_retrieved_text():
    s = score_retrieval(ITEM, CHUNKS, RANGES, EVID, ks=(2, 4))
    assert s["at"][2]["evidence_recall"] == 0.5
    assert s["at"][4]["evidence_recall"] == 1.0


def test_score_retrieval_k_beyond_results_uses_all():
    s = score_retrieval(ITEM, CHUNKS, RANGES, EVID, ks=(10,))
    assert s["at"][10]["full_hit"] is True


# --- answers ---

def test_is_idk_exact_and_normalized():
    assert is_idk(IDK)
    assert is_idk(f'  "{IDK}"\n')
    assert is_idk(IDK.upper())


def test_is_idk_false_for_real_answer_mentioning_it():
    assert not is_idk(f"Use Query [1]. {IDK}")
    assert not is_idk("Use Query(min_length=3) [1].")


def test_citation_check():
    assert citation_check("A [1] and B [2][3].", 5) == {"cited": True, "valid": True}
    assert citation_check("A [6].", 5) == {"cited": True, "valid": False}
    assert citation_check("A [0].", 5) == {"cited": True, "valid": False}
    assert citation_check("No citations.", 5) == {"cited": False, "valid": True}


# --- aggregation ---

def test_mean_ci_bounds_contain_mean_and_are_deterministic():
    vals = [1, 0, 1, 1, 0, 1, 0, 1, 1, 1]
    m, lo, hi = mean_ci(vals)
    assert m == pytest.approx(0.7)
    assert lo <= m <= hi
    assert mean_ci(vals) == (m, lo, hi)


def test_mean_ci_constant_values_have_zero_width():
    assert mean_ci([1, 1, 1]) == (1.0, 1.0, 1.0)


def record(id_, category, *, full5=None, idk=False, correctness=None, faithful=None,
           cited=True, valid=True, error=None):
    answerable = category != "unanswerable"
    retrieval = None
    if answerable:
        at = {k: {"full_hit": full5, "req_recall": 1.0 if full5 else 0.0,
                  "evidence_recall": 1.0 if full5 else 0.0} for k in (1, 5)}
        retrieval = {"rr": 1.0 if full5 else 0.0, "first_hit_rank": 1 if full5 else None, "at": at}
    answer = None if error else {"idk": idk, "cited": cited, "citations_valid": valid}
    judge = None if correctness is None and faithful is None else {
        "correctness": correctness, "faithful": faithful}
    return {"id": id_, "category": category, "answerable": answerable,
            "retrieval": retrieval, "answer": answer, "judge": judge, "error": error}


RECORDS = [
    record("q1", "factual", full5=True, correctness=1.0, faithful=True),
    record("q2", "factual", full5=False, correctness=0.5, faithful=False),
    record("q3", "how-to", full5=True, idk=True, correctness=0.0, faithful=None),
    record("q4", "unanswerable", idk=True),
    record("q5", "unanswerable", idk=False, faithful=False, cited=False),
    record("q6", "how-to", error="GenerationError: refusal"),
]
RECORDS[5]["retrieval"] = {"rr": 0.0, "first_hit_rank": None,
                           "at": {k: {"full_hit": False, "req_recall": 0.0,
                                      "evidence_recall": 0.0} for k in (1, 5)}}


def test_summarize_retrieval_over_answerable_only():
    s = summarize(RECORDS, ks=(1, 5))
    r = s["retrieval"]["at"]["5"]["full_hit"]
    assert r["n"] == 4 and r["count"] == 2 and r["mean"] == pytest.approx(0.5)
    assert s["retrieval"]["mrr"]["mean"] == pytest.approx(0.5)


def test_summarize_abstention_both_directions():
    a = summarize(RECORDS, ks=(1, 5))["abstention"]
    assert a["unanswerable_idk"] == {"count": 1, "n": 2, "rate": 0.5}
    assert a["answerable_false_idk"] == {"count": 1, "n": 3, "rate": pytest.approx(1 / 3)}


def test_summarize_judge_scores():
    j = summarize(RECORDS, ks=(1, 5))["judge"]
    # correctness over answerable items with an answer (IDK counts as 0)
    assert j["correctness"]["n"] == 3 and j["correctness"]["mean"] == pytest.approx(0.5)
    # faithfulness over non-IDK answers that were judged
    assert j["faithful"]["n"] == 3 and j["faithful"]["count"] == 1


def test_summarize_citations_over_non_idk_answers():
    c = summarize(RECORDS, ks=(1, 5))["citations"]
    assert c["cited"] == {"count": 2, "n": 3, "rate": pytest.approx(2 / 3)}
    assert c["valid"]["count"] == 3


def test_summarize_counts_errors_and_breaks_down_by_category():
    s = summarize(RECORDS, ks=(1, 5))
    assert s["errors"] == [{"id": "q6", "error": "GenerationError: refusal"}]
    assert s["by_category"]["factual"]["full_hit@5"] == {"count": 1, "n": 2}
    assert s["by_category"]["how-to"]["full_hit@5"] == {"count": 1, "n": 2}
    assert "unanswerable" not in s["by_category"]


def test_summarize_accepts_records_read_back_from_json():
    import json
    roundtrip = json.loads(json.dumps(RECORDS))
    assert summarize(roundtrip, ks=(1, 5)) == summarize(RECORDS, ks=(1, 5))


def test_citation_check_ignores_indexing_inside_code():
    text = "Use the first item [1].\n\n```python\nfirst = items[0]\nsecond = items[1]\n```\n\nOr `row[0]`."
    assert citation_check(text, 5) == {"cited": True, "valid": True}
    assert citation_check("```python\nx = a[0]\n```", 5) == {"cited": False, "valid": True}


def test_is_idk_accepts_curly_apostrophe_and_missing_period():
    assert is_idk(IDK.replace("'", "’"))
    assert is_idk(IDK.rstrip("."))


def test_paired_diff_ci():
    from rag.metrics import paired_diff_ci
    base = [1, 0, 1, 0, 1, 1, 0, 1, 0, 1]
    assert paired_diff_ci(base, base) == (0.0, 0.0, 0.0)
    assert paired_diff_ci([0] * 10, [1] * 10) == (1.0, 1.0, 1.0)
    d, lo, hi = paired_diff_ci(base, [1] * 10)
    assert d == pytest.approx(0.4) and 0 < lo <= d <= hi
    assert paired_diff_ci(base, [1] * 10) == (d, lo, hi)
    with pytest.raises(ValueError):
        paired_diff_ci([1, 0], [1])
