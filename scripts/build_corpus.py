"""Clean the raw FastAPI docs into a frozen, citable corpus.

Usage: python scripts/build_corpus.py
Input : data/raw/docs/en/docs/**/*.md, data/raw/docs_src/**
Output: data/processed/docs.jsonl     {doc_id, title, path, url, text}
        data/processed/sections.jsonl {doc_id, anchor, heading, heading_path, level, char_start, char_end}

Any syntax the script does not explicitly handle is a fatal error, so the corpus
never silently loses content. docs.jsonl is frozen after step 1: the evaluation
set refers to sources as "doc_id#anchor".
"""

from __future__ import annotations

import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
DOCS_DIR = RAW / "docs" / "en" / "docs"
OUT_DIR = ROOT / "data" / "processed"
BASE_URL = "https://fastapi.tiangolo.com/"

# Pages with no value for Q&A about using FastAPI (meta, community, changelog,
# banners, and the API reference, which mkdocstrings generates from docstrings).
EXCLUDE_EXACT = {
    "_llm-test.md", "agent-banner.md", "translation-banner.md", "contributing.md",
    "management.md", "newsletter.md", "external-links.md", "fastapi-people.md",
    "help-fastapi.md", "release-notes.md", "translations.md",
    "about/index.md", "learn/index.md", "resources/index.md",
}
EXCLUDE_PREFIXES = ("reference/",)

ADMONITION_TYPES = {"tip", "note", "warning", "danger", "info", "check", "details", "question"}

