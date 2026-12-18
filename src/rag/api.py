"""HTTP API and a minimal web page.

Run: uvicorn rag.api:app --reload
"""

from __future__ import annotations

import threading
from pathlib import Path
from typing import Annotated, Callable

import anthropic
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, StringConstraints

from rag.generate import GenerationError, MissingCredentialsError
from rag.pipeline import RAG, RetrievalError

STATIC = Path(__file__).parent / "static"


class AskRequest(BaseModel):
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
    k: int | None = Field(default=None, ge=1, le=50)


def default_rag() -> RAG:
    from rag.config import settings
    from rag.embeddings import Embedder
    from rag.generate import Generator
    from rag.store import PgStore

    from rag.retrieval import build_retriever

    generator = Generator(anthropic.Anthropic(), model=settings.model, effort=settings.effort)
    embedder, store = Embedder(), PgStore(settings.database_url)
    retriever = build_retriever(settings.retriever, settings.rerank, embedder, store, settings.strategy)
    return RAG(embedder, store, generator, strategy=settings.strategy, k=settings.top_k,
               log_path=settings.log_path, retriever=retriever)


def create_app(rag_factory: Callable[[], RAG] = default_rag) -> FastAPI:
    app = FastAPI(title="FastAPI Docs RAG")
    state: dict[str, RAG] = {}
    lock = threading.Lock()

    def get_rag() -> RAG:  # built on first use: loading the model and DB is slow
        with lock:
            if "rag" not in state:
                try:
                    state["rag"] = rag_factory()
                except Exception as e:  # e.g. database down; not cached, so the next request retries
                    raise HTTPException(status_code=503, detail=f"service not ready: {e}") from e
        return state["rag"]

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok"}

    @app.post("/ask")
    def ask(req: AskRequest) -> dict:
        try:
            return get_rag().answer(req.question, k=req.k)
        except (MissingCredentialsError, RetrievalError) as e:
            raise HTTPException(status_code=503, detail=str(e)) from e
        except GenerationError as e:
            raise HTTPException(status_code=502, detail=str(e)) from e
        except anthropic.APIError as e:
            raise HTTPException(status_code=502, detail=f"Claude API error: {e}") from e

    @app.get("/", response_class=HTMLResponse)
    def index() -> str:
        return (STATIC / "index.html").read_text(encoding="utf-8")

    app.mount("/static", StaticFiles(directory=STATIC), name="static")
    return app


app = create_app()
