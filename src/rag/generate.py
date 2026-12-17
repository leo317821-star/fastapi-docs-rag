"""Answer generation with Claude, grounded only in the retrieved context."""

from __future__ import annotations

from dataclasses import dataclass

from rag.pricing import Usage
from rag.store import Hit

IDK = "I don't know based on the FastAPI docs."
MAX_TOKENS = 8000  # adaptive thinking counts against this; truncation is an error, not an answer

SYSTEM_PROMPT = f"""You answer questions about the FastAPI web framework using only the numbered context passages from its official documentation that the user provides.

- Use only facts stated in the context. Do not rely on prior knowledge, even if you are confident.
- Cite every claim with the number of the passage that supports it, in square brackets like [n]; use several when needed, e.g. [1][3].
- If the context does not contain the answer, reply exactly: "{IDK}" and nothing else.
- Be concise. Include a short code example when the context has one that answers the question."""


class GenerationError(RuntimeError):
    pass


class MissingCredentialsError(GenerationError):
    pass


CREDENTIALS_HINT = ("No Claude credentials found: run `ant auth login` (Claude Console sign-in) "
                    "or set ANTHROPIC_API_KEY in .env")


@dataclass(frozen=True)
class Generation:
    text: str
    usage: Usage
    model: str
    stop_reason: str


def build_user_prompt(question: str, hits: list[Hit]) -> str:
    blocks = [f"[{i}] {h.chunk.title} ({h.chunk.url})\n{h.chunk.content.strip()}"
              for i, h in enumerate(hits, 1)]
    return "Context:\n\n" + "\n\n---\n\n".join(blocks) + f"\n\nQuestion: {question}"


class Generator:
    def __init__(self, client, model: str, effort: str):
        self.client = client
        self.model = model
        self.effort = effort

    def generate(self, question: str, hits: list[Hit]) -> Generation:
        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=MAX_TOKENS,
                system=SYSTEM_PROMPT,
                output_config={"effort": self.effort},
                messages=[{"role": "user", "content": build_user_prompt(question, hits)}],
            )
        except TypeError as e:  # the SDK raises TypeError when it finds no credentials
            if "authentication" in str(e).lower():
                raise MissingCredentialsError(CREDENTIALS_HINT) from e
            raise
        if response.stop_reason in ("max_tokens", "refusal"):
            detail = getattr(response, "stop_details", None)
            raise GenerationError(f"generation stopped with {response.stop_reason}"
                                  + (f": {detail}" if detail else ""))
        text = "\n\n".join(b.text.strip() for b in response.content if b.type == "text").strip()
        if not text:
            raise GenerationError(f"no text in response (stop_reason={response.stop_reason})")
        return Generation(text=text, usage=Usage.from_sdk(response.usage),
                          model=response.model, stop_reason=response.stop_reason)
