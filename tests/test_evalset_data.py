"""The real evaluation set (data/eval/questions.jsonl) against the frozen corpus."""

from __future__ import annotations

import json
from collections import Counter

import pytest

from rag.config import settings
from rag.evalset import load_evalset, validate

ROOT = settings.processed_dir.parent.parent
PATH = ROOT / "data" / "eval" / "questions.jsonl"
TARGET = {"factual": 38, "how-to": 25, "multi-section": 15, "vague": 10, "unanswerable": 12}


@pytest.fixture(scope="module")
def corpus():
    p = settings.processed_dir
    docs = [json.loads(l) for l in open(p / "docs.jsonl", encoding="utf-8")]
    sections = [json.loads(l) for l in open(p / "sections.jsonl", encoding="utf-8")]
    return docs, sections


@pytest.fixture(scope="module")
def items():
    return load_evalset(PATH)


def test_evalset_is_valid(items, corpus):
    assert validate(items, *corpus) == []


def test_evalset_has_100_questions(items):
    assert len(items) == 100


def test_composition_matches_plan(items):
    counts = Counter(it["category"] for it in items)
    for cat, n in TARGET.items():
        assert abs(counts[cat] - n) <= 2, (cat, counts[cat], n)


def test_unanswerable_split_off_topic_and_plausible(items):
    kinds = Counter(it["notes"].split(":")[0] for it in items if it["category"] == "unanswerable")
    assert kinds["off-topic"] >= 5 and kinds["plausible"] >= 5, kinds


def test_all_questions_approved(items):
    pending = [it["id"] for it in items if it["status"] != "approved"]
    if pending:
        pytest.skip(f"{len(pending)} questions still awaiting human review")
