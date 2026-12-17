import pytest

from rag.pricing import Usage, cost_usd


def test_haiku_input_and_output():
    # $0.10 / MTok in, $0.50 / MTok out
    u = Usage(input_tokens=2_000, output_tokens=400)
    assert cost_usd("claude-haiku-5-5", u) == pytest.approx(2_000 * 0.10e-6 + 400 * 0.50e-6)


def test_cache_tokens_are_billed_at_their_own_rates():
    # cache write = 1.25x input, cache read = 0.1x input
    u = Usage(input_tokens=0, output_tokens=0,
              cache_creation_input_tokens=10_000, cache_read_input_tokens=10_000)
    assert cost_usd("claude-haiku-5-5", u) == pytest.approx(10_000 * 0.10e-6 * (1.25 + 0.1))


def test_cache_tokens_count_towards_the_long_prompt_tier():
    u = Usage(input_tokens=1_000, output_tokens=0, cache_read_input_tokens=120_000)
    assert cost_usd("claude-haiku-5-5", u) == pytest.approx(
        1_000 * 0.50e-6 + 120_000 * 0.50e-6 * 0.1)


def test_haiku_long_prompt_tier_above_100k_input():
    # prompts over 100K input tokens: $0.50 / $2.50 per MTok
    u = Usage(input_tokens=150_000, output_tokens=1_000)
    assert cost_usd("claude-haiku-5-5", u) == pytest.approx(150_000 * 0.50e-6 + 1_000 * 2.50e-6)


def test_other_models_priced():
    u = Usage(input_tokens=1_000_000, output_tokens=1_000_000)
    assert cost_usd("claude-sonnet-5-5", u) == pytest.approx(2.0 + 10.0)
    assert cost_usd("claude-opus-5-5", u) == pytest.approx(4.0 + 20.0)


def test_unknown_model_raises():
    with pytest.raises(KeyError, match="no price"):
        cost_usd("gpt-whatever", Usage(input_tokens=1, output_tokens=1))


def test_usage_from_sdk_object_tolerates_missing_cache_fields():
    class SdkUsage:  # shape of anthropic's response.usage
        input_tokens = 10
        output_tokens = 5
        cache_creation_input_tokens = None
        cache_read_input_tokens = None

    u = Usage.from_sdk(SdkUsage())
    assert (u.input_tokens, u.output_tokens, u.cache_creation_input_tokens,
            u.cache_read_input_tokens) == (10, 5, 0, 0)
