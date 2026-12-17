"""Cost of a Claude call from its usage. Prices in USD per million tokens."""

from __future__ import annotations

from dataclasses import dataclass

CACHE_WRITE_MULT = 1.25  # 5-minute cache write
CACHE_READ_MULT = 0.10

# model -> list of (max_prompt_tokens or None, input $/MTok, output $/MTok), first match wins
PRICES: dict[str, list[tuple[int | None, float, float]]] = {
    "claude-haiku-5-5": [(100_000, 0.10, 0.50), (None, 0.50, 2.50)],
    "claude-sonnet-5-5": [(None, 2.00, 10.00)],
    "claude-opus-5-5": [(None, 4.00, 20.00)],
}


@dataclass(frozen=True)
class Usage:
    input_tokens: int
    output_tokens: int
    cache_creation_input_tokens: int = 0
    cache_read_input_tokens: int = 0

    @classmethod
    def from_sdk(cls, u) -> "Usage":
        return cls(
            input_tokens=u.input_tokens or 0,
            output_tokens=u.output_tokens or 0,
            cache_creation_input_tokens=getattr(u, "cache_creation_input_tokens", 0) or 0,
            cache_read_input_tokens=getattr(u, "cache_read_input_tokens", 0) or 0,
        )

    @property
    def prompt_tokens(self) -> int:
        return self.input_tokens + self.cache_creation_input_tokens + self.cache_read_input_tokens


def cost_usd(model: str, usage: Usage) -> float:
    if model not in PRICES:
        raise KeyError(f"no price for model {model!r}; add it to rag.pricing.PRICES")
    for max_prompt, inp, out in PRICES[model]:
        if max_prompt is None or usage.prompt_tokens <= max_prompt:
            break
    per = 1e-6
    return (usage.input_tokens * inp * per
            + usage.cache_creation_input_tokens * inp * CACHE_WRITE_MULT * per
            + usage.cache_read_input_tokens * inp * CACHE_READ_MULT * per
            + usage.output_tokens * out * per)
