/* Catalogue search. On the catalogue page it shows the best matches below the form; on the
   search page it lists every match, or every member of a family or map type named in the
   address, such as catalogue/search/?family=lie-algebras. Without JavaScript the catalogue form
   opens the search page, which points to the page listing every entry. */
"use strict";
(() => {
  const index = window.SEARCH_INDEX;
  // links in the index are relative to the site root, which this script finds from its own address
  const root = document.currentScript.getAttribute("src").replace(/assets\/search\.js$/, "");
  const groups = window.SEARCH_GROUPS || {family: {}, type: {}};
  const form = document.querySelector("form.search");
  const input = document.getElementById("q");
  const output = document.getElementById("search-results");
  if (!index || !form || !input || !output) return;
  const full = output.classList.contains("full");
  const INLINE = 40, PAGE = 100;
  const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
  // the build writes the same normalization: lower case, and 4x4x4 or 4 * 4 * 4 as 4×4×4
  const normalize = s => s.toLowerCase().replace(/\s*[×x*]\s*/g, "×");
  // equally good matches list algebras first, then maps, results, and references
  const KINDS = ["Family", "Algebra", "Map", "Result", "Reference"];

  function score(entry, query, terms) {
    if (!terms.every(t => entry.text.includes(t))) return -1;
    const id = entry.id.toLowerCase(), name = entry.name.toLowerCase();
    if (id === query) return 4;
    if (name === query) return 3;
    if (name.startsWith(query)) return 2;
    return entry.text.includes(query) ? 1 : 0;
  }

  // a family or map type named in the address restricts the search to its members
  const params = new URLSearchParams(location.search);
  const family = full && groups.family[params.get("family")];
  const type = full && groups.type[params.get("type")];
  const scope = family ? e => (e.kind === "Algebra" || e.kind === "Family") && e.tags.some(t => family.tags.includes(t))
    : type ? e => e.kind === "Map" && e.type === params.get("type") : () => true;
  const scopeTitle = family ? family.title : type ? type.title : "";

  function matches() {
    const query = normalize(input.value.trim());
    const pool = index.filter(scope);
    if (!query) return scopeTitle ? pool.slice().sort((a, b) => a.name.localeCompare(b.name)) : [];
    const terms = query.split(/\s+/);
    return pool.map(entry => [score(entry, query, terms), entry]).filter(([s]) => s >= 0)
      .sort((a, b) => b[0] - a[0] || KINDS.indexOf(a[1].kind) - KINDS.indexOf(b[1].kind) || a[1].name.localeCompare(b[1].name))
      .map(([, entry]) => entry);
  }

  const row = e => `<li>${e.status ? `<span class="dot ${esc(e.status)}"></span>` : '<span class="dot-space"></span>'}<span class="kind">${esc(e.kind)}</span>` +
    `<a href="${esc(root + e.href)}">${esc(e.name)}</a><span class="entry-meta">${esc(e.detail)}</span></li>`;

  let shown = PAGE;
  function render() {
    const found = matches();
    if (!found.length && !input.value.trim() && !scopeTitle) { output.hidden = true; output.innerHTML = ""; return; }
    output.hidden = false;
    const limit = full ? shown : INLINE;
    const count = `${found.length.toLocaleString("en")} match${found.length === 1 ? "" : "es"}${scopeTitle ? ` in ${esc(scopeTitle)}` : ""}`;
    let html = `<p class="search-count">${count}</p>`;
    if (found.length) html += `<ul class="entry-list">${found.slice(0, limit).map(row).join("")}</ul>`;
    if (found.length > limit) {
      html += full
        ? `<button type="button" class="show-more">Show ${Math.min(PAGE, found.length - limit).toLocaleString("en")} more</button>`
        : `<p class="show-all"><a href="${root}catalogue/search/?q=${encodeURIComponent(input.value.trim())}">See all ${found.length.toLocaleString("en")} matches</a></p>`;
    }
    output.innerHTML = html;
  }

  output.addEventListener("click", event => {
    if (event.target.closest(".show-more")) { shown += PAGE; render(); }
  });
  input.addEventListener("input", () => { shown = PAGE; render(); });
  form.addEventListener("submit", event => {
    if (full) return;  // the search page reloads with the query in its address
    event.preventDefault();
    render();
  });
  if (full) {
    input.value = params.get("q") || "";
    if (scopeTitle) {
      input.placeholder = `Search within ${scopeTitle}`;
      // keep the family or map type when the form is submitted again
      const key = family ? "family" : "type", hidden = document.createElement("input");
      Object.assign(hidden, {type: "hidden", name: key, value: params.get(key)});
      form.append(hidden);
    }
    render();
  }
})();
