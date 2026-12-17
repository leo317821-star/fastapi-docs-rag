"""LLM judge: which key facts an answer states, and which of its claims the passages don't support."""

from __future__ import annotations

import json
from dataclasses import dataclass

from rag.pricing import Usage

MAX_TOKENS = 8000

SYSTEM_PROMPT = """You grade answers written by a documentation assistant for the FastAPI web framework. Be strict and literal; do not use outside knowledge to fill gaps.

You get a question, a numbered list of key facts a correct answer must state, the answer to grade, and the numbered passages the assistant was given.

1. For each key fact, decide whether the answer states it. Paraphrases and equivalent code count. A fact that is missing, only hinted at, or contradicted is not present. Give a one-sentence reason before the verdict.
2. List every factual claim in the answer that the passages do not support: something no passage says, or that contradicts them. A claim is supported when some passage states it, in the same or other words, or when it follows directly from a passage; check all passages before listing a claim. Ignore citation markers like [1], remarks about the passages themselves (such as what they do or don't show), greetings and generic phrasing. Code counts as a claim when it shows an API, parameter or behavior. Return an empty list when everything is supported."""

SCHEMA = {
    "type": "object",
    "properties": {
        "facts": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "index": {"type": "integer"},
                    "reason": {"type": "string"},
                    "present": {"type": "boolean"},
                },
                "required": ["index", "reason", "present"],
                "additionalProperties": False,
            },
        },
        "unsupported_claims": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["facts", "unsupported_claims"],
    "additionalProperties": False,
}


class JudgeError(RuntimeError):
    pass


@dataclass(frozen=True)
class Verdict:
    facts_present: list[bool]
    reasons: list[str]
    unsupported_claims: list[str]
    usage: Usage
    model: str

    @property
    def correctness(self) -> float | None:
        if not self.facts_present:
            return None
        return sum(self.facts_present) / len(self.facts_present)

    @property
    def faithful(self) -> bool:
        return not self.unsupported_claims


def build_prompt(question: str, key_facts: list[str], answer: str, passages: list[str]) -> str:
    facts = "\n".join(f"F{i}. {f}" for i, f in enumerate(key_facts)) or "(none: only check the claims)"
    ctx = "\n\n---\n\n".join(f"[{i}] {p.strip()}" for i, p in enumerate(passages, 1))
    return (f"Question:\n{question}\n\nKey facts (use the number after F as the index):\n{facts}\n\n"
            f"Answer to grade:\n<answer>\n{answer}\n</answer>\n\nPassages given to the assistant:\n\n{ctx}")


class Judge:
    def __init__(self, client, model: str, effort: str = "medium"):
        self.client = client
        self.model = model
        self.effort = effort

    def judge(self, question: str, key_facts: list[str], answer: str, passages: list[str]) -> Verdict:
        response = self.client.messages.create(
            model=self.model,
            max_tokens=MAX_TOKENS,
            system=SYSTEM_PROMPT,
            output_config={"effort": self.effort, "format": {"type": "json_schema", "schema": SCHEMA}},
            messages=[{"role": "user", "content": build_prompt(question, key_facts, answer, passages)}],
        )
        if response.stop_reason in ("max_tokens", "refusal"):
            raise JudgeError(f"judge stopped with {response.stop_reason}")
        text = "".join(b.text for b in response.content if b.type == "text")
        try:
            data = json.loads(text)
        except json.JSONDecodeError as e:
            raise JudgeError(f"judge returned invalid JSON: {text[:200]!r}") from e
        try:
            facts = sorted(data["facts"], key=lambda f: f["index"])
            indices = [f["index"] for f in facts]
            present = [bool(f["present"]) for f in facts]
            reasons = [f["reason"] for f in facts]
            unsupported = list(data["unsupported_claims"])
        except (KeyError, TypeError) as e:
            raise JudgeError(f"judge JSON has an unexpected shape: {text[:200]!r}") from e
        if indices != list(range(len(key_facts))):
            raise JudgeError(f"judge fact indices {indices} do not match {len(key_facts)} key facts")
        return Verdict(facts_present=present, reasons=reasons, unsupported_claims=unsupported,
                       usage=Usage.from_sdk(response.usage), model=response.model)
