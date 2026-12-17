"""Chunking tests: run on the real bge tokenizer and the real frozen corpus."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from rag.chunking import Chunk, chunk_corpus, chunk_doc
from rag.tokenizer import load_tokenizer

PROCESSED = Path(__file__).resolve().parent.parent / "data" / "processed"
MAX_MODEL_TOKENS = 512


@pytest.fixture(scope="module")
def tok():
    return load_tokenizer()


@pytest.fixture(scope="module")
def corpus():
    docs = [json.loads(l) for l in open(PROCESSED / "docs.jsonl", encoding="utf-8")]
    sections = [json.loads(l) for l in open(PROCESSED / "sections.jsonl", encoding="utf-8")]
    return docs, sections


@pytest.fixture(scope="module")
def chunks(tok, corpus):
    docs, sections = corpus
    return chunk_corpus(docs, sections, tok, size=384, overlap=64)


def synthetic_doc():
    intro = "# Title\n\nIntro text.\n\n"
    a = "## Alpha\n\n" + " ".join(f"alpha{i}" for i in range(300)) + "\n\n"
    b = "### Beta\n\n" + " ".join(f"beta{i} 🚀" for i in range(300)) + "\n"
    text = intro + a + b
    s_a, s_b = len(intro), len(intro) + len(a)
    sections = [
        {"doc_id": "d", "anchor": "title", "heading": "Title", "level": 1, "char_start": 0, "char_end": len(text)},
        {"doc_id": "d", "anchor": "alpha", "heading": "Alpha", "level": 2, "char_start": s_a, "char_end": len(text)},
        {"doc_id": "d", "anchor": "beta", "heading": "Beta", "level": 3, "char_start": s_b, "char_end": len(text)},
    ]
    doc = {"doc_id": "d", "title": "Title", "url": "https://x/", "text": text}
    return doc, sections


# ------------------------------------------------------- offsets / coverage --

def test_content_is_exact_slice_of_doc_text(chunks, corpus):
    texts = {d["doc_id"]: d["text"] for d in corpus[0]}
    for c in chunks:
        assert c.content == texts[c.doc_id][c.char_start:c.char_end]


def test_chunks_cover_whole_doc_without_gaps(chunks, corpus):
    by_doc: dict[str, list[Chunk]] = {}
    for c in chunks:
        by_doc.setdefault(c.doc_id, []).append(c)
    for d in corpus[0]:
        cs = sorted(by_doc[d["doc_id"]], key=lambda c: c.chunk_index)
        assert cs[0].char_start == 0
        assert cs[-1].char_end == len(d["text"])
        for prev, nxt in zip(cs, cs[1:]):
            assert nxt.char_start <= prev.char_end, (d["doc_id"], prev.chunk_index)


def test_consecutive_chunks_overlap_by_64_tokens(tok):
    doc, sections = synthetic_doc()
    cs = chunk_doc(doc, sections, tok, size=384, overlap=64)
    assert len(cs) >= 2
    for prev, nxt in zip(cs, cs[1:]):
        assert nxt.token_start == prev.token_end - 64
        assert prev.token_end - prev.token_start == 384


def test_short_doc_is_a_single_chunk(tok):
    doc = {"doc_id": "s", "title": "Short", "url": "u", "text": "# Short\n\nTiny page.\n"}
    sections = [{"doc_id": "s", "anchor": "short", "heading": "Short", "level": 1,
                 "char_start": 0, "char_end": len(doc["text"])}]
    cs = chunk_doc(doc, sections, tok, size=384, overlap=64)
    assert len(cs) == 1 and cs[0].content == doc["text"]


# ------------------------------------------------------------- model limit --

def test_no_embedded_text_exceeds_model_limit(chunks, tok):
    worst = max(len(tok.encode(c.embed_text).ids) for c in chunks)  # includes [CLS]/[SEP]
    assert worst <= MAX_MODEL_TOKENS


def test_embedded_text_starts_with_doc_title(chunks, corpus):
    titles = {d["doc_id"]: d["title"] for d in corpus[0]}
    for c in chunks:
        assert c.embed_text.startswith(titles[c.doc_id] + "\n\n")
        assert c.embed_text.endswith(c.content)


def test_multibyte_characters_are_never_split(tok):
    doc, sections = synthetic_doc()
    for c in chunk_doc(doc, sections, tok, size=50, overlap=10):
        assert "�" not in c.content
        # boundaries fall on token boundaries: never inside "beta12" or between a char's bytes
        assert c.content.encode("utf-8").decode("utf-8") == c.content


# ----------------------------------------------------------------- anchors --

def test_anchors_point_to_deepest_section_not_h1(tok):
    doc, sections = synthetic_doc()
    cs = chunk_doc(doc, sections, tok, size=384, overlap=64)
    last = cs[-1]
    assert last.anchors == ["beta"]  # inside ### Beta only
    assert "title" not in cs[1].anchors


def test_intro_chunk_keeps_h1_anchor(tok):
    doc, sections = synthetic_doc()
    first = chunk_doc(doc, sections, tok, size=5, overlap=1)[0]  # "# Title\n\nIntro text."
    assert "## Alpha" not in first.content
    assert first.anchors == ["title"]


def test_every_chunk_has_at_least_one_anchor(chunks):
    assert all(c.anchors for c in chunks)


def test_anchors_exist_in_sections(chunks, corpus):
    known = {(s["doc_id"], s["anchor"]) for s in corpus[1]}
    for c in chunks:
        for a in c.anchors:
            assert (c.doc_id, a) in known


# ------------------------------------------------------------- determinism --

def test_chunking_is_deterministic(tok, corpus):
    docs, sections = corpus
    a = chunk_corpus(docs[:10], sections, tok, size=384, overlap=64)
    b = chunk_corpus(docs[:10], sections, tok, size=384, overlap=64)
    assert a == b


def test_invalid_overlap_rejected(tok):
    doc, sections = synthetic_doc()
    with pytest.raises(ValueError):
        chunk_doc(doc, sections, tok, size=64, overlap=64)


# ------------------------------------------------- section-aware chunking --

from rag.chunking import STRATEGIES, _own_ranges, chunk_doc_sections  # noqa: E402


@pytest.fixture(scope="module")
def section_chunks(tok, corpus):
    docs, sections = corpus
    return chunk_corpus(docs, sections, tok, **STRATEGIES["section-384"])


def small_sections_doc():
    parts = ["# Page\n\nIntro.\n\n", "## One\n\nFirst small part.\n\n", "## Two\n\nSecond small part.\n\n",
             "## Three\n\nThird small part.\n"]
    text = "".join(parts)
    starts = [sum(len(p) for p in parts[:i]) for i in range(len(parts))]
    sections = [{"doc_id": "p", "anchor": "page", "heading": "Page", "level": 1, "char_start": 0,
                 "char_end": len(text)}]
    for name, s, e in zip(["one", "two", "three"], starts[1:], starts[2:] + [len(text)]):
        sections.append({"doc_id": "p", "anchor": name, "heading": name, "level": 2,
                         "char_start": s, "char_end": e})
    return {"doc_id": "p", "title": "Page", "url": "u", "text": text}, sections


def test_strategies_registered():
    assert STRATEGIES["fixed-384"] == {"kind": "fixed", "size": 384, "overlap": 64}
    assert STRATEGIES["fixed-256"] == {"kind": "fixed", "size": 256, "overlap": 48}
    assert STRATEGIES["section-384"] == {"kind": "section", "size": 384, "overlap": 64}


def test_small_sections_are_packed_into_one_chunk(tok):
    doc, sections = small_sections_doc()
    cs = chunk_doc_sections(doc, sections, tok, size=384, overlap=64)
    assert len(cs) == 1 and cs[0].content == doc["text"]
    assert set(cs[0].anchors) <= {"page", "one", "two", "three"}


def test_packing_breaks_only_at_section_boundaries(tok):
    doc, sections = small_sections_doc()
    cs = chunk_doc_sections(doc, sections, tok, size=12, overlap=2)
    starts = {s["char_start"] for s in sections}
    assert len(cs) > 1
    for c in cs:
        assert c.char_start in starts
    for prev, nxt in zip(cs, cs[1:]):
        assert nxt.char_start == prev.char_end  # packs tile the doc, no overlap


def test_long_section_is_windowed_with_overlap(tok):
    doc, sections = synthetic_doc()  # Alpha and Beta are ~600 tokens each
    cs = chunk_doc_sections(doc, sections, tok, size=384, overlap=64)
    for c in cs:
        assert c.token_end - c.token_start <= 384
    alpha = [c for c in cs if "alpha150" in c.content]
    assert alpha and all("beta" not in c.content for c in alpha)  # never mixed with Beta


def test_section_chunks_are_exact_slices_and_cover_doc(section_chunks, corpus):
    texts = {d["doc_id"]: d["text"] for d in corpus[0]}
    by_doc: dict[str, list[Chunk]] = {}
    for c in section_chunks:
        assert c.content == texts[c.doc_id][c.char_start:c.char_end]
        by_doc.setdefault(c.doc_id, []).append(c)
    for d in corpus[0]:
        cs = sorted(by_doc[d["doc_id"]], key=lambda c: c.chunk_index)
        assert cs[0].char_start == 0 and cs[-1].char_end == len(d["text"])
        for prev, nxt in zip(cs, cs[1:]):
            assert nxt.char_start <= prev.char_end


def test_short_sections_are_never_split(section_chunks, corpus, tok):
    docs, sections = corpus
    by_doc: dict[str, list[Chunk]] = {}
    for c in section_chunks:
        by_doc.setdefault(c.doc_id, []).append(c)
    texts = {d["doc_id"]: d["text"] for d in docs}
    secs_by_doc: dict[str, list[dict]] = {}
    for s in sections:
        secs_by_doc.setdefault(s["doc_id"], []).append(s)
    for doc_id, secs in secs_by_doc.items():
        for anchor, s, e in _own_ranges(secs):
            offsets = tok.encode(texts[doc_id], add_special_tokens=False).offsets
            n_tok = sum(1 for o in offsets if s <= o[0] < e)  # tokens as the chunker counts them
            if n_tok > STRATEGIES["section-384"]["size"]:
                continue  # long sections may be windowed
            assert any(c.char_start <= s and e <= c.char_end for c in by_doc[doc_id]), (doc_id, anchor)


@pytest.mark.parametrize("name", ["fixed-256", "section-384"])
def test_new_strategies_fit_model_limit(name, tok, corpus):
    docs, sections = corpus
    cs = chunk_corpus(docs, sections, tok, **STRATEGIES[name])
    assert max(len(tok.encode(c.embed_text).ids) for c in cs) <= MAX_MODEL_TOKENS
    assert all(c.anchors for c in cs)
