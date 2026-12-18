"""Settings from environment variables (and .env if present)."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Mapping

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
EFFORTS = ("low", "medium", "high", "xhigh", "max")
RETRIEVERS = ("dense", "bm25", "hybrid")
RERANK = {"on": True, "off": False}


@dataclass(frozen=True)
class Settings:
    database_url: str = "postgresql://rag:rag@localhost:5433/rag"
    model: str = "claude-haiku-5-5"
    effort: str = "low"
    strategy: str = "fixed-384"
    top_k: int = 8
    retriever: str = "dense"
    rerank: bool = False
    log_path: Path = field(default=ROOT / "data" / "logs" / "queries.jsonl")
    processed_dir: Path = field(default=ROOT / "data" / "processed")


def load_settings(env: Mapping[str, str]) -> Settings:
    """Build settings from an environment mapping; blank values count as unset."""
    defaults = Settings()

    def get(name: str, default: str) -> str:
        value = (env.get(name) or "").strip()
        return value or default

    try:
        top_k = int(get("RAG_TOP_K", str(defaults.top_k)))
    except ValueError:
        raise ValueError(f"RAG_TOP_K must be an integer, got {env.get('RAG_TOP_K')!r}") from None
    if top_k < 1:
        raise ValueError(f"RAG_TOP_K must be >= 1, got {top_k}")
    effort = get("RAG_EFFORT", defaults.effort)
    if effort not in EFFORTS:
        raise ValueError(f"RAG_EFFORT must be one of {EFFORTS}, got {effort!r}")
    retriever = get("RAG_RETRIEVER", defaults.retriever)
    if retriever not in RETRIEVERS:
        raise ValueError(f"RAG_RETRIEVER must be one of {RETRIEVERS}, got {retriever!r}")
    rerank = get("RAG_RERANK", "on" if defaults.rerank else "off").lower()
    if rerank not in RERANK:
        raise ValueError(f"RAG_RERANK must be 'on' or 'off', got {rerank!r}")
    return Settings(
        database_url=get("DATABASE_URL", defaults.database_url),
        model=get("RAG_MODEL", defaults.model),
        effort=effort,
        strategy=get("RAG_STRATEGY", defaults.strategy),
        top_k=top_k,
        retriever=retriever,
        rerank=RERANK[rerank],
    )


load_dotenv(ROOT / ".env")
settings = load_settings(os.environ)
