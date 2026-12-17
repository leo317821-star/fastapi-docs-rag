"""Unit tests for scripts/build_corpus.py on small synthetic pages (no network)."""

from __future__ import annotations

import textwrap
from pathlib import Path

import pytest

import build_corpus as bc
import download_corpus as dc


@pytest.fixture
def raw(tmp_path, monkeypatch):
    """A fake data/raw tree; build_corpus reads its paths from module globals."""
    docs = tmp_path / "docs" / "en" / "docs"
    (docs / "tutorial").mkdir(parents=True)
    src = tmp_path / "docs_src" / "demo"
    src.mkdir(parents=True)
    (src / "tutorial001.py").write_text(
        "line1\nline2\nline3\nline4\nline5\n", encoding="utf-8")
    monkeypatch.setattr(bc, "RAW", tmp_path)
    monkeypatch.setattr(bc, "DOCS_DIR", docs)
    return docs


def page(raw: Path, body: str) -> tuple[str, list[dict]]:
    path = raw / "tutorial" / "page.md"
    path.write_text(textwrap.dedent(body).lstrip("\n"), encoding="utf-8")
    return bc.process_page(path)


# ------------------------------------------------------------------ includes --

def test_include_with_line_ranges_keeps_only_those_lines(raw):
    text, _ = page(raw, """
        # Title { #title }

        {* ../../docs_src/demo/tutorial001.py ln[1:2,5] hl[1] *}
        """)
    assert "```python\nline1\nline2\n# ...\nline5\n```" in text
    assert "line3" not in text and "line4" not in text


def test_include_without_options_inserts_whole_file(raw):
    text, _ = page(raw, """
        # Title { #title }

        {* ../../docs_src/demo/tutorial001.py *}
        """)
    assert "line1\nline2\nline3\nline4\nline5\n```" in text


def test_include_title_option_adds_file_label(raw):
    text, _ = page(raw, """
        # Title { #title }

        {* ../../docs_src/demo/tutorial001.py title["app/main.py"] *}
        """)
    assert "File `app/main.py`:" in text


def test_bang_include_inside_fence_inserts_file(raw):
    text, _ = page(raw, """
        # Title { #title }

        ```python
        {!> ../../docs_src/demo/tutorial001.py!}
        ```
        """)
    assert "line5" in text and "{!" not in text


def test_missing_include_file_is_fatal(raw):
    with pytest.raises(bc.CorpusError, match="not found"):
        page(raw, """
            # Title { #title }

            {* ../../docs_src/demo/nope.py *}
            """)


def test_ln_range_outside_file_is_fatal(raw):
    with pytest.raises(bc.CorpusError, match="out of range"):
        page(raw, """
            # Title { #title }

            {* ../../docs_src/demo/tutorial001.py ln[4:9] *}
            """)


def test_unknown_include_syntax_outside_fence_is_fatal(raw):
    with pytest.raises(bc.CorpusError):
        page(raw, """
            # Title { #title }

            {!../../docs_src/demo/tutorial001.py!}
            """)


def test_dict_unpacking_in_code_is_not_an_include(raw):
    text, _ = page(raw, """
        # Title { #title }

        ```python
        new = {**old, "k": 1}
        ```
        """)
    assert 'new = {**old, "k": 1}' in text


# --------------------------------------------------------- blocks and HTML --

def test_admonition_becomes_labelled_text(raw):
    text, _ = page(raw, """
        # Title { #title }

        /// tip

        Use it.

        ///

        /// note | Technical Details

        Inside.

        ///
        """)
    assert "**Tip:**\n\nUse it." in text
    assert "**Note: Technical Details**\n\nInside." in text
    assert "///" not in text


def test_unknown_admonition_type_is_fatal(raw):
    with pytest.raises(bc.CorpusError, match="unknown admonition"):
        page(raw, """
            # Title { #title }

            /// foo

            x

            ///
            """)


def test_tab_becomes_labelled_text(raw):
    text, _ = page(raw, """
        # Title { #title }

        //// tab | Windows PowerShell

        Run it.

        ////
        """)
    assert "**Windows PowerShell:**\n\nRun it." in text
    assert "////" not in text


def test_unclosed_block_is_fatal(raw):
    with pytest.raises(bc.CorpusError, match="unclosed"):
        page(raw, """
            # Title { #title }

            /// tip

            never closed
            """)


