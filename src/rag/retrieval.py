"""Retrievers with one interface, `.retrieve(question, k) -> list[Hit]`.

- DenseRetriever: the baseline, cosine search over the embeddings in the store.
- BM25Retriever: lexical search in pure Python; good at exact identifiers.
- HybridRetriever: reciprocal rank fusion (RRF) of two retrievers.
- RerankRetriever: re-scores a base retriever's top candidates with a cross-encoder.
"""

from __future__ import annotations

import math
import re
from collections import Counter

from rag.store import Hit

STOPWORDS = frozenset(
    "a an the and or of to in on at by for with from as is are was were be been it its this that "
    "these those i me my we you your how do does did what which when where who can could should "
    "would will if then there here about into than so".split())
_TOKEN = re.compile(r"[a-z0-9_]+")


def tokenize_bm25(text: str) -> list[str]:
    """Lowercase word tokens; identifiers such as response_model_exclude_unset stay whole."""
    return [t for t in _TOKEN.findall(text.lower()) if t not in STOPWORDS]


class BM25Index:
    def __init__(self, chunks: list, k1: float = 1.5, b: float = 0.75):
        self.chunks = list(chunks)
        self.k1, self.b = k1, b
        self.tfs = [Counter(tokenize_bm25(c.embed_text)) for c in self.chunks]
        self.lengths = [sum(tf.values()) for tf in self.tfs]
        self.avg_len = (sum(self.lengths) / len(self.lengths)) if self.lengths else 0.0
        n = len(self.chunks)
        df = Counter(t for tf in self.tfs for t in tf)
        self.idf = {t: math.log(1 + (n - d + 0.5) / (d + 0.5)) for t, d in df.items()}

    def search(self, query: str, k: int) -> list[Hit]:
        terms = [t for t in dict.fromkeys(tokenize_bm25(query)) if t in self.idf]
        scored = []
        for i, (tf, length) in enumerate(zip(self.tfs, self.lengths)):
            s = 0.0
            for t in terms:
                f = tf.get(t)
                if f:
                    norm = self.k1 * (1 - self.b + self.b * length / self.avg_len)
                    s += self.idf[t] * f * (self.k1 + 1) / (f + norm)
            if s > 0:
                scored.append((s, i))
        scored.sort(key=lambda x: (-x[0], x[1]))
        return [Hit(self.chunks[i], s) for s, i in scored[:k]]


class BM25Retriever:
    name = "bm25"

    def __init__(self, chunks: list):
        self.index = BM25Index(chunks)

    def retrieve(self, question: str, k: int) -> list[Hit]:
        return self.index.search(question, k)


class DenseRetriever:
    name = "dense"

    def __init__(self, embedder, store, strategy: str):
        self.embedder, self.store, self.strategy = embedder, store, strategy

    def retrieve(self, question: str, k: int) -> list[Hit]:
        return self.store.search(self.embedder.embed_query(question), self.strategy, k)


def _key(chunk) -> tuple[str, int]:
    return chunk.doc_id, chunk.chunk_index


class HybridRetriever:
    """Reciprocal rank fusion: score = sum over retrievers of 1 / (k_rrf + rank)."""

    name = "hybrid"

    def __init__(self, first, second, pool: int = 50, k_rrf: int = 60):
        self.retrievers = (first, second)
        self.pool, self.k_rrf = pool, k_rrf

    def retrieve(self, question: str, k: int) -> list[Hit]:
        scores: dict[tuple[str, int], float] = {}
        chunks: dict[tuple[str, int], object] = {}
        for r in self.retrievers:
            for rank, h in enumerate(r.retrieve(question, max(self.pool, k)), 1):
                key = _key(h.chunk)
                chunks.setdefault(key, h.chunk)
                scores[key] = scores.get(key, 0.0) + 1 / (self.k_rrf + rank)
        order = sorted(scores, key=lambda key: -scores[key])  # stable: first seen wins ties
        return [Hit(chunks[key], scores[key]) for key in order[:k]]


class Reranker:
    """Local cross-encoder (fastembed, ONNX on CPU)."""

    def __init__(self, model_name: str = "BAAI/bge-reranker-base", batch_size: int = 8):
        from fastembed.rerank.cross_encoder import TextCrossEncoder

        self.model_name = model_name
        self.batch_size = batch_size
        self._model = TextCrossEncoder(model_name)

    def score(self, question: str, passages: list[str]) -> list[float]:
        return [float(s) for s in self._model.rerank(question, passages, batch_size=self.batch_size)]


class RerankRetriever:
    def __init__(self, base, reranker, candidates: int = 20):
        self.base, self.reranker, self.candidates = base, reranker, candidates
        self.name = f"{getattr(base, 'name', 'base')}+rerank"

    def retrieve(self, question: str, k: int) -> list[Hit]:
        cands = self.base.retrieve(question, max(self.candidates, k))
        if not cands:
            return []
        scores = self.reranker.score(question, [h.chunk.embed_text for h in cands])
        order = sorted(range(len(cands)), key=lambda i: -scores[i])
        return [Hit(cands[i].chunk, scores[i]) for i in order[:k]]


def build_retriever(kind: str, rerank: bool, embedder, store, strategy: str, reranker=None):
    """dense | bm25 | hybrid, optionally reranked.

    BM25 is built once from the strategy's stored chunks: after reindexing, restart
    the server (or rebuild the retriever) so BM25 and dense search see the same chunks.
    """
    dense = DenseRetriever(embedder, store, strategy)
    if kind == "dense":
        base = dense
    elif kind in ("bm25", "hybrid"):
        bm25 = BM25Retriever(store.all_chunks(strategy))
        base = bm25 if kind == "bm25" else HybridRetriever(dense, bm25)
    else:
        raise ValueError(f"unknown retriever {kind!r}; use dense, bm25 or hybrid")
    if rerank:
        return RerankRetriever(base, reranker or Reranker())
    return base
