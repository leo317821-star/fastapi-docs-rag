"""Chunk, embed and store the corpus for one strategy.

Usage: python scripts/index.py --strategy fixed-384
"""

from __future__ import annotations

import argparse
import json
import time

from rag.chunking import STRATEGIES, chunk_corpus
from rag.config import settings
from rag.embeddings import Embedder
from rag.store import PgStore
from rag.tokenizer import load_tokenizer

MODEL_MAX_TOKENS = 512


def load_corpus():
    p = settings.processed_dir
    docs = [json.loads(l) for l in open(p / "docs.jsonl", encoding="utf-8")]
    sections = [json.loads(l) for l in open(p / "sections.jsonl", encoding="utf-8")]
    return docs, sections


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--strategy", default=settings.strategy, choices=sorted(STRATEGIES))
    args = ap.parse_args()
    if args.strategy not in STRATEGIES:  # argparse does not check a default taken from .env
        ap.error(f"unknown strategy {args.strategy!r} (RAG_STRATEGY?); choose from {sorted(STRATEGIES)}")

    t0 = time.perf_counter()
    docs, sections = load_corpus()
    tok = load_tokenizer()
    chunks = chunk_corpus(docs, sections, tok, **STRATEGIES[args.strategy])
    lengths = [len(tok.encode(c.embed_text).ids) for c in chunks]
    if max(lengths) > MODEL_MAX_TOKENS:
        raise SystemExit(f"{sum(l > MODEL_MAX_TOKENS for l in lengths)} chunks exceed {MODEL_MAX_TOKENS} tokens")
    t1 = time.perf_counter()

    vectors = Embedder().embed_passages([c.embed_text for c in chunks])
    t2 = time.perf_counter()

    store = PgStore(settings.database_url)
    store.ensure_schema()
    store.upsert_strategy(args.strategy, chunks, vectors)
    n = store.count(args.strategy)
    store.close()
    t3 = time.perf_counter()

    if n != len(chunks):
        raise SystemExit(f"stored {n} rows but produced {len(chunks)} chunks")
    print(f"strategy={args.strategy} docs={len(docs)} chunks={n} "
          f"tokens/chunk mean={sum(lengths) / len(lengths):.0f} max={max(lengths)}")
    print(f"time: chunk {t1 - t0:.1f}s, embed {t2 - t1:.1f}s, store {t3 - t2:.1f}s")


if __name__ == "__main__":
    main()
