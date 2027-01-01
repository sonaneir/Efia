// Small, safe markdown renderer (escapes all HTML first).
(function () {
  const esc = s => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

  function inline(s) {
    const codes = [];
    s = s.replace(/`([^`\n]+)`/g, (_, c) => { codes.push(c); return `\u0000${codes.length - 1}\u0000`; });
    s = esc(s)
      // through a proxy or Tor a picture from the web stays a link: loading it here would go past the proxy and show the user's IP
      .replace(/!\[([^\]]*)\]\((https?:[^)\s]+)\)/g, (_, alt, src) => window.noRemoteImages
        ? `<a href="${src}" target="_blank" rel="noopener">${alt || src}</a>` : `<img alt="${alt}" src="${src}">`)
      .replace(/\[([^\]]+)\]\((https?:[^)\s]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>')
      .replace(/(^|[\s(])(https?:\/\/[^\s<)]+)/g, '$1<a href="$2" target="_blank" rel="noopener">$2</a>')
      .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
      .replace(/(^|[^*])\*([^*\n]+)\*/g, "$1<em>$2</em>")
      .replace(/~~([^~]+)~~/g, "<del>$1</del>");
    return s.replace(/\u0000(\d+)\u0000/g, (_, i) => `<code>${esc(codes[+i])}</code>`);
  }

  function table(lines) {
    const cells = l => l.trim().replace(/^\||\|$/g, "").split("|").map(c => inline(c.trim()));
    const head = cells(lines[0]).map(c => `<th>${c}</th>`).join("");
    const body = lines.slice(2).map(l => `<tr>${cells(l).map(c => `<td>${c}</td>`).join("")}</tr>`).join("");
    return `<table><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table>`;
  }

  // A list with everything that belongs to it: nested lists, code and paragraphs inside items, blank lines between items.
  const ITEM = /^(\s*)([-*+]|\d+[.)])\s+(.*)/, width = s => s.replace(/\t/g, "    ").length;
  function list(lines, i, out) {
    const first = lines[i].match(ITEM), base = width(first[1]), ordered = /\d/.test(first[2]), items = [];
    while (i < lines.length) {
      const m = lines[i].match(ITEM), ind = width(lines[i].match(/^\s*/)[0]);
      if (m && width(m[1]) < base + 2) {
        if (/\d/.test(m[2]) !== ordered || width(m[1]) < base - 1) break;
        items.push({ text: m[3], rest: [] }); i++;
      } else if (!lines[i].trim()) {  // a blank line: the list goes on only if the next text belongs to it
        let j = i; while (j < lines.length && !lines[j].trim()) j++;
        const n = lines[j]?.match(ITEM);
        if (j === lines.length || !(n && /\d/.test(n[2]) === ordered && width(n[1]) >= base - 1 || width(lines[j].match(/^\s*/)[0]) >= base + 2)) break;
        items.at(-1).rest.push(""); i++;
      } else if (ind >= base + 2) {
        const it = items.at(-1), fence = lines[i].match(/^\s*```/);
        it.rest.push(lines[i++]);
        if (fence) { while (i < lines.length && !/^\s*```/.test(lines[i])) it.rest.push(lines[i++]); if (i < lines.length) it.rest.push(lines[i++]); }
      } else break;
    }
    const html = items.map(({ text, rest }) => {
      while (rest.length && rest[0].trim() && !ITEM.test(rest[0]) && !/^\s*(```|>|\|)/.test(rest[0])) text += " " + rest.shift().trim();
      while (rest.length && !rest.at(-1).trim()) rest.pop();
      const cut = Math.min(...rest.filter(x => x.trim()).map(x => x.match(/^\s*/)[0].length));
      const box = text.match(/^\[([ xX])\]\s+(.*)/);
      return `<li>${box ? (box[1] === " " ? "☐ " : "☑ ") + inline(box[2]) : inline(text)}${rest.length ? window.renderMarkdown(rest.map(x => x.slice(cut)).join("\n")) : ""}</li>`;
    }).join("");
    const start = ordered ? parseInt(first[2]) : 1;
    out.push(ordered ? `<ol${start !== 1 ? ` start="${start}"` : ""}>${html}</ol>` : `<ul>${html}</ul>`);
    return i;
  }

  window.renderMarkdown = function (src) {
    const lines = (src || "").replace(/\r/g, "").split("\n");
    let out = [], i = 0;
    while (i < lines.length) {
      const l = lines[i];
      const fence = l.match(/^\s*```(\S*)/);
      if (fence) {
        const buf = []; i++;
        while (i < lines.length && !/^\s*```/.test(lines[i])) buf.push(lines[i++]);
        i++;
        out.push(`<pre><button class="copy">копировать</button><code data-lang="${esc(fence[1])}">${esc(buf.join("\n"))}</code></pre>`);
        continue;
      }
      const h = l.match(/^(#{1,6})\s+(.*)/);
      if (h) { out.push(`<h${h[1].length}>${inline(h[2])}</h${h[1].length}>`); i++; continue; }
      if (/^\s*([-*_])\s*\1\s*\1[\s\1]*$/.test(l)) { out.push("<hr>"); i++; continue; }
      if (/^\s*\|/.test(l) && i + 1 < lines.length && /^\s*\|?\s*:?-+/.test(lines[i + 1])) {
        const buf = [];
        while (i < lines.length && /^\s*\|/.test(lines[i])) buf.push(lines[i++]);
        out.push(table(buf)); continue;
      }
      if (/^\s*>/.test(l)) {
        const buf = [];
        while (i < lines.length && /^\s*>/.test(lines[i])) buf.push(lines[i++].replace(/^\s*>\s?/, ""));
        out.push(`<blockquote>${window.renderMarkdown(buf.join("\n"))}</blockquote>`); continue;
      }
      const li = l.match(/^\s*([-*+]|\d+[.)])\s+(.*)/);
      if (li) {
        i = list(lines, i, out);
        continue;
      }
      if (!l.trim()) { i++; continue; }
      const buf = [];
      while (i < lines.length && lines[i].trim() && !/^\s*(```|#{1,6}\s|>|[-*+]\s|\d+[.)]\s|\|)/.test(lines[i])) buf.push(lines[i++]);
      if (!buf.length) buf.push(lines[i++]);
      out.push(`<p>${buf.map(inline).join("<br>")}</p>`);
    }
    return out.join("\n");
  };
})();
