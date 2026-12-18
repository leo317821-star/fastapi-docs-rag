"""Failure analysis over evaluation records (the per-item output of rag.evaluate).

stage() names the first point where a question that was not answered perfectly
broke down, in pipeline order:

  retrieval    some gold requirement has no matching chunk in the top 5
  passage      the gold sections were retrieved, but not every answer quote is in the context
  false_idk    the context had the evidence, yet the model said "I don't know"
  incomplete   the answer misses key facts (judge)
  unsupported  the answer makes claims the passages don't support (judge)

An answer with every key fact and no unsupported claim is "ok", whatever retrieval
scored. Unanswerable questions are "ok" when refused and "hallucinated" otherwise.
"""

from __future__ import annotations

from rag.metrics import paired_diff_ci

K = 5
CAUSES = {
    "similar-page-outranks": "another page on a similar topic takes the top slots",
    "answer-split-across-chunks": "the answer spans a chunk boundary, so no chunk holds it all",
    "vocabulary-gap": "the question's words differ from the docs' words",
    "multi-part-question": "one part of a multi-part question is not retrieved or not answered",
    "over-cautious-generator": "the evidence is in the context but the model refuses or hedges",
    "generator-adds-knowledge": "the model adds facts that are not in the passages",
    "judge-error": "the judge's verdict is wrong on reading",
    "gold-too-narrow": "a correct answer uses material the gold or key facts did not anticipate",
    "omits-key-fact": "the evidence is in the context but the answer leaves a key fact out",
}


def _at(record: dict, k: int = K) -> dict:
    at = record["retrieval"]["at"]
    return at[k] if k in at else at[str(k)]


def _correctness(record: dict) -> float | None:
    j = record.get("judge")
    return None if not j else j.get("correctness")


def stage(record: dict) -> str:
    if record.get("error"):
        return "error"
    answer, judge = record["answer"], record.get("judge")
    if not record["answerable"]:
        return "ok" if answer["idk"] else "hallucinated"
    perfect = (not answer["idk"] and judge is not None
               and judge.get("correctness") == 1.0 and judge.get("faithful") is True)
    if perfect:
        return "ok"
    at = _at(record)
    if not at["full_hit"]:
        return "retrieval"
    if at["evidence_recall"] < 1.0:
        return "passage"
    if answer["idk"]:
        return "false_idk"
    if judge.get("correctness") is not None and judge["correctness"] < 1.0:
        return "incomplete"
    return "unsupported"


def gold_rank(record: dict) -> int | None:
    """Rank (1-based, within the retrieved top 20) of the first chunk matching any gold section."""
    if not record["answerable"] or record.get("retrieval") is None:
        return None
    return record["retrieval"]["first_hit_rank"]


def run_agreement(a: dict[str, dict], b: dict[str, dict]) -> dict:
    """How two runs of the same configuration agree, item by item."""
    if set(a) != set(b):
        raise ValueError("runs must cover the same items")
    ids = sorted(a)
    stages = {i: (stage(a[i]), stage(b[i])) for i in ids}
    corr = [(i, _correctness(a[i]), _correctness(b[i])) for i in ids if a[i]["answerable"]]
    corr = [(i, x, y) for i, x, y in corr if x is not None and y is not None]

    def faithful(r):
        j = r.get("judge")
        return None if not j or r["answer"] is None or r["answer"]["idk"] else j.get("faithful")

    faith = [(faithful(a[i]), faithful(b[i])) for i in ids]
    faith = [(x, y) for x, y in faith if x is not None and y is not None]
    return {
        "n": len(ids),
        "same_stage": sum(x == y for x, y in stages.values()),
        "stage_changes": {i: s for i, s in stages.items() if s[0] != s[1]},
        "correctness_n": len(corr),
        "same_correctness": sum(x == y for _, x, y in corr),
        "correctness_diff": paired_diff_ci([x for _, x, _ in corr], [y for _, _, y in corr]),
        "faithful_n": len(faith),
        "same_faithful": sum(x == y for x, y in faith),
        "faithful_diff": paired_diff_ci([float(x) for x, _ in faith], [float(y) for _, y in faith]),
    }


def stable_failures(runs: list[dict[str, dict]]) -> dict[str, list[str]]:
    """Items that fail in every run (stable) and in some but not all (flaky)."""
    ids = sorted(set.intersection(*(set(r) for r in runs)))
    fails = {i: [stage(r[i]) != "ok" for r in runs] for i in ids}
    return {"stable": [i for i, f in fails.items() if all(f)],
            "flaky": [i for i, f in fails.items() if any(f) and not all(f)]}
