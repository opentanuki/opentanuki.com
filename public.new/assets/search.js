/* Catalogue suggestions and the paginated directory share a preordered index. */
"use strict";
(() => {
  const byId = id => document.getElementById(id);
  const input = byId("q"), popup = byId("search-results"), list = byId("result-list");
  const root = document.currentScript.getAttribute("src").replace(/assets\/search\.js$/, "");
  const base = root + "catalogue/search/";
  const params = new URLSearchParams(location.search);
  const groups = window.SEARCH_GROUPS;
  const scope = list && ["family", "type"].find(k => Object.hasOwn(groups[k], params.get(k)));
  const key = scope && params.get(scope);
  const query = list ? (params.get("q") || "").trim() : "";
  const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;"}[c]));
  const normalize = text => text.normalize("NFKD").toLowerCase().replace(/\p{M}/gu, "")
    .replace(/(\d)\s*[×x*]\s*(?=\d)/g, "$1×").replace(/\s+/g, " ").trim();
  const kind = byId("kind"), sort = byId("sort"), size = byId("size");
  const pool = window.SEARCH_INDEX.filter(e => !scope || (scope === "family" ? e.families?.includes(key) : e.type === key));
  const defaults = q => scope || q ? "all" : "pages";
  function url(q, page = 1) {
    const p = new URLSearchParams();
    if (scope) p.set(scope, key);
    if (q) p.set("q", q);
    if (list) {
      if (!scope && (kind.value !== defaults(query) || params.has("kind"))) p.set("kind", kind.value);
      if (sort.value !== "recent") p.set("sort", sort.value);
      if (size.value !== "10") p.set("size", size.value);
    }
    if (page > 1) p.set("page", page);
    return base + (p.size ? "?" + p : "");
  }

  function matches(q, suggest = false) {
    const type = !list || scope ? "all" : suggest && !params.has("kind") ? defaults(q) : kind.value;
    const terms = normalize(q).split(" ").filter(Boolean);
    return pool.filter(e => {
      if (type === "pages" ? !["Object", "Map"].includes(e.kind) : type !== "all" && e.kind !== type) return false;
      if (!terms.length) return true;
      e.search ??= normalize([e.id, e.name, e.detail, e.summary, e.label, e.text].join(" "));
      return terms.every(t => e.search.includes(t));
    });
  }

  function card(e) {
    const icon = e.icon ? '<svg class="catalogue-icon" aria-hidden="true" focusable="false">' +
      '<use href="#family-' + esc(e.icon) + '"></use></svg>' : "";
    const status = window.SEARCH_STATUSES[e.status];
    const dot = status ? '<span class="dot ' + esc(status[1]) + '" title="' + esc(status[0]) +
      '"><span class="sr-only">' + esc(status[0]) + '</span></span>' : "";
    const date = e.date ? '<time datetime="' + esc(e.date) + '">' + esc(e.date) + '</time>' : "";
    return '<li><a class="catalogue-card' + (icon ? ' with-icon' : '') + '" href="' + esc(root + e.href) + '">' + icon +
      '<div><div class="result-meta">' + dot + '<span>' + esc(e.kind) + '</span><code>' + esc(e.id) +
      '</code>' + (e.label ? '<span>' + esc(e.label) + '</span>' : '') + (e.preview ? ' ◇' : '') + '</div>' +
      '<h2>' + esc(e.name) + '</h2>' + (e.summary ? '<p>' + esc(e.summary) + '</p>' : '') + '</div>' +
      '<div class="catalogue-facts"><span>' + esc(e.detail) + '</span>' + date + '</div></a></li>';
  }

  if (list) {
    input.value = query;
    for (const c of [kind, sort, size]) {
      const fallback = c === kind ? defaults(query) : c.value;
      c.value = params.get(c.id) || fallback;
      if (!c.value) c.value = fallback;
      c.addEventListener("change", () => location.assign(url(query)));
    }
    if (scope) {
      kind.closest("label").hidden = true;
      input.placeholder = "Search within " + groups[scope][key];
    }
    const rows = matches(query);
    if (sort.value !== "recent") rows.sort((a, b) => a[sort.value].localeCompare(b[sort.value], "en", {numeric:true}));
    const limit = Number(size.value), pages = Math.max(1, Math.ceil(rows.length / limit));
    const current = Math.min(pages, Math.max(1, Math.floor(Number(params.get("page"))) || 1));
    const start = (current - 1) * limit, end = Math.min(start + limit, rows.length);
    const found = byId("found"), nav = byId("result-pages");
    found.textContent = (rows.length ? (start + 1) + "–" + end + " of " : "") +
      rows.length.toLocaleString("en") + (rows.length === 1 ? " entry" : " entries") +
      (scope ? " in " + groups[scope][key] : "") + (query ? " for “" + query + "”" : "");
    if (scope || query || params.has("kind")) {
      const reset = document.createElement("a");
      reset.href = base;
      reset.textContent = "All pages";
      found.append(" · ", reset);
    }
    list.innerHTML = rows.slice(start, end).map(card).join("") || "<li>No matching entries. Try a shorter name or an ID.</li>";
    if (pages > 1) {
      if (current > 1) nav.innerHTML = '<a rel="prev" href="' + esc(url(query, current - 1)) + '">← Previous</a>';
      nav.append("Page " + current + " of " + pages);
      if (current < pages) nav.insertAdjacentHTML("beforeend", '<a rel="next" href="' + esc(url(query, current + 1)) + '">Next →</a>');
    }
  }

  input.form.addEventListener("submit", e => {
    e.preventDefault();
    location.assign(url(input.value.trim()));
  });
  input.addEventListener("input", () => {
    const q = input.value.trim();
    popup.hidden = !q;
    if (!q) return;
    const hits = matches(q, true), term = normalize(q);
    const rank = e => e.id.toLowerCase() === term ? 0 : normalize(e.name) === term ? 1 : normalize(e.name).startsWith(term) ? 2 : 3;
    const buckets = [[], [], [], []];
    for (const e of hits) {
      const bucket = buckets[rank(e)];
      if (bucket.length < 5) bucket.push(e);
    }
    popup.innerHTML = '<p class="search-count">' + hits.length.toLocaleString("en") +
      (hits.length === 1 ? " match" : " matches") + '</p>' +
      buckets.flat().slice(0, 5).map(e => '<a class="suggestion" href="' + esc(root + e.href) +
      '"><span>' + esc(e.id) + '</span> ' + esc(e.name) + '</a>').join("") +
      (hits.length ? '<a class="show-all" href="' + esc(url(q)) + '">See all matches →</a>' : "");
  });
  const search = input.closest(".result-search") || input.closest(".hero");
  search.addEventListener("keydown", e => {
    if (e.key === "Escape") { popup.hidden = true; input.focus(); return; }
    if (popup.hidden || !["ArrowDown", "ArrowUp"].includes(e.key)) return;
    const options = [input, ...popup.querySelectorAll("a")];
    e.preventDefault();
    options[(options.indexOf(e.target) + (e.key === "ArrowDown" ? 1 : -1) + options.length) % options.length].focus();
  });
  document.addEventListener("click", e => { if (!search.contains(e.target)) popup.hidden = true; });
  search.addEventListener("focusout", e => { if (!search.contains(e.relatedTarget)) popup.hidden = true; });
})();
