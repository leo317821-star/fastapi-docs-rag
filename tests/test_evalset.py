"""Validation rules for the evaluation set, on small synthetic corpora and items."""

from __future__ import annotations

import json

import pytest

from rag.evalset import load_evalset, stats, validate
from rag.generate import IDK

TEXT = ("# Query Parameters\n\nIntro.\n\n## Optional parameters\n\n"
        "You can declare optional query parameters by setting their default to None.\n\n"
        "## Required parameters\n\nWhen you declare a parameter without a default, it is required.\n")
S1 = TEXT.index("## Optional")
S2 = TEXT.index("## Required")
DOCS = [{"doc_id": "tutorial/query-params", "title": "Query Parameters", "url": "https://x/", "text": TEXT}]
SECTIONS = [
    {"doc_id": "tutorial/query-params", "anchor": "query-parameters", "heading": "Query Parameters",
     "level": 1, "char_start": 0, "char_end": len(TEXT)},
    {"doc_id": "tutorial/query-params", "anchor": "optional-parameters", "heading": "Optional parameters",
     "level": 2, "char_start": S1, "char_end": S2},
    {"doc_id": "tutorial/query-params", "anchor": "required-parameters", "heading": "Required parameters",
     "level": 2, "char_start": S2, "char_end": len(TEXT)},
]


OPT = "tutorial/query-params#optional-parameters"
REQ = "tutorial/query-params#required-parameters"
PAGE = "tutorial/query-params#query-parameters"


def item(**over) -> dict:
    base = {
        "id": "q001", "question": "How can a URL argument be left out by the client?",
        "expected_answer": "Give it a default of None.",
        "key_facts": ["default value None makes it optional"],
        # a list of requirements; each requirement lists alternative sections, any one satisfies it
        "gold": [[OPT]],
        "evidence": ["setting their default to None"],
        "category": "factual", "difficulty": "easy", "status": "draft", "notes": "",
    }
    base.update(over)
    return base


def unanswerable(**over) -> dict:
    return item(**{"category": "unanswerable", "gold": [], "evidence": [], "key_facts": [],
                   "expected_answer": IDK, **over})


def errors(*items):
    return validate(list(items), DOCS, SECTIONS)


def test_valid_item_has_no_errors():
    assert errors(item()) == []


def test_duplicate_ids_rejected():
    assert any("duplicate id" in e for e in errors(item(), item()))


@pytest.mark.parametrize("bad", ["1", "q1", "q0001", "Q001", "q00a"])
def test_id_format(bad):
    assert any("id" in e for e in errors(item(id=bad)))


def test_unknown_gold_anchor_rejected():
    assert any("unknown gold" in x for x in errors(item(gold=[["tutorial/query-params#nope"]])))


@pytest.mark.parametrize("bad", [[OPT], [[]], [["no-anchor"]], "x"])
def test_malformed_gold_rejected(bad):
    assert any("gold" in x for x in errors(item(gold=bad)))


def test_evidence_must_be_in_a_gold_section_not_just_the_doc():
    # this sentence exists in the doc, but in "required-parameters", not in the gold section
    e = errors(item(evidence=["without a default, it is required"]))
    assert any("evidence not found" in x for x in e)


def test_evidence_in_a_child_section_does_not_count_for_the_parent():
    # a page-level section's own text is only its intro, the same way chunks are labelled
    assert any("evidence not found" in x for x in errors(item(gold=[[PAGE]])))


def test_alternative_sections_satisfy_a_requirement():
    assert errors(item(gold=[[REQ, OPT]])) == []


def test_every_requirement_needs_its_own_evidence():
    two = item(gold=[[OPT], [REQ]])
    assert any("requirement 2" in x for x in errors(two))
    assert errors({**two, "evidence": ["setting their default to None", "it is required"]}) == []


def test_multi_section_needs_two_requirements():
    assert any("multi-section" in x for x in errors(item(category="multi-section", gold=[[OPT, REQ]])))
    ok = item(category="multi-section", gold=[[OPT], [REQ]],
              evidence=["setting their default to None", "it is required"])
    assert errors(ok) == []


def test_answerable_needs_gold_key_facts_and_evidence():
    for field in ("gold", "key_facts", "evidence"):
        assert any(field in x for x in errors(item(**{field: []}))), field


def test_unanswerable_must_have_no_gold_and_idk_answer():
    assert errors(unanswerable()) == []
    assert any("unanswerable" in x for x in errors(unanswerable(expected_answer="Maybe.")))
    assert any("unanswerable" in x for x in errors({**unanswerable(), "gold": [[OPT]]}))


@pytest.mark.parametrize("field,value", [("category", "trivia"), ("difficulty", "extreme"), ("status", "done")])
def test_enumerations(field, value):
    assert any(field in x for x in errors(item(**{field: value})))


def test_missing_or_empty_question_rejected():
    assert any("question" in x for x in errors(item(question="  ")))


def test_question_copying_8_words_from_gold_section_rejected():
    copied = item(question="Can you declare optional query parameters by setting their default to None?")
    assert any("copies" in x for x in errors(copied))


def test_load_evalset_reads_jsonl(tmp_path):
    p = tmp_path / "q.jsonl"
    p.write_text("\n".join(json.dumps(item(id=f"q00{i}")) for i in range(1, 4)) + "\n", encoding="utf-8")
    assert [x["id"] for x in load_evalset(p)] == ["q001", "q002", "q003"]


def test_stats_counts_and_heading_overlap():
    items = [item(), item(id="q002", category="how-to", difficulty="hard"), unanswerable(id="q003")]
    s = stats(items, SECTIONS)
    assert s["total"] == 3
    assert s["by_category"] == {"factual": 1, "how-to": 1, "unanswerable": 1}
    assert s["by_difficulty"] == {"easy": 2, "hard": 1}
    assert s["by_area"] == {"tutorial": 2}
    assert s["by_status"] == {"draft": 3}
    # "How can a URL argument be left out by the client?" shares no content word with "Optional parameters"
    assert s["mean_heading_overlap"] == 0.0


def test_render_review_links_gold_sections_and_shows_evidence():
    from rag.evalset import render_review

    two = item(id="q003", category="multi-section", gold=[[OPT, REQ], [REQ]],
               evidence=["setting their default to None", "it is required"])
    md = render_review([item(), unanswerable(id="q002", notes="off-topic: test"), two], DOCS)
    assert "### q001" in md and "### q002" in md
    assert md.index("### q001") < md.index("### q002") < md.index("### q003")
    assert "How can a URL argument be left out by the client?" in md
    assert "https://x/#optional-parameters" in md
    assert "> setting their default to None" in md
    assert "off-topic: test" in md
    assert "1. [tutorial/query-params#optional-parameters](https://x/#optional-parameters) or [" in md
