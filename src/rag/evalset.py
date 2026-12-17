"""Evaluation set: load, validate against the frozen corpus, and summarize.

Each item cites gold sections as (doc_id, anchor) and quotes literal evidence from them,
so every answerable question is provably answerable from docs.jsonl.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

from rag.generate import IDK

CATEGORIES = ("factual", "how-to", "multi-section", "vague", "unanswerable")
DIFFICULTIES = ("easy", "medium", "hard")
STATUSES = ("draft", "approved")
REQUIRED = ("id", "question", "expected_answer", "key_facts", "gold", "evidence",
            "category", "difficulty", "status")
ID_RE = re.compile(r"q\d{3}")
COPY_NGRAM = 8
STOPWORDS = frozenset(
    "a an the to of in on for and or with by is are be can do does how what when which why "
    "i my you your it its this that from as at use using".split())


def load_evalset(path: str | Path) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def _words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9_]+", text.lower())


def _content_words(text: str) -> set[str]:
    return {w for w in _words(text) if w not in STOPWORDS}


def _ngrams(words: list[str], n: int) -> set[tuple[str, ...]]:
    return {tuple(words[i:i + n]) for i in range(len(words) - n + 1)}


def _section_index(docs: list[dict], sections: list[dict]) -> dict[tuple[str, str], str]:
    text = {d["doc_id"]: d["text"] for d in docs}
    return {(s["doc_id"], s["anchor"]): text[s["doc_id"]][s["char_start"]:s["char_end"]]
            for s in sections if s["doc_id"] in text}


def validate(items: list[dict], docs: list[dict], sections: list[dict]) -> list[str]:
    """Return human-readable errors; an empty list means the set is valid."""
    index = _section_index(docs, sections)
    errors: list[str] = []
    seen: set[str] = set()
    for n, it in enumerate(items):
        qid = it.get("id", f"#{n}")
        err = lambda msg: errors.append(f"{qid}: {msg}")  # noqa: E731

        missing = [k for k in REQUIRED if k not in it]
        if missing:
            err(f"missing fields {missing}")
            continue
        if not isinstance(qid, str) or not ID_RE.fullmatch(qid):
            err("id must look like q001")
        if qid in seen:
            err("duplicate id")
        seen.add(qid)
        if not str(it["question"]).strip():
            err("empty question")
        for field, allowed in (("category", CATEGORIES), ("difficulty", DIFFICULTIES), ("status", STATUSES)):
            if it[field] not in allowed:
                err(f"{field} must be one of {allowed}, got {it[field]!r}")

        gold_texts = []
        for g in it["gold"]:
            key = (g.get("doc_id"), g.get("anchor"))
            if key not in index:
                err(f"unknown gold section {key[0]}#{key[1]}")
            else:
                gold_texts.append(index[key])

        if it["category"] == "unanswerable":
            if it["gold"] or it["evidence"]:
                err("unanswerable items must have no gold and no evidence")
            if it["expected_answer"] != IDK:
                err(f"unanswerable expected_answer must be IDK ({IDK!r})")
            continue

        for field in ("gold", "key_facts", "evidence"):
            if not it[field]:
                err(f"answerable item needs at least one {field}")
        for ev in it["evidence"]:
            if not any(ev in t for t in gold_texts):
                err(f"evidence not found in any gold section: {ev[:60]!r}")
        q_ngrams = _ngrams(_words(it["question"]), COPY_NGRAM)
        if q_ngrams and any(q_ngrams & _ngrams(_words(t), COPY_NGRAM) for t in gold_texts):
            err(f"question copies {COPY_NGRAM}+ consecutive words from its gold section")
    return errors


def _area(doc_id: str) -> str:
    return doc_id.split("/", 1)[0] if "/" in doc_id else "general"


def stats(items: list[dict], sections: list[dict]) -> dict:
    headings = {(s["doc_id"], s["anchor"]): s["heading"] for s in sections}
    overlaps = []
    areas: Counter = Counter()
    for it in items:
        if not it["gold"]:
            continue
        areas[_area(it["gold"][0]["doc_id"])] += 1
        q = _content_words(it["question"])
        best = 0.0
        for g in it["gold"]:
            h = _content_words(headings.get((g["doc_id"], g["anchor"]), ""))
            if h:
                best = max(best, len(q & h) / len(h))
        overlaps.append(best)
    return {
        "total": len(items),
        "by_category": dict(Counter(it["category"] for it in items)),
        "by_difficulty": dict(Counter(it["difficulty"] for it in items)),
        "by_area": dict(areas),
        "by_status": dict(Counter(it["status"] for it in items)),
        "mean_heading_overlap": round(sum(overlaps) / len(overlaps), 3) if overlaps else 0.0,
    }


def render_review(items: list[dict], docs: list[dict]) -> str:
    """Markdown for a human reviewer: each question with its answer, facts, evidence and gold links."""
    urls = {d["doc_id"]: d["url"] for d in docs}
    out = ["# Evaluation set review", "",
           "For each question, check that it is natural, that the expected answer is right and complete "
           "according to the linked sections, and that the gold sections are the right ones. "
           "Reply with the ids to change or drop.", ""]
    for it in items:
        out += [f"### {it['id']} · {it['category']} · {it['difficulty']}", "",
                f"**Q:** {it['question']}", "", f"**Expected:** {it['expected_answer']}", ""]
        if it["key_facts"]:
            out += ["**Key facts:**"] + [f"- {f}" for f in it["key_facts"]] + [""]
        if it["gold"]:
            out += ["**Gold:** " + ", ".join(
                f"[{g['doc_id']}#{g['anchor']}]({urls.get(g['doc_id'], '')}#{g['anchor']})" for g in it["gold"]), ""]
        out += [f"> {ev}" for ev in it["evidence"]] + ([""] if it["evidence"] else [])
        if it["notes"]:
            out += [f"*Notes:* {it['notes']}", ""]
    return "\n".join(out)
