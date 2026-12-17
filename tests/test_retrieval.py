"""Retrievers: BM25, dense, hybrid (RRF) and reranking, on synthetic chunks."""

import pytest

from rag.chunking import Chunk
from rag.retrieval import (
    BM25Index,
    BM25Retriever,
    DenseRetriever,
    HybridRetriever,
    RerankRetriever,
    tokenize_bm25,
)
from rag.store import Hit, MemoryStore


def ch(i, content, doc="d"):
    return Chunk(doc, i, 0, len(content), 0, 1, f"T{i}", f"https://x/{i}", content, ["a"])


CHUNKS = [
    ch(0, "Path parameters are declared in the path string."),
    ch(1, "Set response_model_exclude_unset=True to skip unset fields."),
    ch(2, "Query parameters that are not in the path. Query parameters everywhere."),
    ch(3, "Background tasks run after the response is sent."),
]


def ids(hits):
    return [h.chunk.chunk_index for h in hits]


# --- BM25 ---

def test_tokenize_keeps_identifiers_and_drops_stopwords():
    toks = tokenize_bm25("Use the response_model_exclude_unset=True in @app.get()!")
    assert "response_model_exclude_unset" in toks
    assert {"true", "app", "get", "use"} <= set(toks)
    assert "the" not in toks and "in" not in toks


def test_bm25_ranks_exact_identifier_first():
    hits = BM25Retriever(CHUNKS).retrieve("how do I use response_model_exclude_unset", k=3)
    assert ids(hits)[0] == 1


def test_bm25_prefers_rare_terms():
    chunks = [ch(0, "common words common"), ch(1, "common rare"), ch(2, "common text")]
    assert ids(BM25Index(chunks).search("common rare", k=3))[0] == 1


def test_bm25_omits_chunks_without_query_terms_and_respects_k():
    hits = BM25Retriever(CHUNKS).retrieve("query parameters", k=10)
    assert 3 not in ids(hits)
    assert len(BM25Retriever(CHUNKS).retrieve("parameters", k=1)) == 1
    assert BM25Retriever(CHUNKS).retrieve("zzz", k=5) == []


def test_bm25_scores_descend():
    hits = BM25Retriever(CHUNKS).retrieve("query parameters path", k=4)
    assert [h.score for h in hits] == sorted((h.score for h in hits), reverse=True)


# --- dense ---

def test_dense_retriever_matches_store_search(fake_embedder):
    store = MemoryStore()
    store.upsert_strategy("s", CHUNKS, fake_embedder.embed_passages([c.embed_text for c in CHUNKS]))
    got = DenseRetriever(fake_embedder, store, "s").retrieve("background", k=2)
    assert got == store.search(fake_embedder.embed_query("background"), "s", 2)


# --- hybrid (reciprocal rank fusion) ---

class Fixed:
    def __init__(self, order):
        self.order = order
        self.asked = []

    def retrieve(self, question, k):
        self.asked.append(k)
        return [Hit(CHUNKS[i], 1.0) for i in self.order[:k]]


def test_hybrid_rrf_rewards_agreement():
    hyb = HybridRetriever(Fixed([0, 1, 2]), Fixed([1, 3, 0]), pool=50, k_rrf=60)
    hits = hyb.retrieve("q", k=4)
    assert ids(hits)[0] == 1  # ranks 2 and 1
    assert ids(hits)[1] == 0  # ranks 1 and 3
    assert set(ids(hits)) == {0, 1, 2, 3}
    assert hits[0].score == pytest.approx(1 / 62 + 1 / 61)


def test_hybrid_asks_each_retriever_for_the_pool():
    a, b = Fixed([0, 1]), Fixed([2])
    HybridRetriever(a, b, pool=50).retrieve("q", k=2)
    assert a.asked == [50] and b.asked == [50]


# --- reranking ---

class LengthReranker:
    """Scores longer passages higher: an easy order to check."""

    def __init__(self):
        self.calls = []

    def score(self, question, passages):
        self.calls.append((question, list(passages)))
        return [float(len(p)) for p in passages]


def test_rerank_reorders_candidates_and_cuts_to_k():
    rr = LengthReranker()
    hits = RerankRetriever(Fixed([0, 1, 2, 3]), rr, candidates=20).retrieve("q", k=2)
    lengths = {c.chunk_index: len(c.embed_text) for c in CHUNKS}
    expected = sorted(lengths, key=lengths.get, reverse=True)[:2]
    assert ids(hits) == expected
    assert hits[0].score == float(lengths[expected[0]])
    assert len(rr.calls[0][1]) == 4  # every candidate was scored


def test_rerank_fetches_at_least_k_candidates():
    base = Fixed([0, 1, 2, 3])
    RerankRetriever(base, LengthReranker(), candidates=2).retrieve("q", k=3)
    assert base.asked == [3]


def test_rerank_with_no_candidates_returns_empty():
    assert RerankRetriever(Fixed([]), LengthReranker()).retrieve("q", k=3) == []


@pytest.mark.slow
def test_real_reranker_puts_relevant_passage_first():
    from rag.retrieval import Reranker
    scores = Reranker().score("How do I run tasks after returning a response?",
                              [c.embed_text for c in CHUNKS])
    assert max(range(len(scores)), key=scores.__getitem__) == 3


# --- names and factory ---

def test_build_retriever_kinds_and_names(fake_embedder):
    from rag.retrieval import build_retriever
    store = MemoryStore()
    store.upsert_strategy("s", CHUNKS, fake_embedder.embed_passages([c.embed_text for c in CHUNKS]))
    assert build_retriever("dense", False, fake_embedder, store, "s").name == "dense"
    bm = build_retriever("bm25", False, fake_embedder, store, "s")
    assert bm.name == "bm25" and ids(bm.retrieve("response_model_exclude_unset", 1)) == [1]
    hy = build_retriever("hybrid", True, fake_embedder, store, "s", reranker=LengthReranker())
    assert hy.name == "hybrid+rerank"
    assert len(hy.retrieve("query parameters", 2)) == 2
    with pytest.raises(ValueError, match="retriever"):
        build_retriever("magic", False, fake_embedder, store, "s")
