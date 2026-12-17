import pytest

from rag.config import load_settings


def test_defaults_when_env_empty():
    s = load_settings({})
    assert (s.model, s.effort, s.strategy, s.top_k) == ("claude-haiku-5-5", "low", "fixed-384", 5)


def test_blank_values_are_treated_as_unset():
    s = load_settings({"RAG_TOP_K": "", "RAG_EFFORT": " ", "RAG_MODEL": ""})
    assert (s.top_k, s.effort, s.model) == (5, "low", "claude-haiku-5-5")


@pytest.mark.parametrize("env,match", [({"RAG_TOP_K": "abc"}, "RAG_TOP_K"),
                                       ({"RAG_TOP_K": "0"}, "RAG_TOP_K"),
                                       ({"RAG_EFFORT": "turbo"}, "RAG_EFFORT")])
def test_invalid_values_raise_clear_errors(env, match):
    with pytest.raises(ValueError, match=match):
        load_settings(env)


def test_retriever_settings():
    s = load_settings({})
    assert (s.retriever, s.rerank) == ("dense", False)
    s = load_settings({"RAG_RETRIEVER": "hybrid", "RAG_RERANK": "on"})
    assert (s.retriever, s.rerank) == ("hybrid", True)
    assert load_settings({"RAG_RERANK": "off"}).rerank is False


@pytest.mark.parametrize("env,match", [({"RAG_RETRIEVER": "magic"}, "RAG_RETRIEVER"),
                                       ({"RAG_RERANK": "maybe"}, "RAG_RERANK")])
def test_invalid_retriever_settings(env, match):
    with pytest.raises(ValueError, match=match):
        load_settings(env)