FENCE_RE = re.compile(r"^(\s*)(`{3,}|~{3,})(.*)$")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*(?:\{\s*#([\w-]+)\s*\})?\s*$")
INCLUDE_STAR_RE = re.compile(r"^(\s*)\{\*\s*(\S+)((?:\s+(?:hl|ln|title)\[[^\]]*\])*)\s*\*\}\s*$")
INCLUDE_BANG_RE = re.compile(r"^(\s*)\{!>?\s*(\S+?)\s*!\}\s*$")
ADMONITION_OPEN_RE = re.compile(r"^(\s*)///\s*(\w+)(?:\s*\|\s*(.*))?\s*$")
TAB_OPEN_RE = re.compile(r"^(\s*)////\s*tab\s*\|\s*(.*?)\s*$")
CLOSE_RE = re.compile(r"^\s*(////?)\s*$")
LN_RE = re.compile(r"ln\[([^\]]*)\]")
SUSPECT_INCLUDE_RE = re.compile(r"\{\*\s*\S*(?:docs_src|fastapi)/|\{!")


class CorpusError(Exception):
    pass


# ---------------------------------------------------------------- includes ---

def resolve_src(ref: str, where: str) -> Path:
    """'../../docs_src/x/y.py' -> data/raw/docs_src/x/y.py (must exist).

    Includes are rooted at docs_src/ (examples) or fastapi/ (library source)."""
    m = re.search(r"(?:^|/)((?:docs_src|fastapi)/.+)$", ref)
    if not m or ".." in Path(m.group(1)).parts:
        raise CorpusError(f"{where}: include outside docs_src/ or fastapi/: {ref}")
    path = RAW / m.group(1)
    if not path.is_file():
        raise CorpusError(f"{where}: included file not found: {ref}")
    return path


def parse_ranges(spec: str, n_lines: int, where: str) -> list[tuple[int, int]]:
    """'1:2,12:16,29' -> [(1,2),(12,16),(29,29)], 1-based inclusive."""
    ranges = []
    for part in spec.split(","):
        part = part.strip()
        m = re.fullmatch(r"(\d+)(?::(\d+))?", part)
        if not m:
            raise CorpusError(f"{where}: bad ln[] spec: {spec}")
        a = int(m.group(1))
        b = int(m.group(2) or a)
        if not (1 <= a <= b <= n_lines):
            raise CorpusError(f"{where}: ln[{part}] out of range (file has {n_lines} lines)")
        ranges.append((a, b))
    return ranges


def render_star_include(indent: str, ref: str, opts: str, where: str) -> list[str]:
    path = resolve_src(ref, where)
    lines = path.read_text(encoding="utf-8").rstrip("\n").split("\n")
    ln = LN_RE.search(opts)
    if ln:
        chunks = [lines[a - 1:b] for a, b in parse_ranges(ln.group(1), len(lines), where)]
        body: list[str] = []
        for i, chunk in enumerate(chunks):
            if i:
                body.append("# ...")
            body.extend(chunk)
    else:
        body = lines
    lang = {"py": "python", "js": "javascript", "html": "html", "css": "css"}.get(
        path.suffix.lstrip("."), "")
    head = []
    title = re.search(r'title\["([^"]*)"\]', opts)
    if title:  # the docs show the file name above the snippet; keep it as text
        head = [f"{indent}File `{title.group(1)}`:", ""]
    return head + [f"{indent}```{lang}"] + [f"{indent}{l}" if l else "" for l in body] + [f"{indent}```"]


# -------------------------------------------------------------------- HTML ---

def clean_inline_html(line: str) -> str:
    """HTML outside code: keep the readable text, drop presentation."""
    line = re.sub(r"<img\b[^>]*>", "", line)
    # <abbr title="T">X</abbr> / <dfn title="T">X</dfn> -> "X (T)": the title is useful context
    line = re.sub(r'<(abbr|dfn)\s+title="([^"]*)"\s*>(.*?)</\1>',
                  lambda m: f"{m.group(3)} ({m.group(2)})", line)
    line = re.sub(r"<code>(.*?)</code>", r"`\1`", line)
    line = re.sub(r"<(strong|b)>(.*?)</\1>", r"**\2**", line)
    line = re.sub(r"<(em|i)>(.*?)</\1>", r"*\2*", line)
    line = re.sub(r"<kbd>(.*?)</kbd>", r"`\1`", line)
    line = re.sub(r'<a\s+[^>]*href="([^"]*)"[^>]*>(.*?)</a>', r"[\2](\1)", line)
    line = re.sub(r"</?(td|th)\b[^>]*>", " | ", line)
    line = re.sub(r"<br\s*/?>|</?(tr|p|summary|details|table|thead|tbody|blockquote)\b[^>]*>", " ", line)
    line = re.sub(r"</?[a-zA-Z][^>]*>", "", line)  # anything left (div, span, font, u, small...)
    return html.unescape(line)


def clean_console_line(line: str) -> str:
    """Terminal output inside 'termy' blocks is colored with <font>/<span>/<u>/<b>."""
    return html.unescape(re.sub(r"</?[a-zA-Z][^>]*>", "", line))


# ---------------------------------------------------------------- headings ---

def slugify(text: str) -> str:
    s = re.sub(r"[^\w\s-]", "", text.lower())
    return re.sub(r"[\s_]+", "-", s).strip("-")


def heading_text(raw: str) -> str:
    return clean_inline_html(raw).strip()


# ---------------------------------------------------------------- page -------

def process_page(md_path: Path) -> tuple[str, list[dict]]:
    rel = md_path.relative_to(DOCS_DIR).as_posix()
    src_lines = md_path.read_text(encoding="utf-8").split("\n")
    out: list[str] = []
    headings: list[tuple[int, str, str, int]] = []  # (level, text, anchor, out_line_index)
    fence: str | None = None          # current fence marker, e.g. "```"
    fence_is_console = False
    stack: list[str] = []             # open "///" / "////" blocks
    in_termy = False
    skip_until: str | None = None     # closing tag of a <style>/<script> block being dropped

    # YAML front matter (mkdocs page options): blank it out, keeping line numbers
    if src_lines and src_lines[0].strip() == "---":
        try:
            end = src_lines.index("---", 1)
        except ValueError:
            raise CorpusError(f"{rel}: unclosed front matter") from None
        src_lines[: end + 1] = [""] * (end + 1)

    for lineno, line in enumerate(src_lines, 1):
        where = f"{rel}:{lineno}"

        # ---- <style>/<script> blocks outside code carry no content: drop them
        if skip_until is not None:
            if skip_until in line:
                skip_until = None
            continue
        if fence is None:
            m = re.match(r"^\s*<(style|script)\b", line)
            if m:
                if f"</{m.group(1)}>" not in line:
                    skip_until = f"</{m.group(1)}>"
                continue

        # ---- inside a code fence: copy as-is (except includes / console HTML)
        if fence is not None:
            m = FENCE_RE.match(line)
            if m and m.group(2).startswith(fence) and not m.group(3).strip():
                fence = None
                out.append(line)
                continue
            mb = INCLUDE_BANG_RE.match(line)
            if mb:
                body = resolve_src(mb.group(2), where).read_text(encoding="utf-8").rstrip("\n")
                out.extend(f"{mb.group(1)}{l}" if l else "" for l in body.split("\n"))
                continue
            if SUSPECT_INCLUDE_RE.search(line):
                raise CorpusError(f"{where}: unhandled include inside code: {line.strip()}")
            out.append(clean_console_line(line) if fence_is_console else line)
            continue

        m = FENCE_RE.match(line)
        if m:
            fence = m.group(2)
            info = m.group(3).strip()
            fence_is_console = in_termy or info.split(" ")[0].lower() in {"console", "bash", "shell"}
            # drop mkdocs-only attributes such as hl_lines="4 7"
            info = re.sub(r'\s*hl_lines="[^"]*"', "", info)
            out.append(f"{m.group(1)}{m.group(2)}{info}")
            continue

        # ---- includes outside fences
        m = INCLUDE_STAR_RE.match(line)
        if m:
            out.extend(render_star_include(m.group(1), m.group(2), m.group(3), where))
            continue
        if SUSPECT_INCLUDE_RE.search(line):
            raise CorpusError(f"{where}: unrecognized include syntax: {line.strip()}")

        # ---- mkdocstrings (only in excluded reference pages; fail if seen elsewhere)
        if line.startswith("::: "):
            raise CorpusError(f"{where}: mkdocstrings directive in a non-excluded page")

        # ---- tabs / admonitions
        m = TAB_OPEN_RE.match(line)
        if m:
            stack.append("////")
            out.append(f"{m.group(1)}**{heading_text(m.group(2))}:**")
            continue
        m = CLOSE_RE.match(line)
        if m:
            if not stack or stack[-1] != m.group(1):
                raise CorpusError(f"{where}: unbalanced '{m.group(1)}' (open: {stack})")
            stack.pop()
            continue
        m = ADMONITION_OPEN_RE.match(line)
        if m and line.strip().startswith("///") and not line.strip().startswith("////"):
            kind = m.group(2).lower()
            if kind not in ADMONITION_TYPES:
                raise CorpusError(f"{where}: unknown admonition type: {kind}")
            title = heading_text(m.group(3)) if m.group(3) else kind.capitalize()
            stack.append("///")
            out.append(f"{m.group(1)}**{kind.capitalize()}: {title}**" if m.group(3)
                       else f"{m.group(1)}**{title}:**")
            continue
        if line.lstrip().startswith("///"):
            raise CorpusError(f"{where}: unrecognized block syntax: {line.strip()}")

        # ---- termy wrapper
        if re.match(r'^\s*<div class="termy">\s*$', line):
            in_termy = True
            continue
        if in_termy and re.match(r"^\s*</div>\s*$", line):
            in_termy = False
            continue

        # ---- headings
        m = HEADING_RE.match(line)
        if m:
            level = len(m.group(1))
            text = heading_text(m.group(2))
            anchor = m.group(3) or slugify(text)
            headings.append((level, text, anchor, len(out)))
            out.append(f"{m.group(1)} {text}")
            continue

        out.append(clean_inline_html(line))

    if fence is not None:
        raise CorpusError(f"{rel}: unclosed code fence")
    if stack:
        raise CorpusError(f"{rel}: unclosed blocks {stack}")

    # collapse runs of blank lines
    text_lines: list[str] = []
    line_map: dict[int, int] = {}  # out index -> text_lines index
    for i, l in enumerate(out):
        l = l.rstrip()
        if not l and (not text_lines or not text_lines[-1]):
            continue  # skip leading blanks and repeated blanks
        line_map[i] = len(text_lines)
        text_lines.append(l)
    while text_lines and not text_lines[-1]:
        text_lines.pop()
    text = "\n".join(text_lines) + "\n"

    # character offset where each line of the final text starts
    offsets = []
    pos = 0
    for l in text_lines:
        offsets.append(pos)
        pos += len(l) + 1

    sections = []
    path_stack: list[tuple[int, str]] = []
    seen: set[str] = set()
    for idx, (level, htext, anchor, out_i) in enumerate(headings):
        if anchor in seen:
            raise CorpusError(f"{rel}: duplicate anchor #{anchor}")
        seen.add(anchor)
        while path_stack and path_stack[-1][0] >= level:
            path_stack.pop()
        path_stack.append((level, htext))
        start = offsets[line_map[out_i]]
        end = len(text)
        for level2, _, _, out_j in headings[idx + 1:]:
            if level2 <= level:
                end = offsets[line_map[out_j]]
                break
        sections.append({"anchor": anchor, "heading": htext,
                         "heading_path": [h for _, h in path_stack],
                         "level": level, "char_start": start, "char_end": end})
    return text, sections


def doc_url(rel: str) -> str:
    p = rel[:-3]  # strip .md
    if p == "index":
        return BASE_URL
    if p.endswith("/index"):
        p = p[: -len("/index")]
    return f"{BASE_URL}{p}/"


def main() -> None:
    if not DOCS_DIR.is_dir():
        raise SystemExit("data/raw missing: run scripts/download_corpus.py first")
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    all_md = sorted(DOCS_DIR.rglob("*.md"))
    docs, sections, excluded = [], [], []
    for md in all_md:
        rel = md.relative_to(DOCS_DIR).as_posix()
        if rel in EXCLUDE_EXACT or rel.startswith(EXCLUDE_PREFIXES):
            excluded.append(rel)
            continue
        text, secs = process_page(md)
        if not secs or secs[0]["level"] != 1:
            raise CorpusError(f"{rel}: page does not start with an H1")
        doc_id = rel[:-3]
        docs.append({"doc_id": doc_id, "title": secs[0]["heading"], "path": rel,
                     "url": doc_url(rel), "text": text})
        for s in secs:
            sections.append({"doc_id": doc_id, **s})

    with open(OUT_DIR / "docs.jsonl", "w", encoding="utf-8", newline="\n") as f:
        for d in docs:
            f.write(json.dumps(d, ensure_ascii=False) + "\n")
    with open(OUT_DIR / "sections.jsonl", "w", encoding="utf-8", newline="\n") as f:
        for s in sections:
            f.write(json.dumps(s, ensure_ascii=False) + "\n")

    print(f"{len(all_md)} pages found, {len(excluded)} excluded, {len(docs)} kept, "
          f"{len(sections)} sections")


if __name__ == "__main__":
    main()
