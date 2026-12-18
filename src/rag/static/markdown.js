// Minimal, dependency-free Markdown for model answers: fenced code, inline code,
// bold, lists, headings, paragraphs and [n] citations. Every character of the input
// is HTML-escaped before any markup is added, so the output can't carry injected HTML.
(function (root) {
  const esc = (s) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
                      .replace(/"/g, "&quot;").replace(/'/g, "&#39;");

  function inline(text) {
    // split out inline code first so nothing inside it is formatted
    return text.split(/(`[^`\n]+`)/).map((part, i) => {
      if (i % 2) return "<code>" + esc(part.slice(1, -1)) + "</code>";
      return esc(part)
        .replace(/\*\*([^*\n]+?)\*\*/g, "<strong>$1</strong>")
        .replace(/\[(\d+)\]/g, '<sup class="cite">[$1]</sup>');
    }).join("")
      // bold that wraps inline code: **`x`**
      .replace(/\*\*(<code>[^<]*<\/code>)\*\*/g, "<strong>$1</strong>");
  }

  function renderMarkdown(src) {
    const lines = String(src || "").replace(/\r\n?/g, "\n").split("\n");
    const out = [];
    let para = [];
    let list = null; // { tag, items, start }
    const flushPara = () => { if (para.length) { out.push("<p>" + para.map(inline).join("<br>") + "</p>"); para = []; } };
    const flushList = () => {
      if (list) {
        const start = list.start > 1 ? ` start="${list.start}"` : "";
        out.push(`<${list.tag}${start}>` + list.items.map((t) => "<li>" + inline(t) + "</li>").join("") + `</${list.tag}>`); list = null; }
    };
    for (let i = 0; i < lines.length; i++) {
      const line = lines[i];
      const fence = line.match(/^\s*```\s*([\w+-]*)\s*$/);
      if (fence) {
        flushPara(); flushList();
        const code = [];
        for (i++; i < lines.length && !/^\s*```\s*$/.test(lines[i]); i++) code.push(lines[i]);
        const cls = fence[1] ? ` class="language-${esc(fence[1])}"` : "";
        out.push(`<pre><code${cls}>` + esc(code.join("\n")) + "</code></pre>");
        continue;
      }
      const heading = line.match(/^(#{1,6})\s+(.*)$/);
      const bullet = line.match(/^\s*[-*]\s+(.*)$/);
      const numbered = line.match(/^\s*(\d+)[.)]\s+(.*)$/);
      if (!line.trim()) {
        flushPara();
        // keep a list open across blank lines when the next text line continues it
        let j = i + 1;
        while (j < lines.length && !lines[j].trim()) j++;
        const next = lines[j] || "";
        const continues = list && (list.tag === "ul" ? /^\s*[-*]\s+/ : /^\s*\d+[.)]\s+/).test(next);
        if (!continues) flushList();
      }
      else if (heading) { flushPara(); flushList(); out.push("<h3>" + inline(heading[2]) + "</h3>"); }
      else if (bullet || numbered) {
        flushPara();
        const tag = bullet ? "ul" : "ol";
        if (list && list.tag !== tag) flushList();
        if (!list) list = { tag, items: [], start: numbered ? Number(numbered[1]) : 1 };
        list.items.push(bullet ? bullet[1] : numbered[2]);
      } else { flushList(); para.push(line); }
    }
    flushPara(); flushList();
    return out.join("");
  }

  if (typeof module !== "undefined" && module.exports) module.exports = { renderMarkdown };
  else root.renderMarkdown = renderMarkdown;
})(this);
