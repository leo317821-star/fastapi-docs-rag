"""Invariants of the frozen corpus in data/processed (the eval set depends on them)."""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

import pytest

PROCESSED = Path(__file__).resolve().parent.parent / "data" / "processed"


@pytest.fixture(scope="module")
def docs():
    return [json.loads(l) for l in open(PROCESSED / "docs.jsonl", encoding="utf-8")]


@pytest.fixture(scope="module")
def sections():
    return [json.loads(l) for l in open(PROCESSED / "sections.jsonl", encoding="utf-8")]


def test_doc_count_and_unique_ids(docs):
    assert len(docs) == 121
    assert len({d["doc_id"] for d in docs}) == len(docs)


def test_docs_have_all_fields_and_text(docs):
    for d in docs:
        assert set(d) == {"doc_id", "title", "path", "url", "text"}
        assert len(d["text"].strip()) > 50, d["doc_id"]
        assert d["text"].startswith("# "), d["doc_id"]


def test_urls_point_to_official_site(docs):
    assert all(d["url"].startswith("https://fastapi.tiangolo.com/") for d in docs)


@pytest.mark.parametrize("pattern", [r"\{\*\s*\S*docs_src", r"\{!", r"^\s*///", r"<div", r"\{ ?#[\w-]+ ?\}"])
def test_no_unprocessed_syntax(docs, pattern):
    offenders = [d["doc_id"] for d in docs if re.search(pattern, d["text"], re.M)]
    assert offenders == []


def test_excluded_pages_are_absent(docs):
    ids = {d["doc_id"] for d in docs}
    assert "release-notes" not in ids
    assert not any(i.startswith("reference/") for i in ids)


def test_section_offsets_point_at_their_heading(docs, sections):
    texts = {d["doc_id"]: d["text"] for d in docs}
    for s in sections:
        text = texts[s["doc_id"]]
        assert 0 <= s["char_start"] < s["char_end"] <= len(text)
        assert text[s["char_start"]:].startswith("#" * s["level"] + " " + s["heading"])


def test_anchors_unique_per_doc(sections):
    counts = Counter((s["doc_id"], s["anchor"]) for s in sections)
    assert [k for k, n in counts.items() if n > 1] == []


def test_every_doc_has_exactly_one_h1_covering_it(docs, sections):
    h1 = Counter(s["doc_id"] for s in sections if s["level"] == 1)
    assert all(h1[d["doc_id"]] == 1 for d in docs)
    lengths = {d["doc_id"]: len(d["text"]) for d in docs}
    for s in sections:
        if s["level"] == 1:
            assert (s["char_start"], s["char_end"]) == (0, lengths[s["doc_id"]])
