"""The evaluation runner, end to end with fakes: retrieval, generation, judge, resumable output."""

import json

import pytest

from conftest import FakeClaude
from rag.chunking import Chunk
from rag.evaluate import evaluate_item, run_eval
from rag.generate import IDK, Generator
from rag.judge import Judge
from rag.pipeline import RAG
from rag.store import MemoryStore

STRATEGY = "fixed-384"
RANGES = {(f"doc{i}", "a"): (0, 10) for i in range(8)}
OWN = {f"doc{i}#a": f"content {i}" for i in range(8)}


def verdict(n_facts=1, unsupported=()):
    return json.dumps({"facts": [{"index": i, "reason": "r", "present": True} for i in range(n_facts)],
                       "unsupported_claims": list(unsupported)})


def make_rag(fake_embedder, answer_text):
    chunks = [Chunk(f"doc{i}", 0, 0, 10, 0, 5, f"Title {i}", f"https://x/{i}/", f"content {i}", ["a"])
              for i in range(8)]
    store = MemoryStore()
    store.upsert_strategy(STRATEGY, chunks, fake_embedder.embed_passages([c.embed_text for c in chunks]))
    gen = Generator(FakeClaude(text=answer_text), model="claude-haiku-5-5", effort="low")
    return RAG(fake_embedder, store, gen, strategy=STRATEGY, k=5, log_path=None)


def item(id_="q001", category="factual", gold=(("doc3#a",),), evidence=("content 3",), facts=("f",)):
    answerable = category != "unanswerable"
    return {"id": id_, "question": f"What is content 3? ({id_})", "category": category,
            "expected_answer": "x" if answerable else IDK,
            "key_facts": list(facts) if answerable else [],
            "gold": [list(r) for r in gold] if answerable else [],
            "evidence": list(evidence) if answerable else []}


def run_item(fake_embedder, it, answer_text="content 3 is it [1].", judge_text=None):
    rag = make_rag(fake_embedder, answer_text)
    judge_client = FakeClaude(text=judge_text or verdict(len(it["key_facts"])))
    judge = Judge(judge_client, model="claude-haiku-5-5", effort="medium")
    rec = evaluate_item(it, rag, judge, k=5, ranges=RANGES, own_texts=OWN, ks=(1, 5, 8))
    return rec, judge_client


def test_record_has_retrieval_answer_and_judge(fake_embedder):
    rec, _ = run_item(fake_embedder, item())
    assert rec["id"] == "q001" and rec["answerable"] is True and rec["error"] is None
    assert set(rec["retrieval"]["at"]) == {1, 5, 8}
    assert rec["retrieval"]["at"][8]["full_hit"] is True  # all 8 chunks retrieved at k=8
    assert rec["answer"]["text"] == "content 3 is it [1]."
    assert rec["answer"].items() >= {"idk": False, "cited": True, "citations_valid": True}.items()
    assert rec["judge"]["correctness"] == 1.0 and rec["judge"]["faithful"] is True
    assert len(rec["context"]) == 5
    assert rec["cost_usd"]["generate"] > 0 and rec["cost_usd"]["judge"] > 0


def test_idk_on_answerable_scores_zero_without_calling_judge(fake_embedder):
    rec, judge_client = run_item(fake_embedder, item(), answer_text=IDK)
    assert rec["answer"]["idk"] is True
    assert rec["judge"] == {"correctness": 0.0, "faithful": None}
    assert judge_client.messages.calls == []


def test_idk_on_unanswerable_needs_no_judge(fake_embedder):
    rec, judge_client = run_item(fake_embedder, item(category="unanswerable"), answer_text=IDK)
    assert rec["retrieval"] is None
    assert rec["judge"] is None and judge_client.messages.calls == []


def test_answer_to_unanswerable_is_judged_for_faithfulness(fake_embedder):
    rec, judge_client = run_item(fake_embedder, item(category="unanswerable"),
                                 answer_text="Use slowapi [1].", judge_text=verdict(0, ["slowapi"]))
    assert len(judge_client.messages.calls) == 1
    assert rec["judge"]["faithful"] is False and rec["judge"]["correctness"] is None


def test_generation_error_is_recorded_not_raised(fake_embedder):
    rag = make_rag(fake_embedder, "x")
    rag.generator.client = FakeClaude(text="x", stop_reason="refusal")
    judge = Judge(FakeClaude(text=verdict()), model="claude-haiku-5-5", effort="medium")
    rec = evaluate_item(item(), rag, judge, k=5, ranges=RANGES, own_texts=OWN, ks=(5,))
    assert rec["error"].startswith("GenerationError")
    assert rec["answer"] is None and rec["retrieval"] is not None


