"""Build the results feed from the same database selection as the map pages."""

from datetime import datetime, timezone
from html import escape
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import quote

import cayley_dickson
import exponent
import frontier
import incremental
from layout import page
import matmul3x3
import pages

GRAPHS = Path(__file__).resolve().parents[2] / "proof-graphs" / "graphs"


# the research pages drawn from question records: each question's folder under results/ and the title of its page
PROJECTS = {frontier.QUESTION: ("tensor-nonadditivity", "Tensor nonadditivity frontier"),
            exponent.QUESTION: ("matrix-multiplication-exponent", "Exponent of matrix multiplication")}


def graph_index():
    """Each proof graph's slug, title, and the set of catalogue records that its nodes name."""
    index = {}
    for manifest in sorted(GRAPHS.glob("*/manifest.json")):
        # only graphs whose pages are built can be linked
        if not (GRAPHS.parent / "build" / manifest.parent.name / "index.html").is_file():
            continue
        data = json.loads(manifest.read_text(encoding="utf-8"))
        index[manifest.parent.name] = (data["title"], {k for n in data["nodes"] for k in n.get("catalogue", [])})
    return index


# Graphs that a research page shows although no node names its records: the nodes of the nonadditivity graph cannot
# yet name theorem and question records, which the proof graph tool's identifier pattern does not accept.
NAMED_GRAPHS = {frontier.QUESTION: ("tensor-rank-nonadditivity",)}


def with_graphs(body, graphs, reference=None, named=()):
    """The page body with links, before the end of its article, to every proof graph with a node that names a result
    on the page, or names the formalization the page presents, and to the graphs it names; unchanged when none."""
    keys = set(re.findall(r"\bR\d{6}\b", body)) | ({reference} if reference else set())
    found = sorted((title, slug) for slug, (title, named_keys) in graphs.items()
                   if named_keys & keys or slug in named)
    if not found:
        return body
    items = "".join(f'<li><a href="../../graphs/{quote(slug)}/">{escape(title)}</a></li>' for title, slug in found)
    section = ('<section id="proof-graphs"><h2>Proof graphs</h2><p>The proof graphs below show the Lean proofs of '
               f'these results, with every statement and definition they rest on.</p><ul>{items}</ul></section>')
    return body.replace("</article>", section + "\n</article>", 1)


def additions(database):
    """First commit adding each result, independent of later edits and checkout times."""
    if not (database / ".git").exists():
        return {}
    try:
        if subprocess.check_output(["git", "rev-parse", "--is-shallow-repository"],
                                   cwd=database, text=True).strip() == "true":
            return {}
        log = incremental.git_log(database, "--no-renames", "--diff-filter=A", "--format=@%ct", "--name-only",
                                  "--", "results")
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
    # relative to the site root, which the feed script prefixes
    graph_url = f"graphs/{quote(graph[0])}/#node-{quote(graph[1])}" if graph else ""
    # Store each formula once, even if thousands of statements share it.
    parts = re.split(r"(\$\$.*?\$\$|\$[^$]+\$)", statement, flags=re.S)
    for i in range(1, len(parts), 2):
        tex = parts[i].strip("$").strip()
        parts[i] = formula.setdefault(tex, len(formula))
    return dict(id=key, parts=parts, map=mapping["name"], slug=mapping["slug"], date=date,
                origin=origin, proof=proof, graph=graph_url, credit=author, label=label)


def publish(out, database, data, references, settings, has_table, release=False):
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
    incremental.write(out / "assets/results-index.js", "window.RESULTS_INDEX=" + json.dumps(
        index, ensure_ascii=False, separators=(",", ":")) + ";\n")
    # the research pages are drawn from the question and theorem records, and each typesets its own formulas
    documents = [("results", page("Results", feed(has_table), "results", False, root="../"))]
    graphs = graph_index()
    for module in (frontier, exponent):
        slug, title = PROJECTS[module.QUESTION]
        body, math_ = module.page_body(database, data, references, release)
        # the exponent page collects results proved elsewhere, so only the pages of results proved here link graphs
        if module is frontier:
            body = with_graphs(body, graphs, named=NAMED_GRAPHS.get(module.QUESTION, ()))
        documents.append((f"results/{slug}", math_.finish({"page": page(title, body, "results", False,
                                                                         root="../../")})["page"]))
    # the featured pages of the Cayley-Dickson results and of the 3x3 tensor rank are drawn from result records
    for module in (cayley_dickson, matmul3x3):
        body, math_ = module.page_body(database, data, references, release)
        body = with_graphs(body, graphs, getattr(module, "REFERENCE", None))
        documents.append((f"results/{module.SLUG}", math_.finish({"page": page(
            module.TITLE, body, "results", False, root="../../")})["page"]))
    # each page is the index of its own folder, so that its address is results/ rather than a file
    for name, text in documents:
        incremental.write(out / name / "index.html", text)


