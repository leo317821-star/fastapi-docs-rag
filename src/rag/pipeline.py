"""The RAG pipeline: embed the question, retrieve, generate, and measure cost and latency."""

from __future__ import annotations

import json
import time
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

from rag.generate import IDK, Generator
from rag.pricing import PRICES, Usage, cost_usd
from rag.retrieval import DenseRetriever
from rag.store import Hit


class RetrievalError(RuntimeError):
    """Nothing to retrieve: the strategy is not indexed."""


def _ms(seconds: float) -> float:
    return round(seconds * 1000, 1)


class RAG:
    def __init__(self, embedder, store, generator: Generator, strategy: str, k: int = 5,
                 log_path: Path | None = None, retriever=None):
        if generator.model not in PRICES:  # fail before any paid call, not after it
            raise ValueError(f"no price for model {generator.model!r}; add it to rag.pricing.PRICES")
        self.embedder = embedder
        self.store = store
        self.generator = generator
        self.strategy = strategy
        self.k = k
        self.log_path = log_path
        self.retriever = retriever or DenseRetriever(embedder, store, strategy)

    def retrieve(self, question: str, k: int | None = None) -> list[Hit]:
        return self.retriever.retrieve(question, k or self.k)

    def answer(self, question: str, k: int | None = None) -> dict:
        if not question or not question.strip():
            raise ValueError("question must not be empty")
        k = k or self.k
        t0 = time.perf_counter()
        hits = self.retriever.retrieve(question, k)
        t2 = time.perf_counter()
        if not hits and not self.store.count(self.strategy):
            raise RetrievalError(f"strategy {self.strategy!r} is not indexed: "
                                 f"run python scripts/index.py --strategy {self.strategy}")
        if hits:
            gen = self.generator.generate(question, hits)
            text, usage, cost = gen.text, gen.usage, cost_usd(self.generator.model, gen.usage)
        else:  # indexed, but nothing matched (e.g. BM25 and no query term in the corpus): don't pay
            text, usage, cost = IDK, Usage(0, 0), 0.0
        t3 = time.perf_counter()

        result = {
            "answer": text,
            "sources": [{"n": i, "doc_id": h.chunk.doc_id, "title": h.chunk.title, "url": h.chunk.url,
                         "anchors": list(h.chunk.anchors), "score": round(h.score, 4),
                         "char_start": h.chunk.char_start, "char_end": h.chunk.char_end}
                        for i, h in enumerate(hits, 1)],
            "usage": asdict(usage),
            "cost_usd": cost,
            "timings_ms": {"retrieve": _ms(t2 - t0), "generate": _ms(t3 - t2), "total": _ms(t3 - t0)},
            "model": self.generator.model,
            "effort": self.generator.effort,
            "strategy": self.strategy,
            "retriever": getattr(self.retriever, "name", type(self.retriever).__name__),
            "k": k,
        }
        self._log(question, result)
        return result

    def _log(self, question: str, result: dict) -> None:
        if self.log_path is None:
            return
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        record = {"ts": datetime.now(timezone.utc).isoformat(), "question": question, **result}
        with open(self.log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
