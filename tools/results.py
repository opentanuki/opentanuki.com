"""Build the results feed from the same database selection as the map pages."""

from datetime import datetime, timezone
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import quote

from layout import page
import pages


def additions(database):
    """First commit adding each result, independent of later edits and checkout times."""
    if not (database / ".git").exists():
        return {}
    try:
        if subprocess.check_output(["git", "rev-parse", "--is-shallow-repository"],
                                   cwd=database, text=True).strip() == "true":
            return {}
        log = subprocess.check_output(
            ["git", "log", "--no-renames", "--diff-filter=A", "--format=@%ct", "--name-only", "--", "results"],
            cwd=database, text=True, stderr=subprocess.DEVNULL)
    except (OSError, subprocess.CalledProcessError):
        return {}
    times = {}
    for line in log.splitlines():
        if line.startswith("@"):
            instant = int(line[1:])
        elif line.startswith("results/"):
            path = Path(line)
            key = path.parent.name if path.stem == "result" else path.stem
            times[key] = instant
    return times


def credit(people):
    names = [person.get("name") or " ".join(filter(None, (person.get("given"), person.get("family"))))
             or person.get("handle", "") for person in people]
    return ", ".join(filter(None, names))


def proof_url(citation, reference):
    repo = reference.get("repository", {})
    url = repo.get("url", "")
    rev = citation.get("revision") or repo.get("revision")
    if url.startswith("https://github.com/") and rev and citation.get("path"):
        return (url.rstrip("/").removesuffix(".git") + "/blob/" + quote(rev, safe="") +
                "/" + quote(citation["path"]))
    direct = citation.get("url", "")
    return direct if direct.startswith(("https://", "http://")) else ""


def entry(record, maps, refs, graphs, dates, origins, formula):
    key = record["id"]
    mapping = maps[record["map"]]
    statement = record.get("statement") or key
    instant = dates.get(key)
    date = datetime.fromtimestamp(instant, timezone.utc).date().isoformat() if instant else ""
    author = credit(record.get("contributors", []))
    label = "Contributed by"
    proof, paper, formalizers = "", None, ""
    for evidence in record.get("evidence", []):
        citation = evidence.get("citation", {})
        source = refs.get(citation.get("reference"), {})
        if evidence["role"] == "formalization" and not proof:
            proof = proof_url(citation, source)
            formalizers = credit(source.get("authors", [])) or formalizers
        if evidence["role"] in ("proof", "source") and source.get("type") in (
                "journal-article", "conference-paper", "preprint", "book", "book-chapter", "thesis", "technical-report"):
            paper = paper or source
    if not author and paper:
        author, label = credit(paper.get("authors", [])), "Source"
    if not author:
        author, label = formalizers, "Formalization"
    origin = origins.get(key, "literature" if paper else "")
    graph = graphs.get(key)
    graph_url = f"../{quote(graph[0])}/#node-{quote(graph[1])}" if graph else ""
    # Store each formula once, even if thousands of statements share it.
    parts = re.split(r"(\$\$.*?\$\$|\$[^$]+\$)", statement, flags=re.S)
    for i in range(1, len(parts), 2):
        tex = parts[i].strip("$").strip()
        parts[i] = formula.setdefault(tex, len(formula))
    return dict(id=key, parts=parts, map=mapping["name"], slug=mapping["slug"], date=date,
                origin=origin, proof=proof, graph=graph_url, credit=author, label=label)


