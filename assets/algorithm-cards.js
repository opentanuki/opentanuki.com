/* One renderer for static map articles (Node) and visible directory rows (browser). */
"use strict";
const AlgorithmCards = (() => {
  const esc = s => String(s).replace(/[&<>"']/g, c => ({"&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;"}[c]));
  const glyph = '<svg class="ac-glyph" aria-hidden="true" viewBox="0 0 40 40" stroke="currentColor" stroke-width="1.5">' +
    '<path d="M4 9L20 4 36 9 20 20 4 9V20L20 4M4 20H36L20 4M4 20L20 36 36 20M4 31L20 20 36 31 20 36Z" fill="none" opacity=".62"/>' +
    [4, 20, 36].map(x => (x === 20 ? [4, 20, 36] : [9, 20, 31]).map(y =>
      '<circle cx="' + x + '" cy="' + y + '" r="2.5" fill="' + (x === 20 ? 'currentColor' : 'var(--panel)') + '"/>').join("")).join("") + '</svg>';

  function shape(dims) {
    if (!dims.length || dims.some(n => !n)) return "";
    const sizes = dims.map(n => "(…, " + esc(n) + ")");
    return "<code>" + (sizes.length > 1 && sizes.every(v => v === sizes[0]) ?
      sizes[0] + " × " + sizes.length : sizes.join(" × ")) + "</code>";
  }

  function python(row, arity) {
    const args = arity <= 2 ? ["x", "y"].slice(0, arity) : Array.from({length: arity}, (_, i) => "x" + (i + 1));
    const selector = row.ops === undefined ? "algorithm" : "circuit";
    return '<div class="ac-python" title="Proposed Python call with import opentanuki as ot">' +
      '<code>z = <span>ot.algorithm.get</span>(<wbr><i>' + selector + '</i>=<em>"' + esc(row.id) +
      '"</em>)(' + args.join(", ") + ')</code>' +
      '<button hidden type="button" aria-label="Copy Python for ' + esc(row.id) + '" title="Copy proposed opentanuki call">' +
      '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true">' +
      '<rect x="8" y="8" width="13" height="13" rx="2"/><path d="M15 5V3H3V15H5"/></svg></button></div>';
  }

  function stats(row, ns, ratio) {
    if (row.ops === undefined) return '<div class="algorithm-method"><small>Method</small>' + esc(row.method) + '</div>';
    const metric = (name, value) => '<span><small>' + name + '</small>' + value + '</span>';
    const minor = (name, value) => '<span><b>' + value + '</b> ' + name + '</span>';
    const primary = metric("Operations", row.ops);
    if (ns === undefined) {
      return '<div class="ac-primary">' + primary + metric("Products", row.products) + metric("Depth", row.depth) +
        '</div><div class="ac-secondary">' + minor("adds / subs", row.additions) + minor("scalings", row.scalings) +
        minor("divisions", row.divisions) + '</div>';
    }
    let error = "";
    if (row.error !== undefined) {
      const [base, exponent] = row.error.toExponential(2).split("e");
      const value = row.error === 0 ? "0" : base + " × 10<sup>" + String(Number(exponent)).replace("-", "−") + "</sup>";
      error = '<span title="Maximum observed relative Euclidean error">Max error&nbsp; <b>' + value + '</b></span>';
    }
    return '<div class="ac-primary">' + primary +
      metric(row.inputs.length === 2 ? "Time / pair" : "Time / eval", ns.toFixed(2) + ' <span class="ac-unit">ns</span>') +
      (ratio === undefined ? metric("Depth", row.depth) : metric("vs. direct", ratio.toFixed(2) + "×")) +
      '</div><div class="ac-secondary">' + minor(row.bilinear ? "bilinear products" : "products", row.products) + error + '</div>';
  }

  function create({rows, maps, forms}, batch) {
    const byId = new Map(rows.map(r => [r.id, r]));
    const time = r => r.times?.[batch || maps[r.mapId].benchmark.profile.batch];
    const compare = (a, b) => (a ?? Infinity) - (b ?? Infinity);
    function byMap(a, b) {
      const x = maps[a.mapId], y = maps[b.mapId];
      return Number(!!y.benchmark) - Number(!!x.benchmark) || x.name.localeCompare(y.name, "en") ||
        a.mapId.localeCompare(b.mapId) || Number(b.direct) - Number(a.direct) ||
        compare(time(a), time(b)) || compare(a.ops, b.ops) || a.id.localeCompare(b.id);
    }
    function card(r, root) {
      const m = maps[r.mapId], ns = time(r);
      const base = byId.get(m.benchmark?.direct);
      let ratio;
      if (ns !== undefined && base && base.mapId === r.mapId && base.output === r.output &&
          base.inputs.length === r.inputs.length && base.inputs.every((n, i) => n === r.inputs[i])) {
        ratio = time(base) / ns;
      }
      const tone = r.direct ? "base" : ratio > 1 ? "faster" : ratio < 1 ? "slower" : "neutral";
      const inputs = r.inputs || m.dimensions.slice(0, -1);
      const output = r.output ?? m.dimensions[m.dimensions.length - 1];
      const kind = r.ops === undefined ? "Algorithm" : "Circuit";
      // The only markup from the index is build-time KaTeX output for the two spaces.
      return '<article class="ac-card ac-' + tone + '" data-record="' + esc(r.id) + '">' +
        '<div class="ac-body"><div><h3>' + glyph + esc(r.name) + '</h3><div class="ac-tags">' +
        (m.object ? '<span><small>Object</small> ' + esc(m.object) + '</span>' : '') +
        '<span><small>Map</small> ' + esc(m.label) + '</span></div><div class="ac-tags">' +
        '<span><small>In</small> ' + forms[m.inputForm] + shape(inputs) + '</span>' +
        '<span><small>Out</small> ' + forms[m.outputForm] + shape([output]) + '</span></div></div>' +
        '<div class="ac-stats">' + stats(r, ns, ratio) + '</div></div><div class="ac-foot">' +
        '<a href="' + esc(root + r.path) + '" aria-label="View ' + esc(r.name + ", " + kind + " " + r.id) + '">' +
        kind + ' ' + esc(r.id) + ' <span aria-hidden="true">→</span></a>' +
        (r.python ? python(r, inputs.length) : '<a class="algorithm-map" href="' +
          esc(root + "catalogue/maps/" + m.slug + "/") + '">' + esc(m.name) + '</a>') + '</div></article>';
    }
    return {card, byMap, time, compare};
  }
  return {create, esc};
})();
if (typeof module !== "undefined") module.exports = AlgorithmCards;
