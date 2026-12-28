/* Local directory. Search and pagination use the same query parameters as Results. */
"use strict";
(() => {
  const {rows, glyph} = window.ALGORITHMS_INDEX;
  const byId = id => document.getElementById(id);
  const input = byId("q"), size = byId("size"), order = byId("sort"), batch = byId("batch");
  const popup = byId("search-results"), nav = byId("result-pages"), found = byId("found");
  const params = new URLSearchParams(location.search);
  const query = (params.get("q") || "").trim();
  input.value = query;
  const controls = [size, order, batch].filter(Boolean);
  const defaults = new Map(controls.map(el => [el, el.value]));
  for (const el of controls) {
    el.value = params.get(el.id) || defaults.get(el);
    if (!el.value) el.value = defaults.get(el);
  }
  if (batch && params.has("batch")) batch.closest("details").open = true;

  function url(q, page = 1) {
    const p = new URLSearchParams();
    if (q) p.set("q", q);
    for (const el of controls) if (el.value !== defaults.get(el)) p.set(el.id, el.value);
    if (page > 1) p.set("page", page);
    return (location.pathname.split("/").pop() || "./") + (p.size ? "?" + p : "");
  }
  const esc = s => String(s).replace(/[&<>"']/g, c => ({"&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;"}[c]));
  const normalize = s => s.normalize("NFKD").toLowerCase().replace(/\p{M}/gu, "")
    .replace(/[^\p{L}\p{N}]+/gu, " ").trim();
  const times = r => r.times?.[batch?.value];
  const metric = r => order.value === "time" ? times(r) : r[order.value];
  const measured = new Set(rows.filter(r => r.times).map(r => r.mapId));
  const compare = (a, b) => (a ?? Infinity) - (b ?? Infinity);
  function byMap(a, b) {
    return measured.has(b.mapId) - measured.has(a.mapId) || a.map.localeCompare(b.map, "en") ||
      a.mapId.localeCompare(b.mapId) || Number(!!b.direct) - Number(!!a.direct) ||
      compare(times(a), times(b)) || compare(a.ops, b.ops) || a.id.localeCompare(b.id);
  }
  rows.sort((a, b) => (order.value !== "map" && compare(metric(a), metric(b))) || byMap(a, b));
  const mapNames = rows.map(r => normalize(r.map));
  const knownMaps = new Set(mapNames);
  const searchText = rows.map(r => " " + normalize([r.map, r.object, r.name, r.id, r.algorithm,
    r.mapId, r.implementation, r.terms, r.method, "algorithms", r.ops === undefined ? "" : "circuits"].join(" ")));
  function matches(q) {
    let ops, products;
    const text = normalize(q).replace(/\b(\d+) *(ops?|operations?|products?)\b/g, (_, count, unit) => {
      if (unit.startsWith("p")) products = Number(count);
      else ops = Number(count);
      return " ";
    }).replace(/\s+/g, " ").trim();
    const terms = text.split(/\s+/);
    // An exact map query should exclude related maps such as quaternion matrix multiplication.
    const exact = text && knownMaps.has(text);
    return rows.filter((r, i) => (ops === undefined || ops === r.ops) &&
      (products === undefined || products === r.products) &&
      (exact ? mapNames[i] === text : terms.every(term => searchText[i].includes(" " + term))));
  }
  function shape(dims) {
    const values = dims.map(n => "(…, " + esc(n) + ")");
    return values.length > 1 && values.every(v => v === values[0]) ?
      values[0] + " × " + values.length : values.join(" × ");
  }
  function card(r) {
    if (r.cards) return r.cards[batch.value];
    const circuit = r.ops !== undefined;
    const kind = circuit ? "Circuit" : "Algorithm";
    const counts = circuit ?
      '<div class="qc-primary"><span><small>Operations</small>' + r.ops + '</span>' +
      '<span><small>Products</small>' + r.products + '</span><span><small>Depth</small>' + r.depth + '</span></div>' +
      '<div class="qc-secondary"><span><b>' + r.additions + '</b> adds / subs</span>' +
      '<span><b>' + r.scalings + '</b> scalings</span><span><b>' + r.divisions + '</b> divisions</span></div>' :
      '<div class="algorithm-method"><small>Method</small>' + esc(r.method) + '</div>';
    return '<article class="qc-card"><div class="qc-body"><div><h3>' + glyph + esc(r.name) + '</h3>' +
      '<div class="qc-tags">' + (r.object ? '<span><small>Object</small> ' + esc(r.object) + '</span>' : '') +
      '<span><small>Map</small> ' + esc(r.map) + '</span></div>' +
      '<div class="qc-tags"><span><small>In</small><code>' + shape(r.inputs) + '</code></span>' +
      '<span><small>Out</small><code>' + shape([r.output]) + '</code></span></div></div>' +
      '<div class="qc-stats">' + counts + '</div></div><div class="qc-foot">' +
      '<a href="../' + esc(r.path) + '" aria-label="View ' + esc(r.name + ", " + kind + " " + r.id) + '">' +
      kind + ' ' + esc(r.id) + ' <span aria-hidden="true">→</span></a>' +
      '<a class="algorithm-map" href="../' + esc(r.mapPath) + '">' + esc(r.map) + '</a></div></article>';
  }
  const filtered = matches(query), limit = Number(size.value);
  const pages = Math.max(1, Math.ceil(filtered.length / limit));
  const current = Math.max(1, Math.min(pages, Math.floor(Number(params.get("page"))) || 1));
  const start = (current - 1) * limit;
  const end = Math.min(start + limit, filtered.length);
  found.textContent = (filtered.length ? (start + 1) + "–" + end + " of " : "") +
    filtered.length.toLocaleString("en") + (filtered.length === 1 ? " entry" : " entries") +
    (query ? " for “" + query + "”" : "");
  if (query) {
    const clear = document.createElement("a");
    clear.href = url("");
    clear.textContent = "All entries";
    found.append(" · ", clear);
  }
  byId("result-list").innerHTML = filtered.slice(start, end).map(r => "<li>" + card(r) + "</li>").join("") ||
    "<li>No matching algorithms or circuits. Try fewer words or a circuit ID.</li>";
  if (pages > 1) {
    if (current > 1) nav.innerHTML = '<a rel="prev" href="' + esc(url(query, current - 1)) + '">← Previous</a>';
    nav.append("Page " + current + " of " + pages);
    if (current < pages) nav.insertAdjacentHTML("beforeend", '<a rel="next" href="' + esc(url(query, current + 1)) + '">Next →</a>');
  }
  for (const el of controls) el.addEventListener("change", () => location.assign(url(query)));
  input.form.addEventListener("submit", e => {
    e.preventDefault();
    location.assign(url(input.value.trim()));
  });
  input.addEventListener("input", () => {
    const q = input.value.trim();
    popup.hidden = !q;
    if (!q) return;
    const hits = matches(q);
    popup.innerHTML = '<p class="search-count">' + hits.length.toLocaleString("en") +
      (hits.length === 1 ? " match" : " matches") + '</p>' +
      hits.slice(0, 5).map(r => '<a class="suggestion" href="../' + esc(r.path) + '"><span>' + esc(r.id) +
        '</span> ' + esc(r.name) + (r.ops !== undefined ? ' · ' + r.ops + ' ops' : '') + '</a>').join("") +
      (hits.length ? '<a class="show-all" href="' + esc(url(q)) + '">See all matches →</a>' : "");
  });
  const search = input.closest(".result-search");
  search.addEventListener("keydown", e => {
    if (e.key === "Escape") { popup.hidden = true; input.focus(); return; }
    if (popup.hidden || !["ArrowDown", "ArrowUp"].includes(e.key)) return;
    const options = [input, ...popup.querySelectorAll("a")];
    const step = e.key === "ArrowDown" ? 1 : -1;
    e.preventDefault();
    options[(options.indexOf(e.target) + step + options.length) % options.length].focus();
  });
  document.addEventListener("click", e => { if (!search.contains(e.target)) popup.hidden = true; });
  search.addEventListener("focusout", e => { if (!search.contains(e.relatedTarget)) popup.hidden = true; });
})();