def test_unclosed_fence_is_fatal(raw):
    with pytest.raises(bc.CorpusError, match="unclosed code fence"):
        page(raw, """
            # Title { #title }

            ```python
            x = 1
            """)


def test_termy_console_output_is_stripped_of_html(raw):
    text, _ = page(raw, """
        # Title { #title }

        <div class="termy">

        ```console
        $ <font color="#4E9A06">fastapi</font> dev &amp; more
        ```

        </div>
        """)
    assert "$ fastapi dev & more" in text
    assert "<font" not in text and "<div" not in text


def test_html_inside_non_console_code_is_kept(raw):
    text, _ = page(raw, """
        # Title { #title }

        ```html
        <h2>Your ID: <span id="ws-id"></span></h2>
        ```
        """)
    assert '<h2>Your ID: <span id="ws-id"></span></h2>' in text


def test_abbr_and_dfn_keep_their_explanation(raw):
    text, _ = page(raw, """
        # Title { #title }

        A <abbr title="Application Programming Interface">API</abbr> and a <dfn title="an HTTP GET method"><code>get</code> operation</dfn>.
        """)
    assert "API (Application Programming Interface)" in text
    assert "`get` operation (an HTTP GET method)" in text


def test_images_are_removed(raw):
    text, _ = page(raw, """
        # Title { #title }

        Look: <img src="/img/x.png">
        """)
    assert "<img" not in text and "Look:" in text


def test_yaml_front_matter_is_removed(raw):
    text, sections = page(raw, """
        ---
        render_macros: false
        ---

        # Title { #title }

        Body.
        """)
    assert text.startswith("# Title\n")
    assert "render_macros" not in text
    assert sections[0]["char_start"] == 0


def test_style_and_script_blocks_are_removed(raw):
    text, _ = page(raw, """
        # Title { #title }

        <style>
        .md-content h1 { display: none; }
        </style>

        <script>
        alert(1);
        </script>

        Body.
        """)
    assert "display: none" not in text and "alert" not in text
    assert "Body." in text


# ------------------------------------------------------ headings, sections --

def test_heading_ids_become_anchors_with_correct_offsets(raw):
    text, sections = page(raw, """
        # First Steps { #first-steps }

        Intro.

        ## Step one { #step-one }

        Body one.

        ### Detail { #detail }

        Deep.

        ## Step two { #step-two }

        Body two.
        """)
    assert [s["anchor"] for s in sections] == ["first-steps", "step-one", "detail", "step-two"]
    for s in sections:
        chunk = text[s["char_start"]:s["char_end"]]
        assert chunk.startswith("#" * s["level"] + " " + s["heading"])
    by = {s["anchor"]: s for s in sections}
    # a section ends where the next section of the same or higher level starts
    assert "Deep." in text[by["step-one"]["char_start"]:by["step-one"]["char_end"]]
    assert "Body two." not in text[by["step-one"]["char_start"]:by["step-one"]["char_end"]]
    assert by["first-steps"]["char_end"] == len(text)
    assert by["detail"]["heading_path"] == ["First Steps", "Step one", "Detail"]
    assert "{ #" not in text


def test_hash_lines_inside_code_are_not_headings(raw):
    _, sections = page(raw, """
        # Title { #title }

        ```dockerfile
        # This is a comment, not a heading
        ```
        """)
    assert [s["anchor"] for s in sections] == ["title"]


def test_duplicate_anchor_is_fatal(raw):
    with pytest.raises(bc.CorpusError, match="duplicate anchor"):
        page(raw, """
            # Title { #title }

            ## A { #same }

            ## B { #same }
            """)


# ------------------------------------------------------------------- urls --

@pytest.mark.parametrize("rel,url", [
    ("index.md", "https://fastapi.tiangolo.com/"),
    ("tutorial/index.md", "https://fastapi.tiangolo.com/tutorial/"),
    ("tutorial/first-steps.md", "https://fastapi.tiangolo.com/tutorial/first-steps/"),
])
def test_doc_url(rel, url):
    assert bc.doc_url(rel) == url


# --------------------------------------------------------- download safety --

def test_safe_relpath_strips_top_folder_and_filters():
    assert str(dc.safe_relpath("fastapi-0.168.1/docs_src/a/b.py")) == "docs_src/a/b.py"
    assert dc.safe_relpath("fastapi-0.168.1/tests/test_x.py") is None


def test_safe_relpath_rejects_traversal():
    with pytest.raises(ValueError):
        dc.safe_relpath("fastapi-0.168.1/docs_src/../../etc/passwd")
