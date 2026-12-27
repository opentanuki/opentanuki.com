"""Build a searchable directory from the catalogue, with one entry per circuit or standalone algorithm."""

from collections import defaultdict
from html import escape
import json
import re
import subprocess

import circuit_pages
import frontier
from layout import ROOT, page
import measurements
import pages


def detail(record, mapping, algorithm, program, math):
    """A local detail page for records without a circuit viewer."""
    kind = "Circuit" if program is not None else "Algorithm"
    name = pages.title_html(record["name"], math)
    summary = pages.title_html(record.get("summary", ""), math)
    definition = algorithm.get("definition", {})
    description = pages.title_html(definition.get("description", ""), math)
    expression = definition.get("expression")
    body = f"""<article class="article">
<nav class="crumbs" aria-label="Breadcrumb"><a href="../../../algorithms/">Algorithms and circuits</a> ›
<a href="../../maps/{mapping['slug']}/">{escape(mapping['name'])}</a> › {record['id']}</nav>
<h1>{name}</h1><p class="record-id">{kind} {record['id']}</p><p>{summary}</p>
<section><h2>Algorithm {algorithm['id']}</h2><p>{description}</p>"""
    if isinstance(expression, str):
        body += f'<div class="table-scroll">{math(expression, display=True)}</div>'
    body += "</section>"
    if program is not None:
        condition = record.get("nonvanishing", {}).get("description", "")
        body += circuit_pages.PANEL + '<section><h2>Circuit program</h2>'
        if condition:
            body += f'<p>{pages.title_html(condition, math)}</p>'
        body += f'<pre class="table-scroll"><code>{escape(program)}</code></pre></section>'
    return page(record["name"], body + "</article>", "algorithms", False, root="../../../")


def map_info(mapping, objects, formula):
    """Shared metadata for all circuits and algorithms of one map."""
    owner = mapping["definition"].get("object") or next(
        (s["object"] for s in mapping["inputs"] if s.get("object")), pages.algebra_of(mapping))
    obj = objects.get(owner, {})
    spaces = [*mapping["inputs"], mapping["output"]]
    ring = mapping.get("base_ring", "R")
    symbols = [pages.space_symbol(s, objects, ring) for s in spaces]
    dimensions = [pages.dimension_text(s.get("dimension", objects.get(s.get("object"), {}).get("dimension")))
                  for s in spaces]
    operation = mapping["definition"].get("operation") or mapping.get("operation")
    return dict(name=mapping["name"], object=obj.get("name", ""), objectSlug=obj.get("slug"), slug=mapping["slug"],
                label=operation.replace("-", " ").capitalize() if operation else mapping["name"],
                inputForm=formula(r" \times ".join(symbols[:-1])), outputForm=formula(symbols[-1]),
                dimensions=dimensions, terms=" ".join([obj.get("id", ""), *mapping.get("aliases", []),
                                                       *obj.get("aliases", []), *mapping.get("tags", [])]))


def index(database, documents, maps, objects, algorithms, circuits, implementations, snapshots):
    """Join by permanent IDs once, retaining every realization of an algorithm with multiple circuits."""
    checker = frontier.database_module(database, "circuits") if circuits else None
    maps = {r["id"]: r for r in maps}
    objects = {r["id"]: r for r in objects}
    algorithms = {r["id"]: r for r in algorithms}
    bindings = defaultdict(list)
    for impl in implementations:
        if impl.get("lifecycle", {}).get("status", "active") == "active":
            bindings[impl.get("circuit") or impl["algorithm"]].append(impl)
    rows, info, covered = [], {}, set()
    math, details = pages.MathML(), {}
    symbols, forms = pages.MathML(), {}

    def formula(tex):
        if tex not in forms:
            forms[tex] = symbols(tex)
        return tex

    def add(record, algorithm, program=None, **fields):
        mapping = maps[algorithm["map"]]
        map_id = mapping["id"]
        if map_id not in info:
            info[map_id] = map_info(mapping, objects, formula)
        kind = "circuits" if program is not None else "algorithms"
        path = f'catalogue/{kind}/{record["slug"]}/'
        if path + "index.html" not in documents:
            details[path + "index.html"] = detail(record, mapping, algorithm, program, math)
        if program is not None:
            fields["algorithmName"] = algorithm["name"]
        impls = bindings[record["id"]]
        row = dict(id=record["id"], name=record["name"], algorithm=algorithm["id"], mapId=map_id, path=path,
                   direct=bool(re.search(r"\bdirect\b", record["slug"])),
                   terms=" ".join([algorithm["name"], record["slug"], *algorithm.get("aliases", []),
                                   *algorithm.get("tags", []), *(i["id"] for i in impls)]), **fields)
        if any("Python" in i.get("bindings", []) or i["language"] == "Python" or
               any(e.get("language") == "Python" for e in i.get("entry_points", [])) for i in impls):
            row["python"] = True
        native = sorted(i["id"] for i in impls if any(
            e.get("module") == "opentanuki_kernels" and e.get("function") == "apply"
            for e in i.get("entry_points", [])))
        if native:
            row["native"] = native[0]
        rows.append(row)

    for record, path in circuits:
        algorithm = algorithms[record["algorithm"]]
        covered.add(algorithm["id"])
        text = (path.parent / record["file"]).read_text(encoding="utf-8")
        program = checker.parse(text)
        a = checker.analyze(program)
        total = a.products + a.additions_and_subtractions + a.scalar_multiplications + a.divisions
        add(record, algorithm, text, inputs=[len(group) for group in program.inputs], output=len(program.outputs),
            ops=total, products=a.products, additions=a.additions_and_subtractions, scalings=a.scalar_multiplications,
            divisions=a.divisions, depth=a.depth, bilinear=a.bilinear)

    for key, algorithm in algorithms.items():
        if key not in covered:
            add(algorithm, algorithm, method=algorithm["definition"]["type"].replace("-", " "))

    measurements.attach(rows, info, snapshots)
    for formula_item in math.formulas + symbols.formulas:
        formula_item["fallback"] = True
    documents.update(math.finish(details))
    return dict(rows=rows, maps=info, forms=symbols.finish(forms))


