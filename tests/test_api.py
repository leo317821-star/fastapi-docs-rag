import pytest
from fastapi.testclient import TestClient

from conftest import FakeClaude, FakeEmbedder
from rag.api import create_app
from rag.chunking import Chunk
from rag.generate import Generator
from rag.pipeline import RAG
from rag.store import MemoryStore


def build_rag(claude: FakeClaude) -> RAG:
    emb = FakeEmbedder()
    chunks = [Chunk(f"doc{i}", 0, 0, 10, 0, 5, f"T{i}", f"https://x/{i}/", f"c{i}", [f"a{i}"]) for i in range(6)]
    store = MemoryStore()
    store.upsert_strategy("s", chunks, emb.embed_passages([c.embed_text for c in chunks]))
    return RAG(emb, store, Generator(claude, "claude-haiku-5-5", "low"), strategy="s", k=3)


@pytest.fixture
def client():
    return TestClient(create_app(lambda: build_rag(FakeClaude())))


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_ask_returns_answer_sources_cost_and_timings(client):
    r = client.post("/ask", json={"question": "What is c1?"})
    assert r.status_code == 200
    body = r.json()
    assert body["answer"] == "FastAPI uses type hints [1]."
    assert len(body["sources"]) == 3
    assert body["cost_usd"] > 0
    assert set(body["timings_ms"]) == {"retrieve", "generate", "total"}


def test_ask_accepts_k(client):
    assert len(client.post("/ask", json={"question": "q", "k": 2}).json()["sources"]) == 2


@pytest.mark.parametrize("payload", [{"question": ""}, {"question": "   "}, {}, {"question": "q", "k": 0},
                                     {"question": "q", "k": 51}])
def test_ask_rejects_invalid_input(client, payload):
    assert client.post("/ask", json=payload).status_code == 422


def test_generation_error_maps_to_502():
    c = TestClient(create_app(lambda: build_rag(FakeClaude(stop_reason="max_tokens"))))
    r = c.post("/ask", json={"question": "q"})
    assert r.status_code == 502
    assert "max_tokens" in r.json()["detail"]


def test_missing_credentials_map_to_503_with_hint():
    claude = FakeClaude()

    def no_auth(**kwargs):
        raise TypeError("Could not resolve authentication method.")

    claude.messages.create = no_auth
    r = TestClient(create_app(lambda: build_rag(claude))).post("/ask", json={"question": "q"})
    assert r.status_code == 503
    assert "ant auth login" in r.json()["detail"]


def test_index_page_is_served(client):
    r = client.get("/")
    assert r.status_code == 200
    assert "text/html" in r.headers["content-type"]
    assert "<form" in r.text and "/static/app.js" in r.text
    assert 'fetch("/ask"' in client.get("/static/app.js").text  # the page script posts questions to /ask


def test_rag_is_built_once_and_lazily():
    built = []

    def factory():
        built.append(1)
        return build_rag(FakeClaude())

    c = TestClient(create_app(factory))
    assert built == []
    c.post("/ask", json={"question": "a"})
    c.post("/ask", json={"question": "b"})
    assert built == [1]


def test_empty_index_maps_to_503():
    emb = FakeEmbedder()
    rag = RAG(emb, MemoryStore(), Generator(FakeClaude(), "claude-haiku-5-5", "low"), strategy="none")
    r = TestClient(create_app(lambda: rag)).post("/ask", json={"question": "q"})
    assert r.status_code == 503
    assert "index.py" in r.json()["detail"]


def test_startup_failure_maps_to_503_and_retries():
    calls = []

    def broken():
        calls.append(1)
        raise ConnectionError("database not reachable")

    c = TestClient(create_app(broken))
    r = c.post("/ask", json={"question": "q"})
    assert r.status_code == 503
    assert "database not reachable" in r.json()["detail"]
    c.post("/ask", json={"question": "q"})
    assert len(calls) == 2  # not cached: the next request tries again


def test_markdown_renderer_is_served_and_used(client):
    r = client.get("/static/markdown.js")
    assert r.status_code == 200 and "renderMarkdown" in r.text
    page = client.get("/").text
    assert '/static/markdown.js' in page
    assert "renderMarkdown(body.answer)" in client.get("/static/app.js").text


def test_markdown_renderer_js_tests():
    import shutil
    import subprocess
    from pathlib import Path

    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not installed")
    root = Path(__file__).resolve().parents[1]
    r = subprocess.run([node, "--test", str(root / "tests" / "js" / "markdown.test.js")],
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stdout + r.stderr


def test_security_headers_and_strict_csp(client):
    r = client.get("/")
    csp = r.headers["content-security-policy"]
    for directive in ("default-src 'self'", "script-src 'self'", "frame-ancestors 'none'", "object-src 'none'"):
        assert directive in csp
    assert "unsafe-inline" not in csp and "unsafe-eval" not in csp
    assert r.headers["x-content-type-options"] == "nosniff"
    assert r.headers["referrer-policy"] == "no-referrer"
    assert client.get("/static/markdown.js").headers["x-content-type-options"] == "nosniff"


def test_page_has_no_inline_script_or_style(client):
    import re

    page = client.get("/").text
    assert not re.search(r"<script(?![^>]*\bsrc=)[^>]*>", page)  # every script is external
    assert "<style" not in page and " style=" not in page
    assert client.get("/static/app.js").status_code == 200
    assert client.get("/static/app.css").status_code == 200


def test_page_labels_the_question_and_says_answers_are_ai_generated(client):
    page = client.get("/").text
    assert '<label for="q"' in page
    assert "generated by Claude" in page


def test_claude_client_has_a_request_timeout(monkeypatch):
    from rag.api import CLAUDE_TIMEOUT_S, claude_client

    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    c = claude_client()
    assert c.timeout == CLAUDE_TIMEOUT_S and CLAUDE_TIMEOUT_S <= 120
