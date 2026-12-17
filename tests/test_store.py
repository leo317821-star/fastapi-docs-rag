"""Store tests. The same contract runs against the in-memory store (unit) and pgvector (db)."""

from __future__ import annotations

import uuid

import numpy as np
import pytest

from rag.chunking import Chunk
from rag.config import settings
from rag.store import MemoryStore, PgStore

DIM = 384


def make_chunks(n: int, doc: str = "d") -> list[Chunk]:
    return [Chunk(doc_id=doc, chunk_index=i, char_start=i * 10, char_end=i * 10 + 10,
                  token_start=i, token_end=i + 1, title="T", url="https://x/",
                  content=f"chunk {i}", anchors=[f"a{i}", "shared"]) for i in range(n)]


def unit_vectors(n: int, seed: int = 0) -> np.ndarray:
    v = np.random.default_rng(seed).normal(size=(n, DIM)).astype(np.float32)
    return v / np.linalg.norm(v, axis=1, keepdims=True)


@pytest.fixture
def memory_store():
    return MemoryStore()


@pytest.fixture
def pg_store():
    try:
        store = PgStore(settings.database_url)
        store.ensure_schema()
    except Exception as e:  # noqa: BLE001 - report why, then skip
        pytest.skip(f"pgvector not reachable at {settings.database_url}: {e}")
    created: list[str] = []
    store._test_created = created
    yield store
    for s in created:
        store.delete_strategy(s)
    store.close()


def new_strategy(store) -> str:
    name = f"test-{uuid.uuid4().hex[:8]}"
    if hasattr(store, "_test_created"):
        store._test_created.append(name)
    return name


# The contract, parametrized over both implementations.
STORES = [
    pytest.param("memory_store", id="memory"),
    pytest.param("pg_store", id="pg", marks=pytest.mark.db),
]


@pytest.mark.parametrize("store_fixture", STORES)
def test_upsert_is_idempotent(store_fixture, request):
    store = request.getfixturevalue(store_fixture)
    s = new_strategy(store)
    chunks, vecs = make_chunks(5), unit_vectors(5)
    store.upsert_strategy(s, chunks, vecs)
    store.upsert_strategy(s, chunks, vecs)
    assert store.count(s) == 5


@pytest.mark.parametrize("store_fixture", STORES)
def test_search_returns_exactly_k_sorted_by_similarity(store_fixture, request):
    store = request.getfixturevalue(store_fixture)
    s = new_strategy(store)
    chunks, vecs = make_chunks(20), unit_vectors(20)
    store.upsert_strategy(s, chunks, vecs)
    query = vecs[7]
    hits = store.search(query, s, k=5)
    assert len(hits) == 5
    assert hits[0].chunk.chunk_index == 7
    assert hits[0].score == pytest.approx(1.0, abs=1e-4)
    scores = [h.score for h in hits]
    assert scores == sorted(scores, reverse=True)
    expected = np.argsort(-(vecs @ query))[:5]
    assert [h.chunk.chunk_index for h in hits] == list(expected)


@pytest.mark.parametrize("store_fixture", STORES)
def test_strategies_do_not_mix(store_fixture, request):
    store = request.getfixturevalue(store_fixture)
    a, b = new_strategy(store), new_strategy(store)
    store.upsert_strategy(a, make_chunks(3, doc="A"), unit_vectors(3, seed=1))
    store.upsert_strategy(b, make_chunks(4, doc="B"), unit_vectors(4, seed=2))
    hits = store.search(unit_vectors(1, seed=3)[0], a, k=10)
    assert len(hits) == 3 and {h.chunk.doc_id for h in hits} == {"A"}
    assert store.count(b) == 4


@pytest.mark.parametrize("store_fixture", STORES)
def test_chunk_fields_survive_round_trip(store_fixture, request):
    store = request.getfixturevalue(store_fixture)
    s = new_strategy(store)
    chunks, vecs = make_chunks(2), unit_vectors(2)
    store.upsert_strategy(s, chunks, vecs)
    hit = store.search(vecs[1], s, k=1)[0]
    assert hit.chunk == chunks[1]


@pytest.mark.parametrize("store_fixture", STORES)
def test_mismatched_lengths_rejected(store_fixture, request):
    store = request.getfixturevalue(store_fixture)
    with pytest.raises(ValueError):
        store.upsert_strategy(new_strategy(store), make_chunks(3), unit_vectors(2))


@pytest.mark.db
def test_fresh_database_works_without_explicit_schema_setup():
    """A never-indexed database must answer count/search, not raise UndefinedTable."""
    import psycopg
    from psycopg.conninfo import conninfo_to_dict, make_conninfo

    name = f"test_{uuid.uuid4().hex[:8]}"
    try:
        admin = psycopg.connect(settings.database_url, autocommit=True, connect_timeout=3)
    except Exception as e:  # noqa: BLE001
        pytest.skip(f"pgvector not reachable: {e}")
    admin.execute(f"CREATE DATABASE {name}")
    params = conninfo_to_dict(settings.database_url)
    params["dbname"] = name
    try:
        store = PgStore(make_conninfo(**params))  # brand-new database, no ensure_schema() call
        assert store.count("fixed-384") == 0
        assert store.search(unit_vectors(1)[0], "fixed-384", k=5) == []
        store.close()
    finally:
        admin.execute(f"DROP DATABASE {name} WITH (FORCE)")
        admin.close()


@pytest.mark.parametrize("store_fixture", STORES)
def test_all_chunks_returns_one_strategy_in_order(store_fixture, request):
    store = request.getfixturevalue(store_fixture)
    a, b = make_chunks(3, doc="b") + make_chunks(2, doc="a"), make_chunks(4, doc="z")
    s1, s2 = f"all-{uuid.uuid4().hex[:8]}", f"all-{uuid.uuid4().hex[:8]}"
    store.upsert_strategy(s1, a, unit_vectors(5))
    store.upsert_strategy(s2, b, unit_vectors(4, seed=1))
    got = store.all_chunks(s1)
    assert [(c.doc_id, c.chunk_index) for c in got] == [("a", 0), ("a", 1), ("b", 0), ("b", 1), ("b", 2)]
    assert got[0] == make_chunks(2, doc="a")[0]
    assert store.all_chunks("missing-strategy") == []
    store.delete_strategy(s1)
    store.delete_strategy(s2)
