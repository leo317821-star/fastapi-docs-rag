"""Failure analysis: pipeline stage of each failure, run-to-run agreement, stable failures."""

import json

import pytest

from rag.failures import CAUSES, gold_rank, run_agreement, stable_failures, stage


def rec(id_="q1", category="factual", *, full5=True, ev5=1.0, first=1, idk=False,
        correctness=1.0, faithful=True, error=None, ks_as_str=False):
    answerable = category != "unanswerable"
    retrieval = None
    if answerable:
        at = {5: {"full_hit": full5, "req_recall": 1.0 if full5 else 0.0, "evidence_recall": ev5}}
        if ks_as_str:
            at = {str(k): v for k, v in at.items()}
        retrieval = {"rr": 1 / first if first else 0.0, "first_hit_rank": first, "at": at}
    answer = None if error else {"text": "x", "idk": idk, "cited": True, "citations_valid": True}
    if error or (idk and not answerable):
        judge = None
    elif idk:
        judge = {"correctness": 0.0, "faithful": None}
    else:
        judge = {"correctness": correctness if answerable else None, "faithful": faithful,
                 "facts_present": [], "reasons": [], "unsupported_claims": []}
    return {"id": id_, "category": category, "answerable": answerable, "retrieval": retrieval,
            "answer": answer, "judge": judge, "error": error}


# --- stage ---

def test_perfect_answer_is_ok_even_if_retrieval_missed():
    assert stage(rec(full5=False, ev5=0.0)) == "ok"


@pytest.mark.parametrize("kw,expected", [
    (dict(full5=False, ev5=0.0, correctness=0.5), "retrieval"),
    (dict(ev5=0.0, correctness=0.5), "passage"),
    (dict(ev5=0.5, correctness=0.5), "passage"),
    (dict(idk=True), "false_idk"),
    (dict(correctness=0.5), "incomplete"),
    (dict(faithful=False), "unsupported"),
    (dict(correctness=0.5, faithful=False), "incomplete"),
])
def test_first_failing_stage(kw, expected):
    assert stage(rec(**kw)) == expected


def test_false_idk_with_retrieval_miss_is_a_retrieval_failure():
    assert stage(rec(full5=False, ev5=0.0, idk=True)) == "retrieval"


def test_unanswerable_stages():
    assert stage(rec(category="unanswerable", idk=True)) == "ok"
    assert stage(rec(category="unanswerable", idk=False, faithful=False)) == "hallucinated"


def test_error_stage_and_string_k_keys():
    assert stage(rec(error="APIError: boom")) == "error"
    assert stage(rec(ev5=0.0, correctness=0.5, ks_as_str=True)) == "passage"


def test_gold_rank():
    assert gold_rank(rec(first=7)) == 7
    assert gold_rank(rec(first=None, full5=False)) is None
    assert gold_rank(rec(category="unanswerable", idk=True)) is None


# --- run agreement ---

def test_run_agreement_identical_runs():
    run = {r["id"]: r for r in [rec("q1"), rec("q2", correctness=0.5), rec("q3", idk=True)]}
    a = run_agreement(run, run)
    assert a["n"] == 3 and a["same_stage"] == 3 and a["same_correctness"] == 3
    assert a["correctness_diff"] == (0.0, 0.0, 0.0)


def test_run_agreement_counts_changes_and_diffs():
    a_run = {r["id"]: r for r in [rec("q1"), rec("q2"), rec("q3", category="unanswerable", idk=True)]}
    b_run = {r["id"]: r for r in [rec("q1", correctness=0.5), rec("q2", faithful=False),
                                  rec("q3", category="unanswerable", idk=True)]}
    a = run_agreement(a_run, b_run)
    assert a["n"] == 3 and a["same_stage"] == 1
    assert a["same_correctness"] == 1  # over the 2 answerable items
    assert a["correctness_diff"][0] == pytest.approx(-0.25)
    assert a["same_faithful"] == 1 and a["faithful_n"] == 2
    assert a["stage_changes"] == {"q1": ("ok", "incomplete"), "q2": ("ok", "unsupported")}


def test_run_agreement_requires_same_items():
    with pytest.raises(ValueError):
        run_agreement({"q1": rec("q1")}, {"q2": rec("q2")})


# --- stable failures ---

def test_stable_and_flaky_failures():
    r1 = {r["id"]: r for r in [rec("q1"), rec("q2", correctness=0.5), rec("q3", idk=True)]}
    r2 = {r["id"]: r for r in [rec("q1"), rec("q2", correctness=0.5), rec("q3")]}
    s = stable_failures([r1, r2])
    assert s["stable"] == ["q2"] and s["flaky"] == ["q3"]


def test_cause_vocabulary():
    assert {"similar-page-outranks", "answer-split-across-chunks", "vocabulary-gap",
            "multi-part-question", "over-cautious-generator", "generator-adds-knowledge",
            "judge-error", "gold-too-narrow", "omits-key-fact"} == set(CAUSES)


def test_records_survive_json_round_trip():
    r = json.loads(json.dumps(rec(ev5=0.0, correctness=0.5)))
    assert stage(r) == "passage"


def test_failure_notes_are_valid_and_cover_stable_failures():
    from pathlib import Path

    from rag.evaluate import load_records

    root = Path(__file__).resolve().parents[1] / "data" / "eval"
    notes = [json.loads(l) for l in (root / "failure-notes.jsonl").read_text(encoding="utf-8").splitlines() if l]
    ids = {json.loads(l)["id"] for l in (root / "questions.jsonl").read_text(encoding="utf-8").splitlines() if l}
    assert len({n["id"] for n in notes}) == len(notes)
    for n in notes:
        assert n["id"] in ids and n["cause"] in CAUSES and n["note"].strip()
    runs = [load_records(root / "runs" / f"fixed-384-k5-claude-haiku-5-5{s}.jsonl") for s in ("", "-rep2")]
    assert set(stable_failures(runs)["stable"]) <= {n["id"] for n in notes}
