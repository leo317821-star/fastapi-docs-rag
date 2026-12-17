"""Test doubles for the two external boundaries: the Claude API and the embedding model."""

from __future__ import annotations

import hashlib
from types import SimpleNamespace

import numpy as np
import pytest


class FakeMessages:
    def __init__(self, response):
        self.response = response
        self.calls: list[dict] = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return self.response


class FakeClaude:
    """Mimics anthropic.Anthropic(): .messages.create(**kwargs) -> Message-like object."""

    def __init__(self, text="FastAPI uses type hints [1].", stop_reason="end_turn",
                 input_tokens=1200, output_tokens=80, thinking=True):
        content = []
        if thinking:
            content.append(SimpleNamespace(type="thinking", thinking=""))
        if text is not None:
            content.append(SimpleNamespace(type="text", text=text))
        self.messages = FakeMessages(SimpleNamespace(
            content=content, stop_reason=stop_reason, stop_details=None,
            model="claude-haiku-5-5",
            usage=SimpleNamespace(input_tokens=input_tokens, output_tokens=output_tokens,
                                  cache_creation_input_tokens=0, cache_read_input_tokens=0),
        ))


class FakeEmbedder:
    """Deterministic unit vectors from a hash of the text (no model download)."""

    dim = 384

    def _vec(self, text: str) -> np.ndarray:
        seed = int.from_bytes(hashlib.sha256(text.encode()).digest()[:8], "little")
        v = np.random.default_rng(seed).normal(size=self.dim).astype(np.float32)
        return v / np.linalg.norm(v)

    def embed_passages(self, texts):
        return np.stack([self._vec(t) for t in texts])

    def embed_query(self, query):
        return self._vec(query)


@pytest.fixture
def fake_claude():
    return FakeClaude()


@pytest.fixture
def fake_embedder():
    return FakeEmbedder()
