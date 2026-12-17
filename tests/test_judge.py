"""LLM judge: request shape, parsing and failure handling, with a fake Claude client."""

import json

import pytest

from conftest import FakeClaude
from rag.judge import Judge, JudgeError

FACTS = ["limit keeps its default 10", "skip is 20"]
PASSAGES = ["Query params with defaults ...", "skip and limit ..."]


def verdict(facts=((0, True), (1, False)), unsupported=()):
    return json.dumps({
        "facts": [{"index": i, "reason": "r", "present": p} for i, p in facts],
        "unsupported_claims": list(unsupported),
    })


def run(client, facts=FACTS, answer="limit is 10 [1]."):
    return Judge(client, model="claude-haiku-5-5", effort="medium").judge(
        question="What is limit?", key_facts=facts, answer=answer, passages=PASSAGES)


def test_judge_returns_fact_flags_and_scores():
    v = run(FakeClaude(text=verdict(unsupported=["skip is 30"])))
    assert v.facts_present == [True, False]
    assert v.correctness == 0.5
    assert v.unsupported_claims == ["skip is 30"]
    assert v.faithful is False
    assert v.usage.output_tokens == 80


def test_judge_faithful_when_no_unsupported_claims():
    assert run(FakeClaude(text=verdict())).faithful is True


def test_judge_request_uses_json_schema_and_contains_inputs():
    client = FakeClaude(text=verdict())
    run(client)
    call = client.messages.calls[0]
    assert call["model"] == "claude-haiku-5-5"
    assert call["output_config"]["effort"] == "medium"
    assert call["output_config"]["format"]["type"] == "json_schema"
    assert "tool_choice" not in call
    prompt = call["messages"][0]["content"]
    for needle in ["What is limit?", "F0. limit keeps its default 10", "F1. skip is 20",
                   "limit is 10 [1].", "[1] Query params with defaults", "[2] skip and limit"]:
        assert needle in prompt


def test_judge_with_no_key_facts_only_checks_faithfulness():
    v = run(FakeClaude(text=verdict(facts=())), facts=[])
    assert v.facts_present == [] and v.correctness is None and v.faithful is True


def test_judge_rejects_missing_or_duplicate_fact_indices():
    with pytest.raises(JudgeError, match="fact indices"):
        run(FakeClaude(text=verdict(facts=((0, True),))))
    with pytest.raises(JudgeError, match="fact indices"):
        run(FakeClaude(text=verdict(facts=((0, True), (0, False)))))


def test_judge_rejects_invalid_json():
    with pytest.raises(JudgeError, match="JSON"):
        run(FakeClaude(text="not json"))


@pytest.mark.parametrize("reason", ["refusal", "max_tokens"])
def test_judge_raises_on_bad_stop_reason(reason):
    with pytest.raises(JudgeError, match=reason):
        run(FakeClaude(text=verdict(), stop_reason=reason))


def test_judge_wraps_unexpected_json_shape():
    bad = json.dumps({"facts": [{"index": 0}, {"index": 1}], "unsupported_claims": []})
    with pytest.raises(JudgeError, match="shape"):
        run(FakeClaude(text=bad))
