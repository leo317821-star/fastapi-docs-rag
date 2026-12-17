"""Corpus statistics for the README.

Usage: python scripts/corpus_stats.py
Output: data/processed/stats.json (and a printed summary)
"""

from __future__ import annotations

import json
import re
import statistics
from pathlib import Path

import tiktoken

ROOT = Path(__file__).resolve().parent.parent
PROCESSED = ROOT / "data" / "processed"
CODE_BLOCK_RE = re.compile(r"^```.*?^```", re.S | re.M)


def main() -> None:
    enc = tiktoken.get_encoding("cl100k_base")
    docs = [json.loads(l) for l in open(PROCESSED / "docs.jsonl", encoding="utf-8")]
    sections = [json.loads(l) for l in open(PROCESSED / "sections.jsonl", encoding="utf-8")]
    version = json.loads((ROOT / "data" / "corpus_version.json").read_text(encoding="utf-8"))

    doc_tokens = [len(enc.encode(d["text"])) for d in docs]
    total_chars = sum(len(d["text"]) for d in docs)
    code_chars = sum(sum(len(b) for b in CODE_BLOCK_RE.findall(d["text"])) for d in docs)
    by_area: dict[str, int] = {}
    for d in docs:
        area = d["doc_id"].split("/")[0] if "/" in d["doc_id"] else "(top level)"
        by_area[area] = by_area.get(area, 0) + 1

    texts = {d["doc_id"]: d["text"] for d in docs}
    sec_tokens = [len(enc.encode(texts[s["doc_id"]][s["char_start"]:s["char_end"]]))
                  for s in sections if s["level"] == 2]

    stats = {
        "source": f"{version['repo']}@{version['tag']}",
        "documents": len(docs),
        "sections": len(sections),
        "tokens_total": sum(doc_tokens),
        "tokens_per_doc": {"mean": round(statistics.mean(doc_tokens)),
                           "median": round(statistics.median(doc_tokens)),
                           "min": min(doc_tokens), "max": max(doc_tokens)},
        "tokens_per_h2_section": {"mean": round(statistics.mean(sec_tokens)),
                                  "median": round(statistics.median(sec_tokens)),
                                  "max": max(sec_tokens)},
        "code_share_chars": round(code_chars / total_chars, 3),
        "documents_by_area": dict(sorted(by_area.items(), key=lambda kv: -kv[1])),
        "tokenizer": "tiktoken cl100k_base",
    }
    (PROCESSED / "stats.json").write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()
