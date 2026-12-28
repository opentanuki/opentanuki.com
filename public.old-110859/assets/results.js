/* The build supplies only database results. Search and paging also work from file://. */
"use strict";
(() => {
  const {rows, tex, math} = window.RESULTS_INDEX;
  // links in the index are relative to the site root, which this script finds from its own address
  const root = document.currentScript.getAttribute("src").replace(/assets\/results\.js$/, "");
  const byId = id => document.getElementById(id);
  const input = byId("q"), popup = byId("search-results"), size = byId("size");
  const list = byId("result-list"), nav = byId("result-pages");
  const params = new URLSearchParams(location.search);
  const query = (params.get("q") || "").trim();
  const esc = s => String(s).replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
  const normalize = s => s.toLowerCase().replace(/[$\\{}]/g, "").replace(/\s+/g, " ").trim();
  const text = rows.map(r => normalize(r.id + " " + r.parts.map(p => typeof p === "number" ? tex[p] : p).join("")));
  const statement = r => r.parts.map(p => typeof p === "number" ? math[p] : esc(p)).join("");
  function matches(q) {
    const terms = normalize(q).split(" ");
    return rows.filter((_, i) => terms.every(t => text[i].includes(t)));
  }

  size.value = params.get("size") || "10";
  if (!size.value) size.value = "10";
  const limit = Number(size.value);
  const filtered = query ? matches(query) : rows;
  const pages = Math.max(1, Math.ceil(filtered.length / limit));
  const current = Math.max(1, Math.min(pages, Math.floor(Number(params.get("page"))) || 1));
  const start = (current - 1) * limit;
  const url = (q, page = 1) => {
    const p = new URLSearchParams();
    if (q) p.set("q", q);
    if (size.value !== "10") p.set("size", size.value);
    if (page > 1) p.set("page", page);
    // the page's own file name when opened from file://, where a folder address would list the folder
    const self = location.pathname.endsWith("/") ? "./" : location.pathname.split("/").pop();
    return self + (p.size ? "?" + p : "");
  };
  function row(r) {
    const original = r.origin === "original", literature = r.origin === "literature";
    const origin = original ? "First on Open TANUKI" : literature ? "Literature" : "";
    const links = [];
    if (r.proof) links.push('<a href="' + esc(r.proof) + '">Lean proof ↗</a>');
    if (r.graph) links.push('<a href="' + esc(root + r.graph) + '">Proof graph</a>');
    return '<li class="result-row' + (original ? " original" : literature ? " literature" : "") + '">' +
      '<div><div class="result-meta"><a href="' + root + 'catalogue/all/#result-' + esc(r.id) + '">' + esc(r.id) + '</a>' +
      (origin ? '<span>' + origin + '</span>' : '') +
      (r.date ? '<time title="Added to the database" datetime="' + r.date + '">' + r.date + '</time>' : '') +
      '</div><div class="statement">' + statement(r) + '</div>' +
      '<a class="result-map" href="' + root + 'catalogue/maps/' + esc(r.slug) + '/">' + esc(r.map) + '</a></div>' +
      '<div class="result-details">' + links.join(" · ") +
      (r.credit ? '<div>' + esc(r.label) + ' · ' + esc(r.credit) + '</div>' : '') + '</div></li>';
  }
  input.value = query;
  byId("projects").hidden = Boolean(query);
  const count = filtered.length.toLocaleString("en");
  byId("found").textContent = (filtered.length ? (start + 1) + "–" + Math.min(start + limit, filtered.length) + " of " : "") +
    count + (filtered.length === 1 ? " result" : " results") + (query ? " for “" + query + "”" : rows.some(r => r.date) ? " · Newest first" : " · Descending result ID");
  if (query) {
    const clear = document.createElement("a");
    clear.href = url("");
    clear.textContent = "All results";
    byId("found").append(" · ", clear);
  }
  list.innerHTML = filtered.slice(start, start + limit).map(row).join("") ||
    "<li>No matching results. Try fewer words or a result ID.</li>";
  if (pages > 1) {
    if (current > 1) nav.innerHTML = '<a rel="prev" href="' + esc(url(query, current - 1)) + '">← Previous</a>';
    nav.append("Page " + current + " of " + pages);
    if (current < pages) nav.insertAdjacentHTML("beforeend", '<a rel="next" href="' + esc(url(query, current + 1)) + '">Next →</a>');
  }
  size.addEventListener("change", () => location.assign(url(query)));
  input.form.addEventListener("submit", event => {
    event.preventDefault();
    location.assign(url(input.value.trim()));
  });
  function suggest() {
    const q = input.value.trim();
    popup.hidden = !q;
    if (!q) return;
    const hits = matches(q);
    popup.innerHTML = '<p class="search-count">' + hits.length.toLocaleString("en") +
      (hits.length === 1 ? " match" : " matches") + '</p>' +
      hits.slice(0, 5).map(r => '<a class="suggestion" href="' + root + 'catalogue/all/#result-' + esc(r.id) + '">' +
        '<span>' + esc(r.id) + '</span> ' + statement(r) + '</a>').join("") +
      (hits.length ? '<a class="show-all" href="' + esc(url(q)) + '">See all matches →</a>' : "");
  }
  input.addEventListener("input", suggest);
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