def publish(out, database, data, references, settings, has_table):
    maps = {m["id"]: m for m in data["maps"] if not m.get("preview")}
    refs = {p["id"]: p for p in references}
    dates = additions(database)
    origins = settings.get("result_origins") or {}
    ordered = sorted(data["results"], key=lambda r: (dates.get(r["id"], 0), int(r["id"][1:])), reverse=True)
    formula = {}
    rows = [entry(r, maps, refs, data["graphs"], dates, origins, formula) for r in ordered]
    math = pages.MathML()
    tokens = {tex: math(tex) for tex in formula}
    for item in math.formulas:
        item["fallback"] = True
    rendered = math.finish(tokens)
    index = dict(rows=rows, tex=list(formula), math=list(rendered.values()))
    (out / "assets/results-index.js").write_text("window.RESULTS_INDEX=" + json.dumps(
        index, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
    (out / "results.html").write_text(page("Results", feed(has_table), "results", False), encoding="utf-8")
    (out / "tensor-nonadditivity.html").write_text(page(
        "Tensor nonadditivity frontier", FRONTIER, "results", False), encoding="utf-8")


FRONTIER = """<article class="article">
<nav class="crumbs"><a href="results.html">Results</a> › Research projects</nav>
<header class="article-head"><h1>Tensor nonadditivity frontier</h1></header>
<p>Can two independent bilinear maps be computed together with fewer products than they require separately?</p>
<p>The tensor rank of a bilinear map is the smallest number of products of linear forms needed to evaluate it.
The direct sum of two maps evaluates both on separate inputs and returns both outputs.
Computing them separately gives an upper bound on the rank of their direct sum.</p>
<p>The frontier concerns the smallest examples where that bound is strict.
To compare examples, fix the field and record the dimensions and ranks of the two summands,
together with the best upper bound for the direct sum.</p>
<p><a href="https://github.com/algebraity/tensor-nonadditivity">Project repository ↗</a></p>
</article>"""


def feed(has_table):
    groups = """<a class="project-card" href="periodic-table.html">
<svg viewBox="0 0 106 68" aria-hidden="true">""" + "".join(
        f'<rect x="{4+12*x}" y="{4+12*y}" width="9" height="9" rx="1" fill="{color}"/>'
        for y, line in enumerate(["1      1", "12  2233", "12222233", "12222233", "  333333"])
        for x, color in enumerate({"1": "var(--heading)", "2": "var(--accent)", "3": "var(--teal)"}.get(c)
                                  for c in line) if color) + """</svg>
<span>Classification of finite simple groups<small>Explore the periodic table and Lean proofs</small></span></a>"""
    return f"""<section class="hero results-head">
<h1>Results</h1>
<div id="projects" aria-label="Research projects">
{groups if has_table else ""}
<a class="project-card" href="tensor-nonadditivity.html">
<svg viewBox="0 0 106 68" aria-hidden="true" fill="none" stroke-width="1.6" stroke-linejoin="round">
<g stroke="var(--accent)" fill="var(--accent-soft)"><path d="M5 15 21 4 51 4 51 31 35 42 5 42Z"/>
<path d="M5 15H35V42M35 15 51 4"/></g>
<g stroke="var(--heading)" fill="#e3ca911a"><path d="M45 37 61 26 93 26 93 53 77 64 45 64Z"/>
<path d="M45 37H77V64M77 37 93 26"/></g></svg>
<span>Tensor nonadditivity frontier<small>When can two maps share products?</small></span></a>
</div>
<div class="result-search">
<form class="search" action="results.html" method="get" role="search">
<label class="sr-only" for="q">Search result statements</label>
<input id="q" type="search" name="q" autocomplete="off" placeholder="Search result statements or IDs" aria-controls="search-results">
<button type="submit">Search</button></form>
<div class="search-results" id="search-results" hidden></div></div>
</section>
<noscript><a href="all.html">Browse all entries without JavaScript</a></noscript>
<section id="feed" aria-label="Results by date">
<div class="result-controls"><span id="found" role="status"></span>
<label>Per page <select id="size"><option>10</option><option>25</option><option>50</option><option>100</option></select></label></div>
<ol id="result-list"></ol>
<nav id="result-pages" aria-label="Results pages"></nav>
<p class="result-more"><a href="graphs.html">Proof graphs</a> · <a href="all.html">All entries</a></p>
</section>
<script src="assets/results-index.js"></script><script src="assets/results.js"></script>"""
