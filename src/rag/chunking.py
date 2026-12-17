"""Split corpus documents into chunks with exact character offsets and section anchors.

Strategy "fixed-<size>": sliding windows of `size` embedding-model tokens with
`overlap` tokens shared between consecutive windows. Boundaries are token
boundaries (from the tokenizer's character offsets), so multibyte characters
are never split, and `content == doc.text[char_start:char_end]` always holds.
"""

from __future__ import annotations

from bisect import bisect_left
from dataclasses import dataclass, field

from tokenizers import Tokenizer

MIN_ANCHOR_SHARE = 0.20  # a section must own >= 20% of a chunk's characters to be an anchor


@dataclass(frozen=True)
class Chunk:
    doc_id: str
    chunk_index: int
    char_start: int
    char_end: int
    token_start: int
    token_end: int
    title: str
    url: str
    content: str
    anchors: list[str] = field(default_factory=list)

    @property
    def embed_text(self) -> str:
        """What gets embedded: the page title gives each chunk its context."""
        return f"{self.title}\n\n{self.content}"


def _own_ranges(sections: list[dict]) -> list[tuple[str, int, int]]:
    """Each section's own text: from its heading to its first child's heading."""
    secs = sorted(sections, key=lambda s: (s["char_start"], s["level"]))
    owned = []
    for i, s in enumerate(secs):
        end = s["char_end"]
        for nxt in secs[i + 1:]:
            if nxt["char_start"] >= s["char_end"]:
                break
            if nxt["level"] > s["level"]:  # first child starts inside this section
                end = nxt["char_start"]
                break
        owned.append((s["anchor"], s["char_start"], end))
    return owned


def _anchors_for(start: int, end: int, owned: list[tuple[str, int, int]]) -> list[str]:
    length = max(end - start, 1)
    overlaps = [(a, min(end, e) - max(start, s)) for a, s, e in owned]
    overlaps = [(a, o) for a, o in overlaps if o > 0]
    kept = [a for a, o in overlaps if o / length >= MIN_ANCHOR_SHARE]
    if not kept and overlaps:
        kept = [max(overlaps, key=lambda x: x[1])[0]]
    return kept


def chunk_doc(doc: dict, sections: list[dict], tok: Tokenizer, size: int, overlap: int) -> list[Chunk]:
    if not 0 <= overlap < size:
        raise ValueError(f"overlap must be in [0, size): got size={size}, overlap={overlap}")
    text = doc["text"]
    offsets = tok.encode(text, add_special_tokens=False).offsets
    n = len(offsets)
    owned = _own_ranges([s for s in sections if s["doc_id"] == doc["doc_id"]])

    chunks = []
    step = size - overlap
    start_tok = 0
    while True:
        end_tok = min(start_tok + size, n)
        char_start = 0 if start_tok == 0 else offsets[start_tok][0]
        # extend to the next token's start so trailing whitespace is kept; last chunk runs to the end
        char_end = len(text) if end_tok >= n else offsets[end_tok][0]
        chunks.append(Chunk(
            doc_id=doc["doc_id"], chunk_index=len(chunks),
            char_start=char_start, char_end=char_end,
            token_start=start_tok, token_end=end_tok,
            title=doc["title"], url=doc["url"],
            content=text[char_start:char_end],
            anchors=_anchors_for(char_start, char_end, owned),
        ))
        if end_tok >= n:
            break
        start_tok += step
    return chunks


def chunk_doc_sections(doc: dict, sections: list[dict], tok: Tokenizer, size: int,
                       overlap: int) -> list[Chunk]:
    """Pack consecutive sections (own text, heading to first sub-heading) into chunks of
    at most `size` tokens, breaking only at section boundaries. A section longer than
    `size` gets its own sliding windows of `size` tokens with `overlap`."""
    if not 0 <= overlap < size:
        raise ValueError(f"overlap must be in [0, size): got size={size}, overlap={overlap}")
    text = doc["text"]
    offsets = tok.encode(text, add_special_tokens=False).offsets
    n = len(offsets)
    owned = _own_ranges([s for s in sections if s["doc_id"] == doc["doc_id"]])
    bounds = sorted({0, len(text)} | {s for _, s, _ in owned if 0 < s < len(text)})
    tok_starts = [o[0] for o in offsets]

    def tok_at(char: int) -> int:  # index of the first token starting at or after char
        return bisect_left(tok_starts, char)

    def char_at(t: int) -> int:
        return len(text) if t >= n else offsets[t][0]

    spans: list[tuple[int, int, int, int]] = []  # (char_start, char_end, tok_start, tok_end)
    pack: list[int] | None = None  # [char_start, char_end, tok_start, tok_end]
    for cs, ce in zip(bounds, bounds[1:]):
        ts, te = tok_at(cs), tok_at(ce) if ce < len(text) else n
        if te - ts > size:  # long section: flush the pack, then window the section
            if pack:
                spans.append(tuple(pack))
                pack = None
            start = ts
            while True:
                end = min(start + size, te)
                spans.append((cs if start == ts else char_at(start), ce if end >= te else char_at(end),
                              start, end))
                if end >= te:
                    break
                start += size - overlap
        elif pack and te - pack[2] <= size:
            pack[1], pack[3] = ce, te
        else:
            if pack:
                spans.append(tuple(pack))
            pack = [cs, ce, ts, te]
    if pack:
        spans.append(tuple(pack))

    return [Chunk(doc_id=doc["doc_id"], chunk_index=i, char_start=cs, char_end=ce,
                  token_start=ts, token_end=te, title=doc["title"], url=doc["url"],
                  content=text[cs:ce], anchors=_anchors_for(cs, ce, owned))
            for i, (cs, ce, ts, te) in enumerate(spans)]


CHUNKERS = {"fixed": chunk_doc, "section": chunk_doc_sections}


def chunk_corpus(docs: list[dict], sections: list[dict], tok: Tokenizer,
                 size: int, overlap: int, kind: str = "fixed") -> list[Chunk]:
    chunker = CHUNKERS[kind]
    by_doc: dict[str, list[dict]] = {}
    for s in sections:
        by_doc.setdefault(s["doc_id"], []).append(s)
    out: list[Chunk] = []
    for d in docs:
        out.extend(chunker(d, by_doc.get(d["doc_id"], []), tok, size, overlap))
    return out


STRATEGIES = {
    "fixed-384": {"kind": "fixed", "size": 384, "overlap": 64},
    "fixed-256": {"kind": "fixed", "size": 256, "overlap": 48},
    "section-384": {"kind": "section", "size": 384, "overlap": 64},
}
