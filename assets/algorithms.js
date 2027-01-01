/* Local directory. Search and pagination use the same query parameters as Results. */
"use strict";
(() => {
  const {rows, maps} = window.ALGORITHMS_INDEX;
  const byId = id => document.getElementById(id);
  const input = byId("q"), size = byId("size"), order = byId("sort"), batch = byId("batch");
  const popup = byId("search-results"), nav = byId("result-pages"), found = byId("found");
  const params = new URLSearchParams(location.search);
  const query = (params.get("q") || "").trim();
  input.value = query;
  if (batch) {
    const sizes = new Set(), presets = new Set();
    for (const r of rows) if (r.times) {
      for (const n of Object.keys(r.times)) sizes.add(Number(n));
      presets.add(maps[r.mapId].benchmarks[r.profile].profile.batch);
    }
    if (presets.size > 1) batch.add(new Option("Map default", ""));
    for (const n of [...sizes].sort((a, b) => a - b)) {
      batch.add(new Option(n.toLocaleString("en"), String(n), false, presets.size === 1 && presets.has(n)));
    }
  }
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
  const {esc, create} = AlgorithmCards;
  const {card, byMap, time, compare} = create(window.ALGORITHMS_INDEX, batch?.value);
  const normalize = s => s.normalize("NFKD").toLowerCase().replace(/\p{M}/gu, "")
    .replace(/[^\p{L}\p{N}]+/gu, " ").trim();
  const metric = r => order.value === "time" ? time(r) : r[order.value];
  rows.sort((a, b) => (order.value !== "map" && compare(metric(a), metric(b))) || byMap(a, b));
  const mapNames = rows.map(r => normalize(maps[r.mapId].name));
  const knownMaps = new Set(mapNames);
  const searchText = rows.map(r => " " + normalize([maps[r.mapId].name, maps[r.mapId].object, maps[r.mapId].terms, r.name, r.id, r.algorithm,
    r.mapId, r.implementation, r.terms, r.method, "algorithms", r.ops === undefined ? "" : "circuits"].join(" ")));
  function matches(q) {
    let ops, products;
    const text = normalize(q).replace(/\b(\d+) *(ops?|operations?|products?)\b/g, (_, count, unit) => {
      if (unit.startsWith("p")) products = Number(count);
      else ops = Number(count);
      return " ";
    }).replace(/\s+/g, " ").trim();
    const terms = text.split(/\s+/);
    // An exact map query excludes related maps with additional words in their names.
    const exact = text && knownMaps.has(text);
    return rows.filter((r, i) => (ops === undefined || ops === r.ops) &&
      (products === undefined || products === r.products) &&
      (exact ? mapNames[i] === text : terms.every(term => searchText[i].includes(" " + term))));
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
  const visible = filtered.slice(start, end);
  if (batch) {
    const profiles = byId("profiles");
    // one line for each measured profile on the page: an instance of a map or a restricted input domain
    const sources = new Map();
    for (const r of visible) {
      if (!r.profile) continue;
      const key = r.mapId + " " + r.profile;
      if (!sources.has(key)) sources.set(key, {id: r.mapId, profile: r.profile, revisions: new Set()});
      if (r.revision) sources.get(key).revisions.add(r.revision);
    }
    for (const {id, profile, revisions} of sources.values()) {
      const m = maps[id], report = m.benchmarks?.[profile];
      if (!report) continue;
      const p = report.profile;
      const line = document.createElement("p");
      const domain = report.domain ? "Restricted domain: " + report.domain.replace(/\.$/, "") : null;
      line.textContent = [m.name, domain, report.processor, p.backend.toUpperCase(), p.dtype, p.layout,
        "batch " + (batch.value || p.batch), report.cases.toLocaleString("en") + " stability cases"]
        .filter(Boolean).join(" · ");
      if (batch.value && Number(batch.value) !== p.batch) line.append(" · Fastest at batch " + p.batch);
      for (const revision of revisions) {
        const link = document.createElement("a");
        link.href = "https://github.com/opentanuki/kernels/tree/" + revision;
        link.textContent = "Kernels " + revision.slice(0, 7) + " ↗";
        line.append(" · ", link);
      }
      profiles.append(line);
    }
  }
  byId("result-list").innerHTML = visible.map(r => "<li>" + card(r, "../") + "</li>").join("") ||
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