def test_run_eval_is_resumable(fake_embedder, tmp_path):
    rag = make_rag(fake_embedder, "content 3 [1].")
    judge = Judge(FakeClaude(text=verdict()), model="claude-haiku-5-5", effort="medium")
    out = tmp_path / "run.jsonl"
    items = [item("q001"), item("q002"), item("q003")]
    kw = dict(k=5, ranges=RANGES, own_texts=OWN, ks=(5,))
    run_eval(items[:2], rag, judge, out_path=out, **kw)
    calls_before = len(rag.generator.client.messages.calls)
    records = run_eval(items, rag, judge, out_path=out, **kw)
    assert len(rag.generator.client.messages.calls) - calls_before == 1  # only q003 is new
    assert [r["id"] for r in records] == ["q001", "q002", "q003"]
    assert len(out.read_text(encoding="utf-8").splitlines()) == 3


def test_run_eval_retries_items_that_errored(fake_embedder, tmp_path):
    out = tmp_path / "run.jsonl"
    out.write_text(json.dumps({"id": "q001", "error": "GenerationError: refusal"}) + "\n", encoding="utf-8")
    rag = make_rag(fake_embedder, "content 3 [1].")
    judge = Judge(FakeClaude(text=verdict()), model="claude-haiku-5-5", effort="medium")
    records = run_eval([item("q001")], rag, judge, out_path=out, k=5, ranges=RANGES,
                       own_texts=OWN, ks=(5,))
    assert records[0]["error"] is None
    assert len(rag.generator.client.messages.calls) == 1


def test_retrieval_only_makes_no_api_calls(fake_embedder):
    rag = make_rag(fake_embedder, "x")
    rec = evaluate_item(item(), rag, None, k=5, ranges=RANGES, own_texts=OWN, ks=(5,), generate=False)
    assert rec["retrieval"]["at"][5]["full_hit"] in (True, False)
    assert rec["answer"] is None and rec["judge"] is None and rec["error"] is None
    assert rag.generator.client.messages.calls == []


class RaisingMessages:
    def __init__(self, exc):
        self.exc = exc
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        raise self.exc


def _api_error():
    import anthropic
    import httpx
    return anthropic.APIConnectionError(request=httpx.Request("POST", "https://api.anthropic.com"))


def test_api_error_in_generation_is_recorded_not_raised(fake_embedder):
    rag = make_rag(fake_embedder, "x")
    rag.generator.client.messages = RaisingMessages(_api_error())
    judge = Judge(FakeClaude(text=verdict()), model="claude-haiku-5-5", effort="medium")
    rec = evaluate_item(item(), rag, judge, k=5, ranges=RANGES, own_texts=OWN, ks=(5,))
    assert rec["error"].startswith("APIConnectionError") and rec["answer"] is None


def test_api_error_in_judge_is_recorded_not_raised(fake_embedder):
    rag = make_rag(fake_embedder, "content 3 [1].")
    judge_client = FakeClaude(text=verdict())
    judge_client.messages = RaisingMessages(_api_error())
    judge = Judge(judge_client, model="claude-haiku-5-5", effort="medium")
    rec = evaluate_item(item(), rag, judge, k=5, ranges=RANGES, own_texts=OWN, ks=(5,))
    assert rec["error"].startswith("APIConnectionError") and rec["answer"] is not None


def test_run_eval_redoes_items_from_a_different_config(fake_embedder, tmp_path):
    rag = make_rag(fake_embedder, "content 3 [1].")
    judge = Judge(FakeClaude(text=verdict()), model="claude-haiku-5-5", effort="medium")
    out = tmp_path / "run.jsonl"
    kw = dict(k=5, ranges=RANGES, own_texts=OWN, ks=(5,))
    run_eval([item("q001")], rag, judge, out_path=out, config={"judge_effort": "high"}, **kw)
    same = run_eval([item("q001")], rag, judge, out_path=out, config={"judge_effort": "high"}, **kw)
    assert len(rag.generator.client.messages.calls) == 1
    assert same[0]["config"] == {"judge_effort": "high"}
    run_eval([item("q001")], rag, judge, out_path=out, config={"judge_effort": "medium"}, **kw)
    assert len(rag.generator.client.messages.calls) == 2
