import pytest

from conftest import FakeClaude
from rag.chunking import Chunk
from rag.generate import IDK, SYSTEM_PROMPT, GenerationError, Generator, build_user_prompt
from rag.store import Hit


def hits():
    return [
        Hit(Chunk("tutorial/query-params", 0, 0, 10, 0, 5, "Query Parameters",
                  "https://fastapi.tiangolo.com/tutorial/query-params/",
                  "Optional params default to None.", ["optional-parameters"]), 0.81),
        Hit(Chunk("tutorial/path-params", 2, 50, 90, 10, 20, "Path Parameters",
                  "https://fastapi.tiangolo.com/tutorial/path-params/",
                  "Path params are declared in the path.", ["path-parameters"]), 0.62),
    ]


def test_prompt_numbers_context_blocks_with_title_and_url():
    p = build_user_prompt("How do I make a query param optional?", hits())
    assert "[1] Query Parameters (https://fastapi.tiangolo.com/tutorial/query-params/)" in p
    assert "[2] Path Parameters (https://fastapi.tiangolo.com/tutorial/path-params/)" in p
    assert p.index("[1]") < p.index("Optional params default to None.") < p.index("[2]")
    assert p.rstrip().endswith("How do I make a query param optional?")


def test_system_prompt_requires_grounding_citations_and_idk():
    assert "only" in SYSTEM_PROMPT.lower()
    assert "[n]" in SYSTEM_PROMPT
    assert IDK in SYSTEM_PROMPT


def test_request_parameters(fake_claude):
    Generator(fake_claude, model="claude-haiku-5-5", effort="low").generate("q?", hits())
    call = fake_claude.messages.calls[0]
    assert call["model"] == "claude-haiku-5-5"
    assert call["max_tokens"] == 8000
    assert call["output_config"] == {"effort": "low"}
    assert call["system"] == SYSTEM_PROMPT
    assert call["messages"] == [{"role": "user", "content": build_user_prompt("q?", hits())}]
    assert "temperature" not in call and "thinking" not in call


def test_returns_text_and_usage_ignoring_thinking_blocks(fake_claude):
    g = Generator(fake_claude, model="claude-haiku-5-5", effort="low").generate("q?", hits())
    assert g.text == "FastAPI uses type hints [1]."
    assert (g.usage.input_tokens, g.usage.output_tokens) == (1200, 80)
    assert g.model == "claude-haiku-5-5"


@pytest.mark.parametrize("stop_reason", ["max_tokens", "refusal"])
def test_truncated_or_refused_answers_raise(stop_reason):
    client = FakeClaude(stop_reason=stop_reason)
    with pytest.raises(GenerationError, match=stop_reason):
        Generator(client, model="claude-haiku-5-5", effort="low").generate("q?", hits())


def test_no_text_block_raises():
    client = FakeClaude(text=None)
    with pytest.raises(GenerationError, match="no text"):
        Generator(client, model="claude-haiku-5-5", effort="low").generate("q?", hits())


def test_missing_credentials_raise_clear_error():
    class NoAuthMessages:
        def create(self, **kwargs):  # what anthropic 2.x raises with no key and no sign-in
            raise TypeError("Could not resolve authentication method. Expected one of api_key, ...")

    class NoAuthClient:
        messages = NoAuthMessages()

    with pytest.raises(GenerationError, match="credentials"):
        Generator(NoAuthClient(), model="claude-haiku-5-5", effort="low").generate("q?", hits())


def test_multiple_text_blocks_are_separated():
    from types import SimpleNamespace

    client = FakeClaude()
    client.messages.response.content = [SimpleNamespace(type="text", text="Use Query. "),
                                        SimpleNamespace(type="text", text="Example:")]
    g = Generator(client, model="claude-haiku-5-5", effort="low").generate("q?", hits())
    assert g.text == "Use Query.\n\nExample:"


@pytest.mark.api
def test_real_claude_answers_with_a_citation():
    import anthropic

    g = Generator(anthropic.Anthropic(), model="claude-haiku-5-5", effort="low").generate(
        "How do I make a query parameter optional?", hits())
    assert "[1]" in g.text
    assert g.usage.input_tokens > 0 and g.usage.output_tokens > 0
