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

  function argumentsFor(arity) {
    return arity <= 2 ? ["x", "y"].slice(0, arity) : Array.from({length: arity}, (_, i) => "x" + (i + 1));
  }

  function python(row, arity) {
    const args = argumentsFor(arity);
    const selector = row.ops === undefined ? "algorithm" : "circuit";
    return '<div class="ac-python" title="Python call with import opentanuki as ot">' +
      '<code>z = <span>ot.algorithm.get</span>(<wbr><i>' + selector + '</i>=<em>"' + esc(row.id) +
      '"</em>)(' + args.join(", ") + ')</code>' +
      '<button hidden type="button" aria-label="Copy Python for ' + esc(row.id) + '" title="Copy opentanuki call">' +
      '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true">' +
      '<rect x="8" y="8" width="13" height="13" rx="2"/><path d="M15 5V3H3V15H5"/></svg></button></div>';
  }

  function stats(row, ns, ratio, forms) {
    const metric = (name, value) => '<span><small>' + name + '</small>' + value + '</span>';
    const minor = (name, value) => '<span><b>' + value + '</b> ' + name + '</span>';
    // an algorithm without a circuit shows its recorded costs, which may be formulas in the map's parameters
    if (row.ops === undefined && ns === undefined && row.formulas) {
      const f = row.formulas, shown = key => forms[f[key]];
      return '<div class="ac-primary">' + (f.ops ? metric("Operations", shown("ops")) : metric("Method", esc(row.method))) +
        (f.products ? metric("Products", shown("products")) : "") + (f.rank ? metric("Tensor rank", shown("rank")) : "") +
        '</div><div class="ac-secondary">' + (f.additions ? minor("adds / subs", shown("additions")) : "") +
        (f.ops ? '<span>' + esc(row.method) + '</span>' : "") + '</div>';
    }
    if (row.ops === undefined && ns === undefined) return '<div class="algorithm-method"><small>Method</small>' + esc(row.method) + '</div>';
    const primary = row.ops === undefined ? metric("Method", esc(row.method)) : metric("Operations", row.ops);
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
    const third = ratio !== undefined ? metric("vs. direct", ratio.toFixed(2) + "×") :
      row.depth !== undefined ? metric("Depth", row.depth) : "";
    const products = row.products === undefined ? "" : minor(row.bilinear ? "bilinear products" : "products", row.products);
    return '<div class="ac-primary">' + primary +
      metric(row.inputs.length === 2 ? "Time / pair" : "Time / eval", ns.toFixed(2) + ' <span class="ac-unit">ns</span>') +
      third + '</div><div class="ac-secondary">' + products + error + '</div>';
  }

  function create({rows, maps, forms}, batch) {
    const byId = new Map(rows.map(r => [r.id, r]));
    // each measured row names the profile of its kernel folder; a map holds one profile per instance or domain
    const report = r => r.profile ? maps[r.mapId].benchmarks?.[r.profile] : undefined;
    const time = r => r.times?.[batch || report(r)?.profile.batch];
    const compare = (a, b) => (a ?? Infinity) - (b ?? Infinity);
    function byMap(a, b) {
      const x = maps[a.mapId], y = maps[b.mapId];
      return Number(!!y.benchmarks) - Number(!!x.benchmarks) || x.name.localeCompare(y.name, "en") ||
        a.mapId.localeCompare(b.mapId) || Number(b.direct) - Number(a.direct) ||
        compare(time(a), time(b)) || compare(a.ops, b.ops) || a.id.localeCompare(b.id);
    }
    function badges(r, root) {
      const measured = report(r);
      if (!measured?.leaders) return "";
      const {fastest, most_accurate} = measured.leaders;
      const profile = measured.profile;
      const context = esc(profile.dtype + " · " + profile.backend.toUpperCase() + " · " + profile.layout +
        (measured.domain ? " · restricted domain" : ""));
      const target = root ? esc(root + (r.ops === undefined ? "catalogue/maps/" + maps[r.mapId].slug + "/#circuits" : r.path + "#performance")) : "";
      const pill = (style, title, name) => {
        const tag = target ? "a" : "span";
        return "<" + tag + (target ? ' href="' + target + '"' : "") + ' class="ac-pill ' + style +
          '" title="' + title + ' · ' + context + '">' + name + "</" + tag + ">";
      };
      const speed = fastest === r.id ?
        pill("ac-speed", "Lowest median time · batch " + esc(profile.batch), "Fastest") : "";
      const accuracy = most_accurate === r.id ?
        pill("ac-accuracy", "Lowest maximum relative error", "Most accurate") : "";
      return speed + accuracy;
    }

    function command(label, text) {
      return '<div class="ac-command"><code>' + esc(text) + '</code><button type="button" hidden aria-label="Copy ' +
        esc(label) + '" title="Copy ' + esc(label) + '"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true"><rect x="8" y="8" width="13" height="13" rx="2"/><path d="M15 5V3H3V15H5"/></svg></button></div>';
    }

    function usage(r, m) {
      if (!r.python) return "";
      const native = r.native;
      const args = argumentsFor(r.inputs.length).join(", ");
      const rev = r.revision && native === r.implementation ? "@" + r.revision : "";
      const install = 'python -m pip install "git+https://github.com/opentanuki/kernels.git' + rev + '"';
      const call = 'import opentanuki_kernels as otk\nz = otk.apply(' + JSON.stringify(m.slug) + ', ' +
        args + ', implementation=' + JSON.stringify(native) + ')';
      return '<div class="ac-use"><div class="ac-use-title">opentanuki</div>' +
        python(r, r.inputs.length) + (native ? '<details><summary>Install and run with opentanuki-kernels</summary>' +
        '<p>Requires Git, Python 3.10+, CMake and a C compiler.</p>' + command("install command", install) +
        command("kernel call", call) + '</details>' : '') + '</div>';
    }

    function performance(r) {
      const ns = time(r), base = byId.get(report(r)?.direct);
      let ratio;
      if (ns !== undefined && base && base.mapId === r.mapId && base.output === r.output &&
          base.inputs.length === r.inputs.length && base.inputs.every((n, i) => n === r.inputs[i]) &&
          time(base) !== undefined) ratio = time(base) / ns;
      return {ns, ratio};
    }

    function panel(r) {
      const m = maps[r.mapId], {ns, ratio} = performance(r);
      const object = m.objectSlug ? '<a href="../../objects/' + esc(m.objectSlug) + '/">' + esc(m.object) + '</a>' : esc(m.object || "");
      const field = (label, value) => '<div><dt>' + label + '</dt><dd>' + value + '</dd></div>';
      const link = '<a href="../../maps/' + esc(m.slug) + '/' + (r.hidden ? '' : '#circuits') + '">' + esc(m.name) + '</a>';
      const target = r.hidden ? "../../maps/" + esc(r.memberSlug) + "/" : "../../../algorithms/?q=" + encodeURIComponent(r.algorithm);
      const details = [r.additions + " adds / subs", r.scalings + " scalings", r.divisions + " divisions"];
      if (ns !== undefined) details.push("depth " + r.depth);
      const counts = ns === undefined ? stats(r, ns, ratio, forms) :
        stats(r, ns, ratio, forms) + '<div class="ac-breakdown">' + details.join(" · ") + '</div>';
      return '<section class="ac-panel" id="performance" aria-label="Circuit details"><div class="ac-panel-title">' +
        '<a href="' + target + '" title="Algorithm ' + esc(r.algorithm) +
        '">' + esc(r.algorithmName || r.name) + '</a>' + badges(r) + '</div><dl>' + (object ? field("Object", object) : '') + field("Map", link) +
        field("In", forms[m.inputForm] + shape(r.inputs)) + field("Out", forms[m.outputForm] + shape([r.output])) +
        '</dl>' + counts + usage(r, m) + '<span class="sr-only" role="status"></span></section>' +
        (r.python ? '<script defer src="../../../assets/copy-call.js"></script>' : '');
    }

    function card(r, root) {
      const m = maps[r.mapId], {ns, ratio} = performance(r);
      const tone = r.direct ? "base" : ratio > 1 ? "faster" : ratio < 1 ? "slower" : "neutral";
      const inputs = r.inputs || m.dimensions.slice(0, -1);
      const output = r.output ?? m.dimensions[m.dimensions.length - 1];
      const kind = r.ops === undefined ? "Algorithm" : "Circuit";
      const map = root + "catalogue/maps/" + m.slug + "/";
      const definitions = root + "catalogue/maps/" + (m.definitionSlug || m.slug) + "/#definitions";
      const tag = (path, label, content) => '<a href="' + esc(path) + '"><small>' + label + '</small> ' + content + '</a>';
      // The only markup from the index is build-time KaTeX output for the two spaces.
      return '<article class="ac-card ac-' + tone + '" data-record="' + esc(r.id) + '">' +
        '<div class="ac-body"><div><h3>' + glyph + '<span>' + esc(r.name) + badges(r, root) + '</span></h3><div class="ac-tags">' +
        (m.object && m.objectSlug ? tag(root + "catalogue/objects/" + m.objectSlug + "/", "Object", esc(m.object)) : '') +
        tag(map, "Map", esc(m.label)) + '</div><div class="ac-tags">' +
        tag(definitions, "In", forms[m.inputForm] + shape(inputs)) +
        tag(definitions, "Out", forms[m.outputForm] + shape([output])) + '</div></div>' +
        '<div class="ac-stats">' + stats(r, ns, ratio, forms) + '</div></div><div class="ac-foot">' +
        '<a href="' + esc(root + r.path) + '" aria-label="View ' + esc(r.name + ", " + kind + " " + r.id) + '">' +
        kind + ' ' + esc(r.id) + ' <span aria-hidden="true">→</span></a>' +
        (r.python ? python(r, inputs.length) : '<a class="algorithm-map" href="' +
          esc(root + "catalogue/maps/" + m.slug + "/") + '">' + esc(m.name) + '</a>') + '</div></article>';
    }
    return {card, panel, byMap, time, compare};
  }
  return {create, esc};
})();
if (typeof module !== "undefined") module.exports = AlgorithmCards;
