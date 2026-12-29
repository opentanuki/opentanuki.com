"""Build the results feed from the same database selection as the map pages."""

from datetime import datetime, timezone
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import quote

import cayley_dickson
import exponent
import frontier
from layout import page
import pages

# the research pages drawn from question records: each question's folder under results/ and the title of its page
PROJECTS = {frontier.QUESTION: ("tensor-nonadditivity", "Tensor nonadditivity frontier"),
            exponent.QUESTION: ("matrix-multiplication-exponent", "Exponent of matrix multiplication")}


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
    (out / "assets/results-index.js").write_text("window.RESULTS_INDEX=" + json.dumps(
        index, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
    # the research pages are drawn from the question and theorem records, and each typesets its own formulas
    documents = [("results", page("Results", feed(has_table), "results", False, root="../"))]
    for module in (frontier, exponent):
        slug, title = PROJECTS[module.QUESTION]
        body, math_ = module.page_body(database, data, references, release)
        documents.append((f"results/{slug}", math_.finish({"page": page(title, body, "results", False,
                                                                         root="../../")})["page"]))
    # the featured page of the Cayley-Dickson results is drawn from the result records of its three maps
    body, math_ = cayley_dickson.page_body(database, data, references, release)
    documents.append((f"results/{cayley_dickson.SLUG}", math_.finish({"page": page(
        cayley_dickson.TITLE, body, "results", False, root="../../")})["page"]))
    # each page is the index of its own folder, so that its address is results/ rather than a file
    for name, text in documents:
        (out / name).mkdir(parents=True, exist_ok=True)
        (out / name / "index.html").write_text(text, encoding="utf-8")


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
<a class="project-card" href="matrix-multiplication-exponent/">
<svg viewBox="0 0 106 68" aria-hidden="true" fill="none" stroke-width="1.6" stroke-linejoin="round">
<path d="M6 8V62H100" stroke="var(--line-strong)"/>
<path d="M12 14H30V24H48V36H62V40H80V42H88" stroke="var(--heading)"/>
<path d="M88 42V54H98" stroke="var(--orange)" stroke-dasharray="3 2"/>
<g fill="var(--heading)" stroke="none"><circle cx="12" cy="14" r="2.4"/><circle cx="30" cy="24" r="2.4"/>
<circle cx="48" cy="36" r="2.4"/><circle cx="62" cy="40" r="2.4"/><circle cx="80" cy="42" r="2.4"/></g>
<circle cx="88" cy="54" r="2.4" fill="var(--panel)" stroke="var(--orange)"/></svg>
<span>Exponent of matrix multiplication<small>How fast can two matrices be multiplied?</small></span></a>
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