def feed(data):
    notes = ""
    if any(m.get("benchmark") for m in data["maps"].values()):
        notes = """<details class="bench"><summary>Benchmark details</summary>
<p>Times are medians per evaluation. Speedup compares each method with its map’s direct circuit
at the same input and output sizes and batch size. Maximum relative error excludes zero reference outputs.
For maps without data at the selected batch size, cards show operation counts.
Badges use each map’s reference batch, even when viewing another batch.
Python calls use the proposed <code>import opentanuki as ot</code> interface.</p>
<label>Batch size <select id="batch"></select></label>
<div id="profiles"></div></details>"""
    return f"""<section class="hero results-head">
<h1>Algorithms and circuits</h1>
<div class="result-search">
<form class="search" action="./" method="get" role="search">
<label class="sr-only" for="q">Search algorithms and circuits</label>
<input id="q" type="search" name="q" autocomplete="off" placeholder="Map, ID, or 28 ops" aria-controls="search-results">
<button type="submit">Search</button></form>
<div class="search-results" id="search-results" hidden></div></div></section>
<noscript>Search requires JavaScript. <a href="../catalogue/">Browse the catalogue</a></noscript>
<section id="feed" aria-label="Algorithms and circuits">
<div class="result-controls algorithm-controls"><span id="found" role="status"></span>
<label>Sort by <select id="sort"><option value="map">Map</option><option value="ops">Operations</option>
<option value="products">Products</option><option value="time">Time</option><option value="error">Max error</option></select></label>
<label>Per page <select id="size"><option>10</option><option>25</option><option>50</option><option>100</option></select></label></div>
{notes}
<div id="circuits"><ol id="result-list"></ol><span class="sr-only" role="status"></span></div>
<nav id="result-pages" aria-label="Algorithms and circuits pages"></nav>
</section>
<script src="../assets/algorithm-cards.js"></script><script src="../assets/algorithms-index.js"></script><script src="../assets/algorithms.js"></script>
<script src="../assets/copy-call.js"></script>"""


def sections(payload, documents=None):
    """Render static articles with the same module used by the interactive directory."""
    run = subprocess.run(["node", str(ROOT / "tools/render_cards.cjs")], input=payload, capture_output=True,
                         encoding="utf-8")
    if run.returncode:
        raise SystemExit(run.stderr)
    rendered = json.loads(run.stdout)
    if documents is not None:
        for path, panel in rendered["panels"].items():
            if documents[path].count(circuit_pages.PANEL) != 1:
                raise ValueError(f"Missing or duplicate program sidebar in {path}")
            documents[path] = documents[path].replace(circuit_pages.PANEL, panel)
    return rendered["sections"]


def publish(out, database, documents, maps, objects, algorithms, circuits, implementations, snapshots):
    data = index(database, documents, maps, objects, algorithms, circuits, implementations, snapshots)
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    (out / "assets/algorithms-index.js").write_text("window.ALGORITHMS_INDEX=" + payload + ";\n", encoding="utf-8")
    documents["algorithms/index.html"] = page("Algorithms and circuits", feed(data), "algorithms", False, root="../")
    return sections(payload, documents)
