"""The tensor nonadditivity frontier: a grid of pairs of summand ranks, built from a question record and the theorem
records that answer it.

Each tile of the grid is a range of ranks in each coordinate. A tile is additive when a theorem whose verdict is
holds contains the whole range, a counterexample when a theorem whose verdict is fails meets it, and possibly a
counterexample when a padded copy of a witness may lie in it without either. The ranges come from the theorems:
single ranks up to the edge of the additive region, then decades, then the edges of each counterexample and of its
witness. Under the release build only the theorems with a finished Lean proof take part.
"""

from html import escape
import importlib.util
import math as _math
import re
import sys
from urllib.parse import quote

import yaml

import pages

QUESTION = "QM000001"
VERDICTS = {"add": ("=", "Additive"), "counter": ("&lt;", "Counterexample"),
            "possible": ("&lt;?", "Possibly a counterexample"), "open": ("?", "Unknown")}
RELATIONS = {"at-most": (r"\le", "≤"), "at-least": (r"\ge", "≥"), "exactly": ("=", "=")}


def database_module(database, name):
    """A module of the database's tools, loaded by its path and registered for the modules that import it."""
    spec = importlib.util.spec_from_file_location(name, database / "tools" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def load(database, kind):
    """The active records of one type, stored as id.yml or slug.yml, or as kind.yml in a directory."""
    folder = database / f"{kind}s"
    paths = sorted(folder.glob("*.yml")) + sorted(folder.rglob(f"*/{kind}.yml")) if folder.is_dir() else []
    found = [yaml.safe_load(path.read_text(encoding="utf-8")) for path in paths]
    return [r for r in found if r.get("lifecycle", {}).get("status", "active") == "active"]


def proved(theorem):
    """Whether a theorem has a finished Lean proof, a formalization cited by declaration and revision."""
    return any(e["role"] == "formalization" and {"declaration", "revision"} <= e.get("citation", {}).keys()
               for e in theorem["evidence"])


def sources(theorem):
    """The citations of the works that state or prove a theorem, in the order of its evidence."""
    return [e["citation"] for e in theorem["evidence"] if e["role"] in ("original-source", "proof")]


def origins(theorem):
    """The works that first stated a theorem, or, when none is cited, the works that prove it."""
    cited = [e["citation"] for e in theorem["evidence"] if e["role"] == "original-source"]
    return cited or [e["citation"] for e in theorem["evidence"] if e["role"] == "proof"]


def year(reference):
    return int(str(reference.get("date") or reference.get("year"))[:4])


def published(reference):
    """A key that orders works by the date they appeared."""
    return year(reference), str(reference.get("date", ""))


def family_names(reference):
    return [a.get("family") or a.get("name") or a.get("handle", "") for a in reference.get("authors", [])]


def credit(reference, inline=False):
    """The authors and year of a work, as in Buczyński, Postinghel, and Rupniewski (2020), or without the parentheses
    for use inside them."""
    names = family_names(reference)
    who = f"{names[0]} et al." if len(names) > 3 else pages.series(names)
    return f"{who} {year(reference)}" if inline else f"{who} ({year(reference)})"


def tag(reference):
    """A short label of a work for the corner of a tile, such as BPR 20 or Li 26."""
    names = family_names(reference)
    if len(names) == 1:
        short = names[0] if len(names[0]) <= 4 else names[0][:3]
    else:
        short = "".join(n[0] for n in names) if len(names) <= 3 else names[0][0] + "+"
    return f"{short} {year(reference) % 100:02d}"


def plain_symbol(tex):
    """A LaTeX symbol such as \\operatorname{R}(T') as plain text for a hover title."""
    text = re.sub(r"\\operatorname\{(\w+)\}", r"\1", tex).replace(r"\oplus", " ⊕ ").replace("'", "′")
    return re.sub(r"\\mathbb\{(\w)\}", lambda m: pages._double_struck_letter(m[1]), text)


def formula(tree, symbols, latex):
    """A region formula in LaTeX or as plain text, with each coordinate written as its symbol."""
    op = tree[0]
    if op == "number":
        return str(tree[1])
    if op == "variable":
        return symbols[tree[1]] if latex else plain_symbol(symbols[tree[1]])
    left, right = (formula(child, symbols, latex) for child in tree[1:])
    if op in ("min", "max"):
        return rf"\{op}({left}, {right})" if latex else f"{op}({left}, {right})"
    if op == "*":
        left, right = (f"({text})" if child[0] == "+" else text for text, child in zip((left, right), tree[1:]))
        return rf"{left} \cdot {right}" if latex else f"{left}·{right}"
    return f"{left} + {right}"


def region_text(region, symbols, parse, latex):
    """A region as its comparisons joined by commas, in LaTeX or as plain text."""
    parts = []
    for c in region:
        value = f"{c['value']:,}".replace(",", "{,}") if latex else f"{c['value']:,}"
        relation = RELATIONS[c["relation"]][0 if latex else 1]
        parts.append(f"{formula(parse(c['expression']), symbols, latex)} {relation} {value}")
    return (r",\ " if latex else ", ").join(parts)


def number(n):
    return f"{n:,}"


def bin_label(low, high):
    if high == _math.inf:
        return f"≥&nbsp;{number(low)}"
    return number(low) if low == high else f"{number(low)}–{number(high)}"


def domain_words(key, domains):
    d = domains[key]
    return plain_symbol(d["symbol"]) if d.get("symbol") else d["name"][0].lower() + d["name"][1:]


def fields_phrase(fields, domains, scalars):
    """Fields as words for a hover title: every field, or the listed fields."""
    return f"every {scalars}" if fields is None else pages.series([domain_words(d, domains) for d in fields])


def fields_math(fields, domains, scalars, math):
    """Fields as typeset symbols, or names for classes of fields, joined as a series."""
    if fields is None:
        return f"every {scalars}"
    return pages.series([math(domains[d]["symbol"]) if domains[d].get("symbol") else escape(domains[d]["name"])
                         for d in fields])


def lean_link(citation, reference):
    """The GitHub address of a formalization: the cited lines at the pinned revision for a finished proof, and the
    module on the default branch for a proof in progress."""
    repo = reference.get("repository", {}).get("url", "").rstrip("/").removesuffix(".git")
    if not repo.startswith("https://github.com/"):
        return ""
    lines = citation.get("lines")
    anchor = f"#L{lines[0]}-L{lines[1]}" if lines else ""
    return f"{repo}/blob/{quote(citation.get('revision', 'HEAD'), safe='')}/{quote(citation['path'])}{anchor}"


def ranges(question, holds, fails, regions):
    """The ranges of the grid's rows and columns, and the edge of the additive region: single values up to that edge,
    then decades, then the least diagonal point of each counterexample region and the lower bounds of each witness."""
    x, y = question["coordinates"]
    low = question["variables"][x]["minimum"]
    edge = low - 1
    # every rank from the diagonal outwards in row edge + 1 lies in some additive region
    while edge < 10 ** 6 and any(regions.contains(t["region"], {x: (edge + 1, edge + 1), y: (edge + 1, _math.inf)})
                                 for t in holds):
        edge += 1
    marks = set()
    for t in fails:
        if "region" in t and regions.meets(t["region"], regions.point({x: 10 ** 12, y: 10 ** 12})):
            # the region is closed upward, so bisection finds its least diagonal point
            a, b = low, 10 ** 12
            while a < b:
                mid = (a + b) // 2
                a, b = (a, mid) if regions.meets(t["region"], regions.point({x: mid, y: mid})) else (mid + 1, b)
            marks.add(a)
        bounds = t.get("witness", {}).get("bounds", {})
        marks |= {bounds[n]["at_least"] for n in (x, y) if n in bounds}
    limit = min(marks) if marks else 1000
    edges = set(range(low, edge + 2)) | (marks or {limit})
    # decades for readability, the first of them widened to a full decade
    k = 1
    while 10 ** k < limit:
        if 10 ** (k - 1) >= edge + 1:
            edges.add(10 ** k)
        k += 1
    ordered = sorted(edges)
    return [(a, b - 1) for a, b in zip(ordered, ordered[1:])] + [(ordered[-1], _math.inf)], edge


def page_body(database, data, references, release):
    """The body of the frontier page and the MathML collector that holds its formulas."""
    expressions = database_module(database, "expressions")
    regions = database_module(database, "regions")
    question = next(q for q in load(database, "question") if q["id"] == QUESTION)
    theorems = [t for t in load(database, "theorem") if t["question"] == QUESTION]
    if release:
        theorems = [t for t in theorems if t["id"] in data["verified_theorems"]]
    refs = {p["id"]: p for p in references}
    domains, scalars = data["domains"], question["scalars"]
    symbols = {name: v["symbol"] for name, v in question["variables"].items()}
    x, y = question["coordinates"]
    math = pages.MathML()
    cites = pages.Citations(data["catalogue_references"], math)

    # the opening and the question come first, so that the references are numbered in the order of the page
    first_summand, second_summand, direct_sum = "T", "T'", r"T \oplus T'"
    intro = (f"<p>For two tensors {math(first_summand)} and {math(second_summand)} over a field, the rank of their "
             f"direct sum {math(direct_sum)} is at most the sum of their ranks. The tensor nonadditivity frontier "
             "separates the pairs of ranks at which equality holds for all such tensors from those at which it fails "
             "for some.</p>")
    statement = pages.paragraphs(question["statement"], math, cites)
    history = pages.paragraphs(question["notes"], math, cites) if question.get("notes") else ""
    history += pages.sources_line(question.get("references", []), cites)

    # the grid covers the fields of the counterexamples that decide ranges, or every field when there are none
    counterexamples = [t for t in theorems if t["verdict"] == "fails" and "region" in t]
    grid = None
    for t in counterexamples:
        if "domains" in t:
            grid = [d for d in t["domains"] if grid is None or d in grid]

    def covers(t):
        return "domains" not in t or (grid is not None and set(grid) <= set(t["domains"]))

    holds = [t for t in theorems if t["verdict"] == "holds" and covers(t)]
    fails = [t for t in theorems if t["verdict"] == "fails" and covers(t)]
    bins, _ = ranges(question, holds, fails, regions)
    _, everywhere = ranges(question, [t for t in theorems if t["verdict"] == "holds" and "domains" not in t], [],
                           regions)

    def first(t):
        cited = origins(t)
        return min(published(refs[c["reference"]]) for c in cited) if cited else (10 ** 4, "")

    def describe(t):
        """Plain words for a hover title: the cases a theorem settles and the work that first proved it."""
        name = t["name"]
        head = name.split()[0]
        words = name if head.isupper() and len(head) > 1 else name[0].lower() + name[1:]
        cited = origins(t)
        if not cited:
            return words
        c = min(cited, key=lambda c: published(refs[c["reference"]]))
        where = f", {c['locator']}" if c.get("locator") else ""
        return f"{words} ({credit(refs[c['reference']], inline=True)}{where})"

    cells, present, any_lean = [], set(), False
    for row in bins:
        cells.append(f'<div class="af-head af-row">{bin_label(*row)}</div>')
        for column in bins:
            box = {x: row, y: column}
            by_holds = [t for t in holds if regions.contains(t["region"], box)]
            by_fails = [t for t in fails if "region" in t and regions.meets(t["region"], box)]
            if by_holds and by_fails:
                raise SystemExit(f"{by_holds[0]['id']} and {by_fails[0]['id']} disagree on the ranks {box}")
            deciders = by_holds or by_fails
            status = "add" if by_holds else "counter" if by_fails else "open"
            witness = None
            for t in fails if not deciders else []:
                bounds = t.get("witness", {}).get("bounds", {})
                if x not in bounds or y not in bounds:
                    continue
                # padding carries a copy of the witness to every point above its lower bounds
                reach = all(box[n][1] >= bounds[n]["at_least"] and ("upward_closure" in question or
                                                                      box[n][0] <= bounds[n]["at_most"]) for n in (x, y))
                if reach:
                    status, witness = "possible", t
                    break
            lean = any(proved(t) for t in deciders)
            any_lean |= lean
            present.add(status)
            label = ""
            if deciders:
                primary = min(deciders, key=lambda t: (first(t), t["id"]))
                cited = origins(primary)
                if cited:
                    label = tag(refs[min(cited, key=lambda c: published(refs[c["reference"]]))["reference"]])
                elif any(e["role"] == "formalization" for e in primary["evidence"]):
                    label = "Lean"
                words = "Additive" if status == "add" else "Counterexample"
                text = f"{words} over {fields_phrase(primary.get('domains'), domains, scalars)}: {describe(primary)}."
                if "witness" in primary:
                    b = primary["witness"]["bounds"]
                    text += (f" Its summands have ranks between {number(b[x]['at_least'])} and "
                             f"{number(b[x]['at_most'])}. Padding them with unit tensors reaches every pair of ranks "
                             "in this range.")
                formal = primary if proved(primary) else next((t for t in deciders if proved(t)), None)
                if formal:
                    declaration = next(e["citation"]["declaration"] for e in formal["evidence"]
                                       if e["role"] == "formalization" and "revision" in e.get("citation", {}))
                    text += f" Lean proof: {declaration.rsplit('.', 1)[-1]}."
                elif any(e["role"] == "formalization" for e in primary["evidence"]):
                    text += " The Lean proof is not yet complete."
            elif witness:
                b = witness["witness"]["bounds"]
                text = (f"Possibly a counterexample: the summands of {describe(witness)} have ranks between "
                        f"{number(b[x]['at_least'])} and {number(b[x]['at_most'])}, so a padded copy may have ranks "
                        "in this range.")
            else:
                text = "Not decided by a theorem with a Lean proof." if release else "Unknown."
            classes = f"af-cell af-{status}{' af-lean' if lean else ''}"
            cells.append(f'<div class="{classes}" title="{escape(text)}"><span class="af-tag">{escape(label)}</span>'
                         f'<span class="af-symbol">{VERDICTS[status][0]}</span></div>')
    heads = "".join(f'<div class="af-head">{bin_label(*b)}</div>' for b in bins)
    corner = f'<div class="af-corner">{math(symbols[x])} \\ {math(symbols[y])}</div>'
    columns = f"grid-template-columns: max-content repeat({len(bins)}, minmax(54px, 1fr));"
    grid_html = (f'<div class="af-scroll"><div class="af-grid" style="{columns}">{corner}{heads}{"".join(cells)}'
                 "</div></div>")
    key = [f'<li><span class="af-swatch af-{s}"></span><span class="af-key-symbol">{VERDICTS[s][0]}</span>'
           f"{VERDICTS[s][1]}</li>" for s in VERDICTS if s in present]
    if any_lean:
        key.append('<li><span class="af-swatch af-add af-lean"></span>Thick border: proved in Lean</li>')
    key.append('<li><span class="af-key-symbol">ab</span>Corner: first published source, or Lean for a '
               'formalization alone</li>')
    key_html = f'<div class="af-key"><ul>{"".join(key)}</ul></div>'

    # the sentences around the grid, with their numbers and fields read from the records
    pair_tex, small = "(T, T')", rf"\min({symbols[x]}, {symbols[y]}) \le {everywhere}"
    holds_over = f"each of {fields_math(grid, domains, scalars, math)}" if grid else f"every {scalars}"
    lede = (f"<p>Each tile of the grid stands for the pairs of tensors {math(pair_tex)} whose ranks lie in its row "
            f"and column, with {math(symbols[x])} read along the rows and {math(symbols[y])} along the columns. Over "
            f"{holds_over}, a tile shows = when every such pair is additive, &lt; when some such pair is not, and ? "
            "when neither is known. The corner of a tile names the first source that decides it, and hovering over "
            "the tile names the theorem.")
    if everywhere >= question["variables"][x]["minimum"]:
        lede += f" Additivity holds over every {scalars} whenever {math(small)}"
        if counterexamples:
            fields = fields_math(counterexamples[0].get("domains"), domains, scalars, math)
            lede += f", while the counterexample in the grid is a pair of tensors over {fields}"
        lede += "."
    lede += "</p>"
    padding = ""
    closure = question.get("upward_closure")
    pair = next((t for t in counterexamples if "witness" in t), None)
    if closure and pair:
        formal = next(e["citation"] for e in closure["evidence"] if e["role"] == "formalization")
        link = escape(lean_link(formal, refs[formal["reference"]]))
        b = pair["witness"]["bounds"]
        start = pair["region"][0]["value"]
        padding = (f"<p>Padding both summands with unit tensors raises their ranks by the sizes of the units and keeps "
                   f'a failure of additivity, as <a href="{link}">the Lean proof</a> shows. A counterexample at one '
                   "pair of ranks therefore gives one at every pair above and to the right of it. The summands of the "
                   f"explicit pair have ranks between {number(b[x]['at_least'])} and {number(b[x]['at_most'])}, so "
                   f"every tile whose ranks are all at least {number(start)} contains a counterexample. The tiles "
                   "marked &lt;? may also contain a padded copy of the pair, but no theorem decides them.")
        padding += "" if proved(pair) else " The Lean proof for the pair itself is not yet complete."
        padding += "</p>"

    # the table of every theorem, with the remarks of other sources collected below it
    notes, rows = [], []
    for t in sorted(theorems, key=lambda t: (t["verdict"] != "holds", t["id"])):
        region = math(region_text(t["region"], symbols, expressions.parse, True)) if "region" in t else "No ranks given"
        cited = []
        for c in sources(t):
            where = f", {escape(c['locator'])}" if c.get("locator") else ""
            cited.append(f"{escape(credit(refs[c['reference']]))} {cites.cite(c['reference'])}{where}")
        for key in t.get("references", []):
            cited.append(f"See also {escape(credit(refs[key]))} {cites.cite(key)}")
        for a in t.get("annotations", []):
            by = f"{escape(credit(refs[a['reference']]))} {cites.cite(a['reference'])}"
            notes.append(f'<li id="note-{len(notes) + 1}">On {escape(t["id"])}, {by}, {escape(a["locator"])}: '
                         f'{pages.prose(a["notes"], math, cites)}</li>')
            cited.append(f'<a href="#note-{len(notes)}">Note {len(notes)}</a>')
        lean = "—"
        for e in t["evidence"]:
            if e["role"] == "formalization":
                c = e["citation"]
                link = escape(lean_link(c, refs[c["reference"]]))
                if "declaration" in c:
                    # a proof in an external repository that was not rebuilt for the catalogue is tagged
                    mark = pages.external_tag() if c.get("external") else ""
                    lean = f'<a href="{link}">{escape(c["declaration"].rsplit(".", 1)[-1])}</a>{mark}'
                    break
                lean = f'<a href="{link}">Not yet complete</a>'
        verdict = "add" if t["verdict"] == "holds" else "counter"
        fields = fields_math(t.get("domains"), domains, scalars, math)
        rows.append(f'<tr><td><span class="af-id">{escape(t["id"])}</span> {escape(t["name"])}</td><td>{region}</td>'
                    f"<td>{fields[0].upper() + fields[1:]}</td><td class=\"af-verdict af-{verdict}\">"
                    f'{VERDICTS[verdict][0]} {VERDICTS[verdict][1]}</td><td>{"<br>".join(cited) or "—"}</td>'
                    f'<td class="af-proof">{lean}</td></tr>')
    table = ('<div class="table-scroll"><table class="data-table af-theorems"><thead><tr><th>Theorem</th>'
             "<th>Region</th><th>Fields</th><th>Verdict</th><th>Sources</th><th>Lean proof</th></tr></thead>"
             f'<tbody>{"".join(rows)}</tbody></table></div>')
    notes_html = f'<h3>Notes</h3><ol class="af-notes">{"".join(notes)}</ol>' if notes else ""

    body = f"""<article class="article af-article">
<nav class="crumbs"><a href="../">Results</a> › Research projects</nav>
<header class="article-head"><h1>Tensor nonadditivity frontier</h1></header>
<div class="lead">{intro}</div>
<section><h2>The question</h2>{statement}{history}</section>
<section><h2>Pairs of ranks</h2>{lede}{grid_html}{key_html}{padding}</section>
<section><h2>Theorems</h2>{table}{notes_html}</section>
{cites.section()}
</article>"""
    return body, math
