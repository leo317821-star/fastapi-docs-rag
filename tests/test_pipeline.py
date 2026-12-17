import json

import pytest

from conftest import FakeClaude
from rag.chunking import Chunk
from rag.generate import Generator
from rag.pipeline import RAG
from rag.pricing import Usage, cost_usd
from rag.store import MemoryStore

STRATEGY = "fixed-384"


@pytest.fixture
def rag(fake_embedder, fake_claude, tmp_path):
    chunks = [Chunk(f"doc{i}", 0, 0, 10, 0, 5, f"Title {i}", f"https://x/{i}/", f"content {i}", [f"a{i}"])
              for i in range(8)]
    store = MemoryStore()
    store.upsert_strategy(STRATEGY, chunks, fake_embedder.embed_passages([c.embed_text for c in chunks]))
    gen = Generator(fake_claude, model="claude-haiku-5-5", effort="low")
    return RAG(fake_embedder, store, gen, strategy=STRATEGY, k=5, log_path=tmp_path / "q.jsonl")


def test_answer_has_full_result_shape(rag):
    r = rag.answer("What is content 3?")
    assert r["answer"] == "FastAPI uses type hints [1]."
    assert len(r["sources"]) == 5
    assert [s["n"] for s in r["sources"]] == [1, 2, 3, 4, 5]
    assert set(r["sources"][0]) == {"n", "doc_id", "title", "url", "anchors", "score",
                                    "char_start", "char_end"}
    assert set(r["timings_ms"]) == {"retrieve", "generate", "total"}
    assert all(v >= 0 for v in r["timings_ms"].values())
    assert r["timings_ms"]["total"] >= r["timings_ms"]["generate"]
    assert r["usage"] == {"input_tokens": 1200, "output_tokens": 80,
                          "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0}
    assert r["cost_usd"] == pytest.approx(cost_usd("claude-haiku-5-5", Usage(1200, 80)))
    assert (r["model"], r["effort"], r["strategy"], r["k"]) == ("claude-haiku-5-5", "low", STRATEGY, 5)
    assert r["retriever"] == "dense"


def test_sources_are_the_retrieved_chunks_in_prompt_order(rag, fake_claude):
    r = rag.answer("What is content 3?")
    prompt = fake_claude.messages.calls[0]["messages"][0]["content"]
    for s in r["sources"]:
        assert f"[{s['n']}] {s['title']} ({s['url']})" in prompt


def test_k_can_be_overridden_per_call(rag):
    assert len(rag.answer("q", k=2)["sources"]) == 2


def test_each_query_is_logged_as_one_json_line(rag, tmp_path):
    rag.answer("first?")
    rag.answer("second?")
    lines = (tmp_path / "q.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2
    rec = json.loads(lines[1])
    assert rec["question"] == "second?"
    for key in ("ts", "model", "effort", "strategy", "k", "usage", "cost_usd", "timings_ms", "sources", "answer"):
        assert key in rec


def test_retrieve_only_does_not_call_the_llm(rag, fake_claude):
    hits = rag.retrieve("anything", k=3)
    assert len(hits) == 3
    assert fake_claude.messages.calls == []


def test_empty_question_rejected(rag):
    with pytest.raises(ValueError):
        rag.answer("   ")


def test_unpriced_model_rejected_at_construction(fake_embedder, fake_claude):
    gen = Generator(fake_claude, model="claude-unpriced-9", effort="low")
    with pytest.raises(ValueError, match="no price"):
        RAG(fake_embedder, MemoryStore(), gen, strategy=STRATEGY)
    assert fake_claude.messages.calls == []


def test_empty_index_raises_before_calling_the_llm(fake_embedder, fake_claude):
    from rag.pipeline import RetrievalError

    gen = Generator(fake_claude, model="claude-haiku-5-5", effort="low")
    rag = RAG(fake_embedder, MemoryStore(), gen, strategy="not-indexed")
    with pytest.raises(RetrievalError, match="not-indexed"):
        rag.answer("anything?")
    assert fake_claude.messages.calls == []


def test_custom_retriever_is_used(fake_embedder, fake_claude):
    from rag.store import Hit

    class Only:
        name = "only"

        def __init__(self, chunk):
            self.chunk = chunk

        def retrieve(self, question, k):
            return [Hit(self.chunk, 0.5)]

    c = Chunk("only-doc", 0, 0, 4, 0, 1, "Only", "https://x/only/", "only", ["a"])
    gen = Generator(fake_claude, model="claude-haiku-5-5", effort="low")
    rag = RAG(fake_embedder, MemoryStore(), gen, strategy=STRATEGY, k=5, retriever=Only(c))
    r = rag.answer("q")
    assert [s["doc_id"] for s in r["sources"]] == ["only-doc"]
    assert r["retriever"] == "only"


def test_no_hits_from_an_indexed_strategy_answers_idk_without_paying(rag, fake_claude):
    from rag.generate import IDK

    class Nothing:
        name = "nothing"

        def retrieve(self, question, k):
            return []

    rag.retriever = Nothing()
    r = rag.answer("how do I do it?")
    assert r["answer"] == IDK and r["sources"] == [] and r["cost_usd"] == 0.0
    assert fake_claude.messages.calls == []
