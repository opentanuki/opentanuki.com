"""Build a searchable directory from the catalogue, with one entry per circuit or standalone algorithm."""

from collections import defaultdict
from html import escape
import json
import re
import subprocess

import circuit_pages
import frontier
import incremental
from layout import ROOT, page
import measurements
import pages
import python_calls


def definition_html(algorithm, record, math):
    """Render the same explanation on program pages and below interactive drawings."""
    definition = algorithm.get("definition", {})
    body = pages.paragraphs(definition.get("description", ""), math, None)
    expression = definition.get("expression")
    if isinstance(expression, str):
        body += f'<div class="display">{math(expression, display=True)}</div>'
    condition = record.get("nonvanishing", {}).get("description")
    if condition:
        body += "<h3>Nonvanishing condition</h3>" + pages.paragraphs(condition, math, None)
    return f'<section class="algorithm-definition"><h2>Algorithm {algorithm["id"]}</h2>{body}</section>'


def detail(record, mapping, algorithm, program, math):
    """A local detail page for records without a circuit viewer."""
    kind = "Circuit" if program is not None else "Algorithm"
    name = pages.title_html(record["name"], math)
    summary = pages.title_html(record.get("summary", ""), math)
    body = f"""<article class="article">
<nav class="crumbs" aria-label="Breadcrumb"><a href="../../../algorithms/">Algorithms and circuits</a> ›
<a href="../../maps/{mapping['slug']}/">{escape(mapping['name'])}</a> › {record['id']}</nav>
<h1>{name}</h1><p class="record-id">{kind} {record['id']}</p><p>{summary}</p>
{definition_html(algorithm, record, math)}"""
    if program is not None:
        body += circuit_pages.PANEL + '<section><h2>Circuit program</h2>'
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


PROGRAMS = incremental.Store("programs")


def program_counts(checker, version, text):
    """The shape and operation counts of a circuit program, computed once per program text and checker version."""
    key = incremental.digest(version, text)
    counts = PROGRAMS.get(key)
    if counts is None:
        program = checker.parse(text)
        a = checker.analyze(program)
        counts = dict(inputs=[len(group) for group in program.inputs], output=len(program.outputs),
                      ops=a.products + a.additions_and_subtractions + a.scalar_multiplications + a.divisions,
                      products=a.products, additions=a.additions_and_subtractions,
                      scalings=a.scalar_multiplications, divisions=a.divisions, depth=a.depth, bilinear=a.bilinear)
        PROGRAMS.put(key, counts)
    return dict(counts, inputs=list(counts["inputs"]))


RING_TYPES = ("commutative-ring", "commutative-unital-ring", "field", "ring", "unital-ring")


def family_parameters(mapping):
    """The parameters that choose a member of a family map: every parameter except its scalars."""
    base = mapping.get("base_ring")
    return [k for k, v in (mapping.get("parameters") or {}).items()
            if k != base and not (isinstance(v, dict) and v.get("type") in RING_TYPES)]


def fixed_values(record):
    """The parameter values a record fixes: its parameters, and each assumption that a parameter equals a value."""
    values = {a["parameter"]: a["value"] for a in record.get("assumptions") or []
              if a.get("predicate") == "equal" and "parameter" in a and "value" in a}
    return {**values, **(record.get("parameters") or {})}


# the exact costs a card shows for an algorithm without a circuit, by measure: total operations, products, additions,
# and tensor rank, each given by a number or by a formula in the map's parameters
CARD_COSTS = {"MEAS000006": "ops", "MEAS000003": "products", "MEAS000004": "additions", "MEAS000001": "rank"}


def cost_formulas(algorithm):
    """The TeX of each exact cost on the algorithm's card, from the first exact cost recorded under each measure."""
    out = {}
    for cost in algorithm.get("costs") or []:
        key = CARD_COSTS.get(cost["measure"]["id"])
        if key is None or key in out or cost["relation"] != "exact":
            continue
        value = cost["value"]
        if isinstance(value, int):
            tex = str(value)
        elif isinstance(value, dict) and "expression" in value:
            tex = value.get("latex") or value["expression"].replace("*", r" \cdot ")
        else:
            continue
        # a cost that holds only from some size on says so, as in (n >= 2)
        limits = [rf"{a['parameter']} \ge {a['value']}" for a in cost.get("assumptions") or []
                  if a.get("predicate") == "at-least" and "parameter" in a]
        out[key] = tex + (rf"\;\;({', '.join(limits)})" if limits else "")
    return out


def plain(value):
    return value.get("literal") if isinstance(value, dict) and "literal" in value else value


