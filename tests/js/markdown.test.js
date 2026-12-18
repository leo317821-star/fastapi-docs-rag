// Tests for src/rag/static/markdown.js. Run: node --test tests/js/
const test = require("node:test");
const assert = require("node:assert/strict");
const { renderMarkdown } = require("../../src/rag/static/markdown.js");

test("escapes HTML everywhere, so model output cannot inject markup", () => {
  const out = renderMarkdown('<script>alert(1)</script> & "x" <img src=x onerror=y>');
  assert.ok(!out.includes("<script>") && !out.includes("<img"));
  assert.ok(out.includes("&lt;script&gt;") && out.includes("&amp;") && out.includes("&quot;x&quot;"));
});

test("fenced code block becomes pre/code with its language and escaped content", () => {
  const out = renderMarkdown("Before:\n\n```python\nif a < b:\n    print(**kw)\n```\n\nAfter.");
  assert.match(out, /<pre><code class="language-python">if a &lt; b:\n    print\(\*\*kw\)<\/code><\/pre>/);
  assert.match(out, /<p>Before:<\/p>/);
  assert.match(out, /<p>After\.<\/p>/);
});

test("no inline formatting inside code blocks or inline code", () => {
  const out = renderMarkdown("```\n**not bold** [1]\n```\n\nuse `**kw` and `[1]`");
  assert.ok(out.includes("**not bold** [1]"));
  assert.ok(out.includes("<code>**kw</code>") && out.includes("<code>[1]</code>"));
});

test("unclosed fence still renders as code", () => {
  assert.match(renderMarkdown("```js\nlet x = 1;"), /<pre><code class="language-js">let x = 1;<\/code><\/pre>/);
});

test("bold, inline code and citations", () => {
  const out = renderMarkdown("Use **`APIRouter`** here [2][5].");
  assert.equal(out, '<p>Use <strong><code>APIRouter</code></strong> here <sup class="cite">[2]</sup><sup class="cite">[5]</sup>.</p>');
});

test("bullet and numbered lists", () => {
  assert.equal(renderMarkdown("- one\n- **two**"), "<ul><li>one</li><li><strong>two</strong></li></ul>");
  assert.equal(renderMarkdown("1. first\n2. second"), "<ol><li>first</li><li>second</li></ol>");
});

test("lines inside a paragraph keep their breaks", () => {
  assert.equal(renderMarkdown("line one\nline two"), "<p>line one<br>line two</p>");
});

test("headings", () => {
  assert.equal(renderMarkdown("## Setup"), "<h3>Setup</h3>");
});

test("empty input", () => {
  assert.equal(renderMarkdown(""), "");
});

test("list items separated by blank lines stay in one list", () => {
  assert.equal(renderMarkdown("1. first\n\n2. second\n\n3. third"),
               "<ol><li>first</li><li>second</li><li>third</li></ol>");
  assert.equal(renderMarkdown("- a\n\n- b\n\nAfter."), "<ul><li>a</li><li>b</li></ul><p>After.</p>");
});

test("a numbered list resumed after a code block keeps its number", () => {
  assert.equal(renderMarkdown("1. one\n\n```\nx\n```\n\n2. two"),
               '<ol><li>one</li></ol><pre><code>x</code></pre><ol start="2"><li>two</li></ol>');
});