def feed(has_table):
    groups = """<a class="project-card" href="periodic-table/">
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
<a class="project-card" href="tensor-nonadditivity/">
<svg viewBox="0 0 106 68" aria-hidden="true" fill="none" stroke-width="1.6" stroke-linejoin="round">
<g stroke="var(--accent)" fill="var(--accent-soft)"><path d="M5 15 21 4 51 4 51 31 35 42 5 42Z"/>
<path d="M5 15H35V42M35 15 51 4"/></g>
<g stroke="var(--heading)" fill="#e3ca911a"><path d="M45 37 61 26 93 26 93 53 77 64 45 64Z"/>
<path d="M45 37H77V64M77 37 93 26"/></g></svg>
<span>Tensor nonadditivity frontier<small>When can two maps share products?</small></span></a>
<a class="project-card" href="matrix-multiplication-3x3-tensor-rank/">
<svg viewBox="0 0 106 68" aria-hidden="true" fill="none" stroke-width="1.6" stroke-linejoin="round">
<g stroke="var(--heading)" fill="#e3ca911a"><rect x="8" y="12" width="12" height="12"/><rect x="20" y="12" width="12" height="12"/>
<rect x="32" y="12" width="12" height="12"/><rect x="8" y="24" width="12" height="12"/><rect x="20" y="24" width="12" height="12"/>
<rect x="32" y="24" width="12" height="12"/><rect x="8" y="36" width="12" height="12"/><rect x="20" y="36" width="12" height="12"/>
<rect x="32" y="36" width="12" height="12"/></g>
<path d="M55 25 65 35M65 25 55 35" stroke="var(--line-strong)"/>
<g stroke="var(--accent)" fill="var(--accent-soft)"><rect x="74" y="12" width="24" height="36"/></g>
<path d="M74 24H98M74 36H98" stroke="var(--accent)"/></svg>
<span>Tensor rank of 3×3 matrix multiplication<small>How many products do two 3×3 matrices need?</small></span></a>
<a class="project-card" href="cayley-dickson-multiplication/">
<svg viewBox="0 0 106 68" aria-hidden="true" fill="none" stroke-width="1.6" stroke-linecap="round">
<path d="M53 10 29 32M53 10 77 32M29 32 17 56M29 32 41 56M77 32 65 56M77 32 89 56" stroke="var(--line-strong)"/>
<g stroke="none"><circle cx="53" cy="10" r="4" fill="var(--heading)"/><circle cx="29" cy="32" r="3.4" fill="var(--accent)"/>
<circle cx="77" cy="32" r="3.4" fill="var(--accent)"/></g>
<g stroke="none" fill="var(--teal)"><circle cx="17" cy="56" r="2.8"/><circle cx="41" cy="56" r="2.8"/>
<circle cx="65" cy="56" r="2.8"/><circle cx="89" cy="56" r="2.8"/></g></svg>
<span>Cayley-Dickson multiplication<small>How fast can hypercomplex numbers be multiplied?</small></span></a>
</div>
<div class="result-search">
<form class="search" action="./" method="get" role="search">
<label class="sr-only" for="q">Search result statements</label>
<input id="q" type="search" name="q" autocomplete="off" placeholder="Search result statements or IDs" aria-controls="search-results">
<button type="submit">Search</button></form>
<div class="search-results" id="search-results" hidden></div></div>
</section>
<noscript><a href="../catalogue/all/">Browse all entries without JavaScript</a></noscript>
<section id="feed" aria-label="Results by date">
<div class="result-controls"><span id="found" role="status"></span>
<label>Per page <select id="size"><option>10</option><option>25</option><option>50</option><option>100</option></select></label></div>
<ol id="result-list"></ol>
<nav id="result-pages" aria-label="Results pages"></nav>
<p class="result-more"><a href="../graphs/">Proof graphs</a> · <a href="../catalogue/all/">All entries</a></p>
</section>
<script src="../assets/results-index.js"></script><script src="../assets/results.js"></script>"""
