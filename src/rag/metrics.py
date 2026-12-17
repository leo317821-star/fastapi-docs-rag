"""Evaluation metrics: retrieval hits against gold sections, answer checks, and aggregation.

A retrieved chunk counts for a gold section when it overlaps the section's own
text (heading to first sub-heading) by at least MIN_SHARE of the smaller of the
two. This uses character offsets only, so it scores every chunking strategy the
same way, unlike the chunks' own anchor labels, which drop short sections.
"""

from __future__ import annotations

import re
from collections import defaultdict

import numpy as np

from rag.chunking import _own_ranges
from rag.generate import IDK

MIN_SHARE = 0.25
KS = (1, 3, 5, 10, 20)


def section_ranges(sections: list[dict]) -> dict[tuple[str, str], tuple[int, int]]:
    by_doc: dict[str, list[dict]] = defaultdict(list)
    for s in sections:
        by_doc[s["doc_id"]].append(s)
    return {(doc_id, a): (s, e) for doc_id, secs in by_doc.items() for a, s, e in _own_ranges(secs)}


def _split(ref: str) -> tuple[str, str]:
    doc_id, anchor = ref.split("#", 1)
    return doc_id, anchor


def chunk_hits_section(chunk, ref: str, ranges) -> bool:
    doc_id, anchor = _split(ref)
    start, end = ranges[(doc_id, anchor)]
    if chunk.doc_id != doc_id:
        return False
    overlap = min(chunk.char_end, end) - max(chunk.char_start, start)
    return overlap > 0 and overlap >= MIN_SHARE * min(end - start, chunk.char_end - chunk.char_start)


def requirement_evidence(item: dict, own_texts: dict[str, str]) -> list[list[str]]:
    """Group the item's evidence quotes by the requirement whose sections contain them."""
    return [[q for q in item["evidence"] if any(q in own_texts[ref] for ref in req)]
            for req in item["gold"]]


def score_retrieval(item: dict, chunks: list, ranges, evidence: list[list[str]],
                    ks=KS) -> dict:
    reqs = item["gold"]
    # for each chunk, which requirements it satisfies
    sat = [{i for i, req in enumerate(reqs) if any(chunk_hits_section(c, r, ranges) for r in req)}
           for c in chunks]
    first = next((rank for rank, s in enumerate(sat, 1) if s), None)
    at = {}
    for k in ks:
        top = sat[:k]
        covered = set().union(*top) if top else set()
        texts = [c.content for c in chunks[:k]]
        ev_ok = [any(q in t for q in quotes for t in texts) for quotes in evidence]
        at[k] = {
            "full_hit": len(covered) == len(reqs),
            "req_recall": len(covered) / len(reqs),
            "evidence_recall": sum(ev_ok) / len(evidence) if evidence else 0.0,
        }
    return {"rr": 1 / first if first else 0.0, "first_hit_rank": first, "at": at}


def _norm(text: str) -> str:
    text = text.replace("\u2019", "'").replace("\u2018", "'")
    text = text.strip().strip("\"'“”").strip().rstrip(".").strip()
    return re.sub(r"\s+", " ", text).lower()


def is_idk(text: str) -> bool:
    return _norm(text) == _norm(IDK)


_CITE = re.compile(r"\[(\d+)\]")
_CODE = re.compile(r"```.*?(?:```|$)|`[^`\n]*`", re.S)


def citation_check(text: str, n_passages: int) -> dict:
    """Citations are [n] markers in prose; indexing like items[0] inside code is not one."""
    nums = [int(n) for n in _CITE.findall(_CODE.sub(" ", text))]
    return {"cited": bool(nums), "valid": all(1 <= n <= n_passages for n in nums)}


def mean_ci(values, n_boot: int = 2000, seed: int = 0) -> tuple[float, float, float]:
    """Mean with a 95% percentile-bootstrap interval (deterministic for a given seed)."""
    a = np.asarray(values, dtype=float)
    m = float(a.mean())
    rng = np.random.default_rng(seed)
    boots = a[rng.integers(0, len(a), size=(n_boot, len(a)))].mean(axis=1)
    lo, hi = np.percentile(boots, [2.5, 97.5])
    return m, float(min(lo, m)), float(max(hi, m))


def paired_diff_ci(base, other, n_boot: int = 2000, seed: int = 0) -> tuple[float, float, float]:
    """Mean of other - base over the same items, with a 95% paired-bootstrap interval."""
    a, b = np.asarray(base, dtype=float), np.asarray(other, dtype=float)
    if a.shape != b.shape:
        raise ValueError(f"paired samples need equal lengths: {a.shape} vs {b.shape}")
    return mean_ci(b - a, n_boot=n_boot, seed=seed)


def _stat(values) -> dict:
    values = list(values)
    if not values:
        return {"mean": None, "lo": None, "hi": None, "n": 0, "count": 0}
    m, lo, hi = mean_ci(values)
    return {"mean": m, "lo": lo, "hi": hi, "n": len(values), "count": sum(1 for v in values if v == 1)}


def _rate(flags) -> dict:
    flags = list(flags)
    return {"count": sum(flags), "n": len(flags), "rate": sum(flags) / len(flags) if flags else None}


def _int_keys(record: dict) -> dict:
    """JSON turns the k keys of retrieval["at"] into strings; restore them."""
    if record.get("retrieval"):
        at = {int(k): v for k, v in record["retrieval"]["at"].items()}
        record = {**record, "retrieval": {**record["retrieval"], "at": at}}
    return record


def summarize(records: list[dict], ks=KS) -> dict:
    records = [_int_keys(r) for r in records]
    answerable = [r for r in records if r["answerable"] and r["retrieval"] is not None]
    retrieval = {
        "at": {str(k): {m: _stat(float(r["retrieval"]["at"][k][m]) for r in answerable)
                        for m in ("full_hit", "req_recall", "evidence_recall")} for k in ks},
        "mrr": _stat(r["retrieval"]["rr"] for r in answerable),
    }

    answered = [r for r in records if r["answer"] is not None]
    unans = [r for r in answered if not r["answerable"]]
    ans = [r for r in answered if r["answerable"]]
    non_idk = [r for r in answered if not r["answer"]["idk"]]

    correctness = [r["judge"]["correctness"] for r in ans
                   if r["judge"] is not None and r["judge"]["correctness"] is not None]
    faithful = [1.0 if r["judge"]["faithful"] else 0.0 for r in non_idk
                if r["judge"] is not None and r["judge"]["faithful"] is not None]

    k5 = 5 if 5 in ks else max(ks)
    by_cat: dict[str, dict] = {}
    for cat in sorted({r["category"] for r in answerable}):
        rs = [r for r in answerable if r["category"] == cat]
        by_cat[cat] = {f"full_hit@{k5}": {"count": sum(r["retrieval"]["at"][k5]["full_hit"] for r in rs),
                                          "n": len(rs)}}

    return {
        "retrieval": retrieval,
        "abstention": {
            "unanswerable_idk": _rate(r["answer"]["idk"] for r in unans),
            "answerable_false_idk": _rate(r["answer"]["idk"] for r in ans),
        },
        "judge": {"correctness": _stat(correctness), "faithful": _stat(faithful)},
        "citations": {"cited": _rate(r["answer"]["cited"] for r in non_idk),
                      "valid": _rate(r["answer"]["citations_valid"] for r in non_idk)},
        "by_category": by_cat,
        "errors": [{"id": r["id"], "error": r["error"]} for r in records if r["error"]],
    }