def instance_words(values):
    return ", ".join(f"{k} = {plain(v)}" for k, v in sorted(values.items()))


def instance_slug(values):
    text = "-".join(f"{k}{plain(v)}" for k, v in sorted(values.items()))
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", str(text).lower())).strip("-")


def regroup(rows, info, maps, params, describe):
    """Show on a family map's page only its general algorithms, whose parameters stay free. A circuit or algorithm
    that fixes the family's parameters to a member with a map of its own repeats what that member's page shows, so
    it is listed nowhere, while one for an instance without a map goes to a generated page for the instance. Rows are
    marked hidden or moved within the list in place. Returns the instance pages and, for each family, the member maps
    and instance pages it links to."""
    members = {}
    for mid, m in maps.items():
        for rel in m.get("relationships") or []:
            family = maps.get(rel.get("map"))
            if not family:
                continue
            free = family_parameters(family)
            values = {k: v for k, v in (rel.get("bindings") or {}).items() if k in free}
            if values and all(isinstance(v, (int, str)) for v in values.values()):
                members[(family["id"], json.dumps(values, sort_keys=True))] = mid
    slugs = {m["slug"] for m in maps.values()}
    instances, listed = {}, defaultdict(dict)
    for row in rows:
        family = maps.get(row["mapId"])
        free = family_parameters(family) if family else []
        values = {k: v for k, v in params.get(row["id"], {}).items() if k in free and v is not None}
        if not values:
            continue
        member = members.get((family["id"], json.dumps({k: plain(v) for k, v in values.items()}, sort_keys=True)))
        if member:
            row["hidden"] = True
            row["memberSlug"] = maps[member]["slug"]
            continue
        key = f'{family["id"]}~{instance_slug(values)}'
        if key not in instances:
            slug = f'{family["slug"]}-{instance_slug(values)}'
            if slug in slugs:
                slug += "-instance"
            name = f'{family["name"]}, {instance_words(values)}'
            instances[key] = dict(family=family["id"], familyName=family["name"], familySlug=family["slug"],
                                  slug=slug, name=name, words=instance_words(values))
            info[key] = dict(info[family["id"]], name=name, slug=slug, definitionSlug=family["slug"])
            listed[family["id"]][key] = (name, slug)
        row["mapId"] = key
    # every family links to its members' pages, whether or not a circuit named them
    for (family, _), member in members.items():
        listed[family][member] = (maps[member]["name"], maps[member]["slug"])
    return {"pages": instances, "listed": {k: sorted(v.values()) for k, v in listed.items()}}


