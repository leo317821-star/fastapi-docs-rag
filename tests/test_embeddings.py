import numpy as np
import pytest

from rag.embeddings import DIM, QUERY_PREFIX, Embedder

pytestmark = pytest.mark.slow


@pytest.fixture(scope="module")
def emb():
    return Embedder()


def test_passages_have_model_dimension_and_unit_norm(emb):
    vecs = emb.embed_passages(["FastAPI is a web framework.", "Uvicorn runs ASGI apps."])
    assert vecs.shape == (2, DIM) == (2, 384)
    assert np.allclose(np.linalg.norm(vecs, axis=1), 1.0, atol=1e-4)


def test_query_has_unit_norm(emb):
    q = emb.embed_query("How do I declare a path parameter?")
    assert q.shape == (DIM,)
    assert np.linalg.norm(q) == pytest.approx(1.0, abs=1e-4)


def test_relevant_passage_scores_higher(emb):
    q = emb.embed_query("How do I declare an optional query parameter?")
    p = emb.embed_passages([
        "Query parameters can be optional by setting their default to None: q: str | None = None.",
        "To deploy with Docker, write a Dockerfile that copies your app and runs fastapi run.",
    ])
    scores = p @ q
    assert scores[0] > scores[1]


def test_query_prefix_applied_exactly_once(emb):
    q = "What is dependency injection?"
    with_prefix_once = emb.embed_passages([QUERY_PREFIX + q])[0]
    assert np.allclose(emb.embed_query(q), with_prefix_once, atol=1e-5)
