"""Build a searchable directory from the catalogue, with one entry per circuit or standalone algorithm."""

from html import escape
import json
import re

import frontier
from layout import page
import pages
import quaternion_cards as quaternion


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
        body += '<section><h2>Circuit program</h2>'
        if condition:
            body += f'<p>{pages.title_html(condition, math)}</p>'
        body += f'<pre class="table-scroll"><code>{escape(program)}</code></pre></section>'
    return page(record["name"], body + "</article>", "algorithms", False, root="../../../")


def entry(record, algorithm, mapping, objects):
    owner = mapping["definition"].get("object") or next(
        (s["object"] for s in mapping["inputs"] if s.get("object")), pages.algebra_of(mapping))
    obj = objects.get(owner, {})
    kind = "algorithms" if record["id"] == algorithm["id"] else "circuits"
    return dict(id=record["id"], name=record["name"], algorithm=algorithm["id"],
                map=mapping["name"], object=obj.get("name", ""), mapId=mapping["id"],
                path=f'catalogue/{kind}/{record["slug"]}/', mapPath=f'catalogue/maps/{mapping["slug"]}/',
                terms=" ".join([algorithm["name"], mapping["slug"], record["slug"], obj.get("id", ""),
                                *mapping.get("aliases", []), *obj.get("aliases", []),
                                *algorithm.get("aliases", []), *algorithm.get("tags", [])]))


def measured_cards(snapshot, record, counts):
    """Render the same card as the map article, once per available batch size."""
    key = record["id"]
    direct = quaternion.ordered(snapshot)[0]
    row = snapshot["circuits"][key]
    default = str(snapshot["profile"]["batch"])
    batches = {default: {k: v["median_ns"] for k, v in snapshot["circuits"].items()},
               **snapshot.get("other_batches_ns", {})}
    return dict(direct=key == direct, error=row["max_relative"], implementation=row["implementation"],
                times={batch: times[key] for batch, times in batches.items()},
                cards={batch: quaternion.card(record, counts, dict(row, median_ns=times[key]),
                                              times[direct], "../catalogue/") for batch, times in batches.items()})


def index(database, documents, maps, objects, algorithms, circuits, snapshot):
    checker = frontier.database_module(database, "circuits") if circuits else None
    maps = {r["id"]: r for r in maps}
    objects = {r["id"]: r for r in objects}
    algorithms = {r["id"]: r for r in algorithms}
    rows, covered = [], set()
    math = pages.MathML()
    details = {}

    def dimension(space):
        obj = objects.get(space.get("object"), {})
        return pages.dimension_text(space.get("dimension", obj.get("dimension"))) or "?"

    def add(row, record, algorithm, mapping, program=None):
        target = row["path"] + "index.html"
        if target not in documents:
            details[target] = detail(record, mapping, algorithm, program, math)
        rows.append(row)

    for record, path in circuits:
        algorithm = algorithms[record["algorithm"]]
        mapping = maps[algorithm["map"]]
        covered.add(algorithm["id"])
        row = entry(record, algorithm, mapping, objects)
        text = (path.parent / record["file"]).read_text(encoding="utf-8")
        program = checker.parse(text)
        a = checker.analyze(program)
        # Use the quaternion article's convention and count quotients and reciprocals once each.
        row.update(inputs=[len(group) for group in program.inputs], output=len(program.outputs),
                   ops=a.products + a.additions_and_subtractions + a.scalar_multiplications + a.divisions,
                   products=a.products, additions=a.additions_and_subtractions, scalings=a.scalar_multiplications,
                   divisions=a.divisions, depth=a.depth,
                   direct=bool(re.search(r"\bdirect\b", record["slug"])))
        if snapshot and record["id"] in snapshot["circuits"]:
            row.update(measured_cards(snapshot, record, row))
        add(row, record, algorithm, mapping, text)

    for key, algorithm in algorithms.items():
        if key in covered:
            continue
        mapping = maps[algorithm["map"]]
        row = entry(algorithm, algorithm, mapping, objects)
        row.update(inputs=[dimension(s) for s in mapping["inputs"]], output=dimension(mapping["output"]),
                   method=algorithm["definition"]["type"].replace("-", " "))
        add(row, algorithm, algorithm, mapping)

    for formula in math.formulas:
        formula["fallback"] = True
    documents.update(math.finish(details))
    return rows


def feed(snapshot):
    notes = ""
    if snapshot:
        p = snapshot["profile"]
        sizes = sorted([p["batch"], *map(int, snapshot.get("other_batches_ns", {}))])
        options = "".join(f'<option value="{n}"{" selected" if n == p["batch"] else ""}>{n:,}</option>' for n in sizes)
        notes = f"""<details class="bench"><summary>Benchmark details</summary>
<p>Quaternion timings are medians per pair on {escape(snapshot['processor'])} · {p['backend'].upper()} ·
{p['dtype']} · row layout. Speedup compares each circuit with direct multiplication at the same batch size.
Max error is the largest relative Euclidean error observed across {snapshot['cases']:,} test cases with
zero reference outputs excluded from the relative error. Python calls use the proposed
<code>import opentanuki as ot</code> interface.</p>
<label>Batch size <select id="batch">{options}</select></label>
<a href="https://github.com/opentanuki/kernels/tree/{snapshot['kernels_revision']}">Kernels source ↗</a></details>"""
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
<script src="../assets/algorithms-index.js"></script><script src="../assets/algorithms.js"></script>
<script src="../assets/quaternion-cards.js"></script>"""


def publish(out, database, documents, maps, objects, algorithms, circuits, snapshot):
    rows = index(database, documents, maps, objects, algorithms, circuits, snapshot)
    # Reuse the small decorative network symbol instead of copying the SVG for every row.
    data = dict(rows=rows, glyph=quaternion.glyph(9))
    (out / "assets/algorithms-index.js").write_text(
        "window.ALGORITHMS_INDEX=" + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n",
        encoding="utf-8")
    documents["algorithms/index.html"] = page("Algorithms and circuits", feed(snapshot), "algorithms", False, root="../")
