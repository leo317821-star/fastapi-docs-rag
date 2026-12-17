"""The embedding model's own tokenizer, used to size chunks in model tokens."""

from __future__ import annotations

from functools import lru_cache

from tokenizers import Tokenizer

EMBED_MODEL = "BAAI/bge-small-en-v1.5"


@lru_cache(maxsize=1)
def load_tokenizer(model_name: str = EMBED_MODEL) -> Tokenizer:
    """A copy of fastembed's tokenizer with truncation/padding off, so counts are honest.

    fastembed truncates silently at 512 tokens when embedding; chunking must stay
    under that limit, so we measure with the same tokenizer but without truncation.
    """
    from fastembed import TextEmbedding

    model = TextEmbedding(model_name)
    tok = Tokenizer.from_str(model.model.tokenizer.to_str())
    tok.no_truncation()
    tok.no_padding()
    return tok
