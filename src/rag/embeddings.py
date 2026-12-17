"""Local embeddings with fastembed (ONNX, CPU)."""

from __future__ import annotations

import numpy as np

from rag.tokenizer import EMBED_MODEL

DIM = 384
# bge-*-v1.5 retrieval instruction for queries (not passages). fastembed's
# query_embed() does NOT add it (checked against fastembed 0.10), so we do.
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "


def _normalize(x: np.ndarray) -> np.ndarray:
    return x / np.linalg.norm(x, axis=-1, keepdims=True)


class Embedder:
    def __init__(self, model_name: str = EMBED_MODEL, batch_size: int = 32):
        from fastembed import TextEmbedding

        self.model_name = model_name
        self.batch_size = batch_size
        self._model = TextEmbedding(model_name)

    def embed_passages(self, texts: list[str]) -> np.ndarray:
        vecs = np.array(list(self._model.embed(texts, batch_size=self.batch_size)), dtype=np.float32)
        return _normalize(vecs)

    def embed_query(self, query: str) -> np.ndarray:
        return self.embed_passages([QUERY_PREFIX + query])[0]
