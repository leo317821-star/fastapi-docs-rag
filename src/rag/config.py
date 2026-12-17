"""Settings from environment variables (and .env if present)."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")


@dataclass(frozen=True)
class Settings:
    database_url: str = os.getenv("DATABASE_URL", "postgresql://rag:rag@localhost:5433/rag")
    model: str = os.getenv("RAG_MODEL", "claude-haiku-5-5")
    effort: str = os.getenv("RAG_EFFORT", "low")
    strategy: str = os.getenv("RAG_STRATEGY", "fixed-384")
    top_k: int = int(os.getenv("RAG_TOP_K", "5"))
    log_path: Path = ROOT / "data" / "logs" / "queries.jsonl"
    processed_dir: Path = ROOT / "data" / "processed"


settings = Settings()
