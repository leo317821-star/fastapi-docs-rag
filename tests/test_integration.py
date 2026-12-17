"""End-to-end retrieval against the real index (run `python scripts/index.py` first)."""

import pytest

from rag.config import settings
from rag.embeddings import Embedder
from rag.store import PgStore

pytestmark = [pytest.mark.db, pytest.mark.slow]


@pytest.fixture(scope="module")
def search():
    try:
        store = PgStore(settings.database_url)
    except Exception as e:  # noqa: BLE001
        pytest.skip(f"pgvector not reachable: {e}")
    if store.count(settings.strategy) == 0:
        pytest.skip(f"strategy {settings.strategy!r} not indexed: run scripts/index.py")
    emb = Embedder()
    yield lambda q, k=5: store.search(emb.embed_query(q), settings.strategy, k)
    store.close()


@pytest.mark.parametrize("question,expected_doc", [
    ("How do I declare an optional query parameter?", "tutorial/query-params"),
    ("How do I hash passwords when using OAuth2 with JWT tokens?", "tutorial/security/oauth2-jwt"),
    ("How do I run FastAPI with multiple worker processes?", "deployment/server-workers"),
])
def test_expected_page_in_top5(search, question, expected_doc):
    docs = [h.chunk.doc_id for h in search(question)]
    assert expected_doc in docs, docs


def test_search_returns_exactly_k(search):
    assert len(search("dependencies", k=7)) == 7
