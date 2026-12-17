"""Validate data/eval/questions.jsonl, print its stats and write data/eval/review.md for human review."""

from __future__ import annotations

import json
import sys

from rag.config import settings
from rag.evalset import load_evalset, render_review, stats, validate

EVAL_DIR = settings.processed_dir.parent / "eval"


def main() -> None:
    p = settings.processed_dir
    docs = [json.loads(l) for l in open(p / "docs.jsonl", encoding="utf-8")]
    sections = [json.loads(l) for l in open(p / "sections.jsonl", encoding="utf-8")]
    items = load_evalset(EVAL_DIR / "questions.jsonl")
    errors = validate(items, docs, sections)
    print(json.dumps(stats(items, sections), indent=1))
    if errors:
        print("\n".join(errors), file=sys.stderr)
        raise SystemExit(f"{len(errors)} validation errors")
    (EVAL_DIR / "review.md").write_text(render_review(items, docs), encoding="utf-8", newline="\n")
    print(f"0 validation errors; wrote {EVAL_DIR / 'review.md'}")


if __name__ == "__main__":
    main()