def index(database, documents, maps, objects, algorithms, circuits, implementations, snapshots, api=None):
    """Join by permanent IDs once, retaining every realization of an algorithm with multiple circuits."""
    checker = frontier.database_module(database, "circuits") if circuits else None
    checker_version = incremental.code_version(database / "tools" / "circuits.py") if circuits else None
    maps = {r["id"]: r for r in maps}
    objects = {r["id"]: r for r in objects}
    algorithms = {r["id"]: r for r in algorithms}
    bindings = defaultdict(list)
    for impl in implementations:
        if impl.get("lifecycle", {}).get("status", "active") == "active":
            bindings[impl.get("circuit") or impl["algorithm"]].append(impl)
    eligible = python_calls.eligible(api, maps, bindings)
    rows, info, covered = [], {}, set()
    params = {}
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
        key = path + "index.html"
        if key in documents:
            details[key] = f'<article class="article">{definition_html(algorithm, record, math)}</article>'
        else:
            details[key] = detail(record, mapping, algorithm, program, math)
        if program is not None:
            fields["algorithmName"] = algorithm["name"]
        impls = bindings[record["id"]]
        params[record["id"]] = {**fixed_values(algorithm), **fixed_values(record)}
        row = dict(id=record["id"], name=record["name"], algorithm=algorithm["id"], mapId=map_id, path=path,
                   direct=bool(re.search(r"\bdirect\b", record["slug"])),
                   terms=" ".join([algorithm["name"], record["slug"], *algorithm.get("aliases", []),
                                   *algorithm.get("tags", []), *(i["id"] for i in impls)]), **fields)
        matches = eligible.get((map_id, algorithm["id"], record["id"]), set())
        if matches:
            row["python"] = True
        native = sorted(i["id"] for i in impls if i["id"] in matches and any(
            e.get("module") == "opentanuki_kernels" and e.get("function") == "apply"
            for e in i.get("entry_points", [])))
        if native:
            row["native"] = native[0]
        rows.append(row)

    for record, path in circuits:
        algorithm = algorithms[record["algorithm"]]
        covered.add(algorithm["id"])
        text = (path.parent / record["file"]).read_text(encoding="utf-8")
        # a circuit that computes its map only on a restricted input domain carries that domain to its benchmark
        domain = (record.get("input_domain") or {}).get("description")
        add(record, algorithm, text, **program_counts(checker, checker_version, text), **({"domain": domain} if domain else {}))

    for key, algorithm in algorithms.items():
        # an algorithm without circuits gets its own card; so does a general algorithm of a family map (no family
        # parameter fixed), whose circuits are all for single members and are shown on those members' pages
        family = maps.get(algorithm["map"])
        free = family_parameters(family) if family else []
        general = bool(free) and not any(k in free for k in fixed_values(algorithm))
        if key not in covered or general:
            costs = cost_formulas(algorithm)
            add(algorithm, algorithm, method=algorithm["definition"]["type"].replace("-", " "),
                **({"formulas": {k: formula(tex) for k, tex in costs.items()}} if costs else {}))

    sources = {i["id"]: (i.get("source") or {}).get("path", "") for i in implementations}
    measurements.attach(rows, info, snapshots, sources)
    instances = regroup(rows, info, maps, params, lambda m: map_info(m, objects, formula))
    for formula_item in math.formulas + symbols.formulas:
        formula_item["fallback"] = True
    # The viewer has its own math collector. Finish the explanation before inserting it.
    for key, html in math.finish(details).items():
        if key in documents:
            documents[key] = documents[key].replace(circuit_pages.DEFINITION, html)
        else:
            documents[key] = html
    forms = symbols.finish(forms)
    # Family specializations have permanent circuit URLs even when a named member
    # replaces their directory cards. Give those URLs the same panel before pruning profiles.
    hidden = [r for r in rows if r.get("hidden") and "ops" in r]
    if hidden:
        maps_used = {r["mapId"]: info[r["mapId"]] for r in hidden}
        sections(json.dumps(dict(rows=hidden, maps=maps_used, forms=forms)), documents)
    rows = [r for r in rows if not r.get("hidden")]
    measurements.keep_used_benchmarks(rows, info)
    return dict(rows=rows, maps=info, forms=forms, instances=instances)


def feed(data):
    notes = ""
    if any(m.get("benchmarks") for m in data["maps"].values()):
        notes = """<details class="bench"><summary>Benchmark details</summary>
<p>Times are medians per evaluation. Each instance of a map and each restricted input domain is measured
on its own, and badges compare a method only with the methods measured with it.
Speedup compares each method with the direct circuit measured with it at the same input and output sizes and batch size.
Maximum relative error excludes zero reference outputs.
For maps without data at the selected batch size, cards show operation counts.
Badges use the reference batch of each measurement, even when viewing another batch.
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


def publish(out, database, documents, maps, objects, algorithms, circuits, implementations, snapshots, api=None):
    data = index(database, documents, maps, objects, algorithms, circuits, implementations, snapshots, api)
    instances = data.pop("instances")
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    incremental.write(out / "assets/algorithms-index.js", "window.ALGORITHMS_INDEX=" + payload + ";\n")
    documents["algorithms/index.html"] = page("Algorithms and circuits", feed(data), "algorithms", False, root="../")
    found = sections(payload, documents)
    with_cards = {data["maps"][key]["slug"] for key in found}

    def link(slug):
        return f'../{escape(slug)}/' + ("#circuits" if slug in with_cards else "")

    for key, inst in instances["pages"].items():
        body = (f'<section class="hero"><p class="breadcrumb"><a href="../{escape(inst["familySlug"])}/">'
                f'{escape(inst["familyName"])}</a></p><h1>{escape(inst["name"])}</h1>'
                f'<p>The circuits and algorithms of {escape(inst["familyName"].lower())} for '
                f'{escape(inst["words"])}. General algorithms for every member are on the '
                f'<a href="{link(inst["familySlug"])}">family page</a>.</p></section>'
                + found.get(key, ""))
        documents[f'catalogue/maps/{inst["slug"]}/index.html'] = page(inst["name"], body, "catalogue", False,
                                                                       root="../../../")
    for family, entries in instances["listed"].items():
        items = "".join(f'<li><a href="{link(slug)}">{escape(name)}</a></li>' for name, slug in entries)
        found[family] = found.get(family, "") + (
            '<section id="members"><h2>Members</h2>'
            '<p>Each member has a page listing any known circuits and algorithms.</p>'
            f'<ul class="member-list">{items}</ul></section>')
    return found
