const $ = (id) => document.getElementById(id);
$("ask").addEventListener("submit", async (e) => {
  e.preventDefault();
  const question = $("q").value.trim();
  if (!question) return;
  $("go").disabled = true; $("go").textContent = "Thinking…";
  $("answer").textContent = ""; $("answer").className = ""; $("sources").replaceChildren(); $("meta").textContent = "";
  try {
    const res = await fetch("/ask", { method: "POST", headers: { "Content-Type": "application/json" },
                                      body: JSON.stringify({ question }) });
    const raw = await res.text();
    let body = null;
    try { body = JSON.parse(raw); } catch { /* non-JSON error page */ }
    if (!res.ok || !body) {
      const detail = body && body.detail;
      throw new Error(`HTTP ${res.status}: ` + (typeof detail === "string" ? detail
                      : detail ? JSON.stringify(detail) : raw.slice(0, 200)));
    }
    $("answer").innerHTML = renderMarkdown(body.answer);  // escapes all HTML first
    for (const s of body.sources) {
      const li = document.createElement("li");
      const a = document.createElement("a");
      a.href = s.url + (s.anchors[0] ? "#" + s.anchors[0] : "");
      a.textContent = s.title + (s.anchors[0] ? " › " + s.anchors[0] : "");
      a.target = "_blank"; a.rel = "noopener";
      const sc = document.createElement("span");
      sc.className = "score"; sc.textContent = "  " + s.score.toFixed(3);
      li.append(a, sc); $("sources").append(li);
    }
    const t = body.timings_ms;
    $("meta").textContent = `${body.model} · effort ${body.effort} · ${body.usage.input_tokens} in / ${body.usage.output_tokens} out tokens · $${body.cost_usd.toFixed(5)} · ${t.total} ms (retrieve ${t.retrieve}, generate ${t.generate}) · ${body.retriever}`;
  } catch (err) {
    $("answer").textContent = "Error: " + err.message; $("answer").className = "error";
  } finally {
    $("go").disabled = false; $("go").textContent = "Ask";
  }
});
