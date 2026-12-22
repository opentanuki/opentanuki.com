"""Pages for objects and maps, written as articles from their records and content files."""

from html import escape
import json
import re
import subprocess

from cayley import quaternion_group_svg
from layout import ROOT, page

PARAMETER_TYPES = {
    "commutative-unital-ring": ("a commutative ring with identity", "Unital commutative rings"),
    "field": ("a field", "Fields"),
    "ring": ("a ring", "Rings"),
    "finite-field": ("a finite field", "Finite fields"),
    "integral-domain": ("an integral domain", "Integral domains"),
    "real-numbers": ("the field of real numbers", "Real numbers"),
}
PROPERTIES = {"unital": "Unital", "associative": "Associative", "alternative": "Alternative",
              "commutative": "Commutative", "division-algebra": "Division algebra"}


# Unicode letters for blackboard bold, since browsers ignore mathvariant="double-struck"
_LETTERLIKE = {"C": "ℂ", "H": "ℍ", "N": "ℕ", "P": "ℙ", "Q": "ℚ", "R": "ℝ", "Z": "ℤ"}


def _double_struck_letter(letter):
    if letter in _LETTERLIKE:
        return _LETTERLIKE[letter]
    if letter.isupper():
        return chr(0x1D538 + ord(letter) - ord("A"))
    if letter.islower():
        return chr(0x1D552 + ord(letter) - ord("a"))
    return chr(0x1D7D8 + ord(letter) - ord("0")) if letter.isdigit() else letter


def double_struck(mathml):
    return re.sub(r'<mi mathvariant="double-struck">([A-Za-z0-9]+)</mi>',
                  lambda m: '<mi mathvariant="normal">' + "".join(map(_double_struck_letter, m[1])) + "</mi>", mathml)


def prefix_minus(mathml):
    before = r"(<mo(?: [^>]*)?>(?:=|≠|&lt;|&gt;|≤|≥|,|\(|\[|\{|↦|→)</mo>|<mrow>|<semantics>|<mtd>)"
    return re.sub(before + r"<mo>([−±])</mo>", r'\1<mo form="prefix">\2</mo>', mathml)


class MathML:
    """Collects formulas while pages are written and typesets them in one KaTeX run."""

    def __init__(self):
        self.formulas = []

    def __call__(self, tex, display=False):
        self.formulas.append({"tex": tex, "display": display})
        return f"\x00math{len(self.formulas) - 1}\x00"

    def finish(self, documents):
        if not self.formulas:
            return documents
        run = subprocess.run(["node", str(ROOT / "tools/katex.cjs")], input=json.dumps(self.formulas),
                             capture_output=True, text=True)
        if run.returncode:
            raise SystemExit(run.stderr)
        rendered = [prefix_minus(double_struck(text)) for text in json.loads(run.stdout)]
        token = re.compile("\x00math(\\d+)\x00")
        return {path: token.sub(lambda m: rendered[int(m[1])], text) for path, text in documents.items()}


class Citations:
    """Numbers references in order of first citation and formats them in APA style."""

    def __init__(self, entries):
        self.entries, self.order = entries, []

    def cite(self, key):
        if key not in self.entries:
            raise SystemExit(f"Unknown reference {key}")
        if key not in self.order:
            self.order.append(key)
        number = self.order.index(key) + 1
        return f'<a class="cite" href="#ref-{number}">[{number}]</a>'

    def section(self):
        if not self.order:
            return ""
        items = "".join(f'<li id="ref-{n}">{apa(self.entries[key])}</li>' for n, key in enumerate(self.order, 1))
        return f'<section id="references"><h2>References</h2><ol class="references">{items}</ol></section>'


def apa(entry):
    authors = entry["authors"]
    names = authors[0] if len(authors) == 1 else ", ".join(authors[:-1]) + ", & " + authors[-1]
    # a group author such as Open TANUKI takes a period of its own, as initials already end in one
    text = f"{escape(names)}{'' if names.endswith('.') else '.'} ({entry['year']}). "
    if "journal" in entry:
        source = f"<i>{escape(entry['journal'])}</i>"
        if "volume" in entry:
            source += f", <i>{entry['volume']}</i>"
        if "issue" in entry:
            source += f"({entry['issue']})"
        if "pages" in entry:
            source += f", {escape(str(entry['pages']))}"
        text += f"{escape(entry['title'])}. {source}."
    else:
        text += f"<i>{escape(entry['title'])}</i>"
        if "report" in entry:
            text += f" ({escape(entry['report'])})"
        if "medium" in entry:
            text += f" [{escape(entry['medium'])}]"
        text += "."
        if "publisher" in entry:
            text += f" {escape(entry['publisher'])}."
    if "doi" in entry:
        text += f' <a href="https://doi.org/{escape(entry["doi"])}">https://doi.org/{escape(entry["doi"])}</a>'
    elif "url" in entry:
        text += f' <a href="{escape(entry["url"])}">{escape(entry["url"])}</a>'
    return text


def prose(text, math, cites):
    """Escape text, typeset $...$ as math, and turn [@key] into a numbered citation."""
    out = []
    for part in re.split(r"(\$[^$]+\$|\[@[\w-]+\])", text):
        if part.startswith("$") and part.endswith("$") and len(part) > 1:
            out.append(math(part[1:-1]))
        elif part.startswith("[@"):
            out.append(cites.cite(part[2:-1]))
        else:
            out.append(escape(part))
    return "".join(out)


def paragraphs(text, math, cites):
    return "".join(f"<p>{prose(block.strip(), math, cites)}</p>" for block in text.strip().split("\n\n") if block.strip())


def condition(assumption, domains):
    """An assumption as LaTeX, such as char R ≠ 2."""
    p, predicate = assumption["parameter"], assumption["predicate"]
    forms = {
        "characteristic-not-equal": lambda: rf"\operatorname{{char}}\,{p} \neq {assumption['value']}",
        "characteristic-equal": lambda: rf"\operatorname{{char}}\,{p} = {assumption['value']}",
        "nonzero-ring": lambda: rf"{p} \neq 0",
        "equals-domain": lambda: rf"{p} = {domains[assumption['domain']]['symbol']}",
        "invertible": lambda: rf"{assumption['value']} \in {p}^\times",
        "field": lambda: rf"{p} \text{{ is a field}}",
        "algebraically-closed": lambda: rf"{p} \text{{ is algebraically closed}}",
    }
    if predicate in forms:
        return forms[predicate]()
    return r"\text{" + assumption.get("condition", predicate) + "}"


def tag_list(tags):
    items = "".join(f'<li><span class="tag-label">{escape(label)}</span>{value}</li>' for label, value in tags)
    return f'<ul class="tags" aria-label="Classification">{items}</ul>'


def multiplication_table(table, math, caption):
    header = "".join(f"<th>{math(h)}</th>" for h in table["header"])
    rows = "".join("<tr>" + f'<th scope="row">{math(label)}</th>' + "".join(f"<td>{math(c)}</td>" for c in row) + "</tr>"
                   for label, row in zip(table["header"], table["rows"]))
    return (f'<figure class="article-illustration table-figure"><table class="mult-table"><thead><tr><th>{math(r"\cdot")}</th>{header}</tr></thead>'
            f"<tbody>{rows}</tbody></table><figcaption>{caption}</figcaption></figure>")


def algebra_of(m):
    """The object whose page lists the map."""
    return m.get("algebra") or m["output"].get("object") or m["inputs"][0]["object"]


def space_symbol(space, objects):
    return space.get("space") or objects[space["object"]]["symbol"]


def map_signature(m, objects, math):
    spaces = [space_symbol(s, objects) for s in [*m["inputs"], m["output"]]]
    arrow = r" \times ".join(spaces[:-1]) + r" \to " + spaces[-1]
    symbol = m.get("symbol", "")
    if symbol and r"\mapsto" not in symbol:
        return math(rf"{symbol} \colon {arrow}")
    return math(arrow + (rf",\quad {symbol}" if symbol else ""))


def map_kind(m):
    if m["kind"] == "multilinear":
        return {1: "Linear", 2: "Bilinear", 3: "Trilinear"}.get(len(m["inputs"]), "Multilinear")
    if m["kind"] == "rational":
        return "Rational"
    degree = m.get("polynomial", {}).get("degree")
    return f"Polynomial of degree {degree}" if degree else "Polynomial"


MODEL_TITLES = {"separated": "Dyadic circuit model", "general": "Dyadic straight-line model", "strict": "Strict dyadic model",
                "unit": "Strict unit model", "divisions": "Dyadic model with divisions", "signed": "Signed circuit model"}


def number(value, math):
    """A bound, which is either a number or a LaTeX expression such as 7n."""
    if value is None or value == "":
        return ""
    return str(value) if isinstance(value, int) else math(str(value))


def triple(entry, math):
    """Lower bound, upper bound, and exact value of a complexity entry."""
    lower, upper = entry.get("lower"), entry.get("upper")
    exact = lower if lower is not None and str(lower) == str(upper) else None
    return [number(lower, math), number(upper, math), number(exact, math)]


def graph_href(entry, root):
    """The proof graph of an entry, opened at its node when one is named."""
    node = f'#node-{escape(entry["node"])}' if entry.get("node") else ""
    return f'{root}../{escape(entry["proof"])}/{node}'


def checked(row, root):
    if row.get("proof"):
        return f'<a href="{graph_href(row, root)}">{escape(row["check"])} · proof graph</a>'
    return escape(row.get("check", ""))


def graph_link(entry, what, root):
    """A sentence that points to the Lean proof graph behind a section."""
    if not entry.get("proof"):
        return ""
    return f'<p class="proof-link"><a href="{graph_href(entry, root)}">Lean proof graph</a> for {what}.</p>'



def rank_table(rows, math, cites, root):
    body = "".join(
        f'<tr><th scope="row">{math(r["field"])}</th><td>{number(r.get("lower"), math)}</td><td>{number(r.get("upper"), math)}</td>'
        f'<td>{prose(r.get("sources", ""), math, cites)}{" " + prose(r["note"], math, cites) if r.get("note") else ""}</td>'
        f'<td>{checked(r, root)}</td></tr>' for r in rows)
    return (f'<div class="table-scroll"><table class="data-table results"><thead><tr><th>Field</th><th>Lower</th><th>Upper</th>'
            f'<th>Sources and remarks</th><th>Checked by</th></tr></thead><tbody>{body}</tbody></table></div>')


def front_table(rows, math, root, gate_label="Gates"):
    divisions = any("divisions" in r for r in rows)
    totals = any("total" in r for r in rows)
    head = (f'<th>Products</th><th>{gate_label}</th>' + ("<th>Divisions</th>" if divisions else "")
            + ("<th>Total</th>" if totals else "") + "<th>Lower bound</th><th>Status</th><th>Checked by</th>")
    body = []
    for r in rows:
        best = r.get("total", r.get("gates"))
        optimal = str(best) == str(r["lower"])
        cells = [number(r["products"], math), number(r["gates"], math)]
        cells += [number(r.get("divisions"), math)] if divisions else []
        cells += [number(r.get("total"), math)] if totals else []
        cells += [number(r["lower"], math), f'<span class="verdict {"yes" if optimal else "gap"}">{"Optimal" if optimal else "Gap"}</span>',
                  checked(r, root)]
        body.append("<tr>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>")
    return (f'<div class="table-scroll"><table class="data-table results"><thead><tr>{head}</tr></thead>'
            f'<tbody>{"".join(body)}</tbody></table></div>')


SEPARATED_MODEL = ("A separated dyadic circuit forms linear combinations of each input with gates $\\alpha u + \\beta v$, where "
                   "$\\alpha, \\beta \\in \\{\\pm 1, \\pm 2, \\pm 1/2\\}$, multiplies one form of each input in each product, and "
                   "combines the products linearly, and its cost counts every gate and product.")


def bounds(results, map_id, measures):
    """Lower bound, upper bound, and exact value of a map under the given measures, from accepted results."""
    lower, upper, exact = None, None, None
    for r in results:
        if r["map"] != map_id or r["measure"]["id"] not in measures or r.get("status") != "established":
            continue
        if r.get("review", {}).get("status") != "accepted" or not isinstance(r.get("value"), int):
            continue
        if r["relation"] in ("lower-bound", "exact"):
            lower = max(lower or 0, r["value"])
        if r["relation"] in ("upper-bound", "exact"):
            upper = r["value"] if upper is None else min(upper, r["value"])
    if lower is not None and lower == upper:
        exact = lower
    return ["" if v is None else str(v) for v in (lower, upper, exact)]


def article_head(name, symbol, record):
    """Title, symbol, and record identifier. The page's figure floats beside them."""
    # the last word stays on the symbol's line, so a long title never leaves the symbol alone
    *first, last = name.split(" ")
    title = escape(" ".join(first) + " ") if first else ""
    title += f'<span class="title-end">{escape(last)}<span class="title-symbol">{symbol}</span></span>' if symbol else escape(last)
    return f'<header class="article-head"><h1>{title}</h1><p class="record-id">{record}</p></header>'


def map_figure(m, content, object_content, math):
    """The figure shared by every map page of one kind: the multiplication table for products, x ↦ x² for squares."""
    operation = m.get("operation") or m["definition"].get("operation")
    if operation == "multiplication" and "multiplication_table" in object_content and not m.get("preview"):
        return multiplication_table(object_content["multiplication_table"], math,
                                    "Products of basis elements, with the row element on the left.")
    if operation == "squaring":
        return (f'<figure class="article-illustration formula-figure"><div class="formula-panel">{math(r"x \mapsto x^2", display=True)}</div>'
                f'<figcaption>Squaring, the diagonal of multiplication.</figcaption></figure>')
    return ""


def preview_tag(m):
    return '<span class="preview-mark" title="Preview data, not a catalogue record">◇</span>' if m.get("preview") else ""


def object_page(o, content, data, settings, math):
    cites = Citations({**data.get("references", {}), **content.get("references", {})})
    domains = data["domains"]
    maps = [m for m in data["maps"] if algebra_of(m) == o["id"] or any(s.get("object") == o["id"] for s in [*m["inputs"], m["output"]])]
    objects = {x["id"]: x for x in data["objects"]}
    parameters = o.get("parameters", {})
    base = parameters.get(o.get("base_ring", ""), {})
    domain_label = PARAMETER_TYPES.get(base.get("type"), (base.get("type", ""), base.get("type", "")))[1]
    always = [PROPERTIES.get(p["property"], p["property"]) for p in o.get("properties", [])
              if p["value"] is True and not p.get("assumptions")]
    tags = [("Domain", escape(domain_label)), ("Type", "Algebra" if "algebra" in o.get("tags", []) else "Object"),
            ("Dimension", escape(str(o.get("dimension", "")))), ("Properties", escape(" · ".join(always)))]
    family_names = {x["id"]: x for x in data.get("families", [])}
    for key in o.get("families", []):
        tags.insert(2, ("Family", f'<a href="../../families/{family_names[key]["slug"]}/">{escape(family_names[key]["name"])}</a>'))

    figure = ""
    if content.get("figure") == "quaternion-group":
        # the illustration floats beside the introduction, like a figure in a textbook
        figure = (f'<figure class="article-illustration">{quaternion_group_svg()}<figcaption>The quaternion group: right multiplication '
                  f'by {math("i")} in blue, by {math("j")} in gold.</figcaption></figure>')

    # the opening paragraphs come first, so that their citations are numbered first
    intro, history = content.get("introduction", o.get("summary", "")), content.get("history", "")
    lead = paragraphs(intro, math, cites) + paragraphs(history, math, cites)

    # Definitions and conventions
    construction = o["construction"]
    parameter_text = "".join(
        f"<li>{math(name)}: {escape(PARAMETER_TYPES.get(p['type'], (p['type'],))[0])}. {prose(p.get('description', ''), math, cites)}</li>"
        for name, p in parameters.items())
    coefficient = domains.get(construction.get("coefficient_ring", ""), {})
    basis = ", ".join(o.get("basis", []))
    definitions = [
        "<h3>Parameters</h3>", f'<ul class="plain">{parameter_text}</ul>',
        "<h3>Construction</h3>", paragraphs(construction["definition"], math, cites),
        f"<p>The basis is {math(basis)}, so the algebra is free of rank {math(str(o.get('dimension')))} over "
        f"{math(o.get('base_ring', ''))}, and the structure constants lie in {math(coefficient.get('symbol', ''))}.</p>",
    ]
    if "multiplication_table" in content:
        table = content["multiplication_table"]
        rows = "".join("<tr>" + f'<th scope="row">{math(label)}</th>' + "".join(f"<td>{math(c)}</td>" for c in row) + "</tr>"
                       for label, row in zip(table["header"], table["rows"]))
        header = "".join(f"<th>{math(h)}</th>" for h in table["header"])
        definitions.append(f'<table class="mult-table inline"><caption>Products of basis elements, with the row element on the left</caption>'
                           f'<thead><tr><th>{math(r"\cdot")}</th>{header}</tr></thead><tbody>{rows}</tbody></table>')
    properties = []
    for p in o.get("properties", []):
        scope = " when " + ", ".join(math(condition(a, domains)) for a in p["assumptions"]) if p.get("assumptions") else ""
        verdict = "Yes" if p["value"] else "No"
        properties.append(f'<tr><th scope="row">{escape(PROPERTIES.get(p["property"], p["property"]))}</th>'
                          f'<td class="verdict {verdict.lower()}">{verdict}{scope}</td><td>{prose(p.get("justification", ""), math, cites)}</td></tr>')
    definitions += ["<h3>Properties</h3>", f'<table class="data-table properties"><tbody>{"".join(properties)}</tbody></table>']

    map_list = "".join(f'<li><a href="../../maps/{m["slug"]}/">{escape(m["name"])}</a>{preview_tag(m)}: '
                       f'{prose(m.get("summary", ""), math, cites)}</li>' for m in maps)
    measures, complexity = settings.get("measures", {}), data.get("complexity", {})
    rows, recorded, variant = [], False, False
    for m in maps:
        entry = complexity.get(m["id"])
        if entry:
            real = next((r for r in entry.get("tensor_rank", []) if r["field"] == r"\mathbb{R}"), None)
            tensor = triple(real, math) if real else ["", "", ""]
            dyadic = triple(entry["dyadic"], math) if "dyadic" in entry else ["", "", ""]
            mark = entry.get("dyadic", {}).get("model") not in (None, "separated", "general")
        else:
            tensor = bounds(data["results"], m["id"], measures.get("tensor-rank", [])) if map_kind(m) == "Bilinear" else ["", "", ""]
            dyadic = bounds(data["results"], m["id"], measures.get("dyadic-operations", []))
            mark = False
        recorded = recorded or any([*tensor, *dyadic])
        variant = variant or mark
        rows.append(f'<tr><th scope="row"><a href="../../maps/{m["slug"]}/">{escape(m["name"])}</a>{preview_tag(m)}'
                    f'{"<sup>†</sup>" if mark else ""}</th>' + "".join(f"<td>{v}</td>" for v in [*tensor, *dyadic]) + "</tr>")
    table = (f'<table class="data-table complexity"><thead><tr><th rowspan="2">Map</th><th colspan="3">Tensor rank over {math(r"\mathbb{R}")}</th>'
             f'<th colspan="3">Dyadic operations</th></tr><tr><th>Lower</th><th>Upper</th><th>Exact</th>'
             f'<th>Lower</th><th>Upper</th><th>Exact</th></tr></thead><tbody>{"".join(rows)}</tbody></table>')
    after = []
    if not recorded:
        after.append('<p class="note">No complexity results are recorded for these maps yet.</p>')
    if variant:
        after.append('<p class="note"><sup>†</sup> In a variant of the dyadic model, described on the map\'s page.</p>')
    if data.get("notes", {}).get(o["id"]):
        after.append(paragraphs(data["notes"][o["id"]], math, cites))

    reading = "".join(f'<li><a href="{escape(r["url"])}">{escape(r["label"])}</a></li>' for r in content.get("further_reading", []))
    title_symbol = math(content.get("title_symbol", o.get("symbol", "")))
    preview = any(m.get("preview") for m in maps)
    body = f"""<article class="article">
<nav class="crumbs" aria-label="Breadcrumb"><a href="../../index.html">Catalogue</a> › {escape(o["name"])}</nav>
<div class="article-top">{figure}
{article_head(o["name"], title_symbol, f"Object {escape(o['id'])}")}
{tag_list(tags)}
<section class="lead">{lead}</section>
</div>
{f'<section><h2>Further reading</h2><ul class="link-list">{reading}</ul></section>' if reading else ""}
<section id="definitions"><h2>Definitions and conventions</h2>{"".join(definitions)}</section>
<section id="maps"><h2>Maps</h2><ul class="map-list">{map_list}</ul></section>
<section id="complexity"><h2>Computational complexity</h2><div class="table-scroll">{table}</div>{"".join(after)}</section>
{cites.section()}
</article>"""
    return page(o["name"], body, None, preview, root="../../")


def map_page(m, content, object_content, data, settings, math):
    root = "../../"
    cites = Citations({**data.get("references", {}), **object_content.get("references", {}), **content.get("references", {})})
    objects = {x["id"]: x for x in data["objects"]}
    owner = objects[algebra_of(m)]
    base = m.get("parameters", {}).get(m.get("base_ring", ""), {})
    domain_label = PARAMETER_TYPES.get(base.get("type"), (base.get("type", ""), base.get("type", "")))[1]
    dimensions = [s.get("dimension") or objects[s["object"]].get("dimension") for s in [*m["inputs"], m["output"]]]
    fmt = m.get("format") or ("×".join(map(str, dimensions)) if m["kind"] == "multilinear"
                              else f"{'×'.join(map(str, dimensions[:-1]))} → {dimensions[-1]}")
    tags = [("Domain", escape(domain_label)), ("Kind", escape(map_kind(m))), ("Format", escape(fmt)),
            ("Algebra", f'<a href="{root}objects/{owner["slug"]}/">{escape(owner["name"])}</a>')]

    figure = map_figure(m, content, object_content, math)

    lead = paragraphs(content.get("introduction", m.get("summary", "")), math, cites)
    symbols = [s.get("symbol") for s in m["inputs"]]
    spaces = ", ".join(f"{math(sym)}" for sym in symbols if sym)
    first = m["inputs"][0]
    ring = (f"{math(m.get('base_ring', ''))} that is {escape(PARAMETER_TYPES.get(base.get('type'), (base.get('type', ''),))[0])}")
    owner_link = f'<a href="{root}objects/{owner["slug"]}/">{escape(owner["name"].lower())}</a>'
    if first.get("object") == owner["id"]:
        where = f"{math(space_symbol(first, objects))}, the {owner_link} over a base ring {ring}"
    else:
        where = f"{math(space_symbol(first, objects))}, built from the {owner_link} over a base ring {ring}"
    definition = m["definition"]
    symbol = m.get("symbol", "")
    if r"\mapsto" in symbol:
        # a symbol such as q ↦ q² already names the inputs, so the sentence states the spaces in words
        inputs = f"<p>The map {math(symbol)} takes {spaces} in {where}, and its values lie in {math(space_symbol(m['output'], objects))}.</p>"
    else:
        inputs = f"<p>The map {map_signature(m, objects, math)} takes {spaces} in {where}.</p>"
    parts = [
        "<h3>Inputs and output</h3>",
        inputs,
        "<h3>Definition</h3>", f'<p class="display">{math(definition["expression"], display=True)}</p>',
    ]
    if definition.get("description"):
        parts.append(paragraphs(definition["description"], math, cites))
    if content.get("coordinates"):
        parts += [f"<p>{prose(content.get('coordinates_intro', ''), math, cites)}</p>",
                  f'<p class="display">{math(content["coordinates"], display=True)}</p>']
    if m["kind"] == "polynomial":
        poly = m.get("polynomial", {})
        parts.append(f"<p>The coordinates are {'homogeneous ' if poly.get('homogeneous') else ''}polynomials of total degree "
                     f"{poly.get('degree')}, and two such maps are equal when their polynomials have the same coefficients "
                     f"{'(formal equality)' if poly.get('equality') == 'formal' else '(equality as functions)'}.</p>")
    for rel in m.get("relationships", []):
        target = next((x for x in data["maps"] if x["id"] == rel["map"]), None)
        if target:
            parts.append(f'<p>This map is the {escape(rel["type"].replace("-of", "").replace("-", " "))} of '
                         f'<a href="{root}maps/{target["slug"]}/">{escape(target["name"].lower())}</a>. {prose(rel.get("description", ""), math, cites)}</p>')

    entry = data.get("complexity", {}).get(m["id"], {})
    models = data.get("models", {})

    def none_yet(what):
        return f'<p class="note">No {what} results are recorded yet.</p>'

    complexity = []
    if map_kind(m) == "Bilinear":
        complexity += [
            "<h3>Bilinear complexity</h3>",
            "<h4>Tensor rank</h4>",
            f"<p>The tensor rank is the least number {math('r')} of products {math(r'\alpha_s(x)\,\beta_s(y)')} of a linear form "
            f"in each input from whose linear combinations the map can be computed.</p>",
            rank_table(entry["tensor_rank"], math, cites, root) if entry.get("tensor_rank") else none_yet("tensor rank"),
        ]
        if entry.get("tensor_rank_note"):
            complexity.append(paragraphs(entry["tensor_rank_note"], math, cites))
        complexity += [
            "<h4>Border rank</h4>",
            f"<p>The border rank is the least {math('r')} for which the map is a limit of maps of tensor rank {math('r')}, "
            f"so that it can be computed approximately with {math('r')} products depending on a parameter {math(r't \to 0')}.</p>",
            rank_table(entry["border_rank"], math, cites, root) if entry.get("border_rank") else none_yet("border rank"),
        ]
    complexity.append("<h3>Arithmetic complexity</h3>")
    if entry.get("products_note"):
        complexity.append(paragraphs(entry["products_note"], math, cites))
    dyadic = entry.get("dyadic")
    model = dyadic["model"] if dyadic else "separated"
    complexity += [f"<h4>{MODEL_TITLES[model]}</h4>", paragraphs(models.get(model, SEPARATED_MODEL), math, cites)]
    if dyadic:
        complexity.append(paragraphs(dyadic.get("summary", ""), math, cites))
        complexity.append(graph_link(dyadic, dyadic.get("proof_label", "these results"), root))
        if dyadic.get("front"):
            complexity += [f'<p class="table-intro">The best known programs for each number of products, with the proved lower bound on their total cost:</p>',
                           front_table(dyadic["front"], math, root)]
    else:
        complexity.append(none_yet("dyadic circuit"))
    if entry.get("signed"):
        complexity += [f"<h4>{MODEL_TITLES['signed']}</h4>", paragraphs(models.get("signed", ""), math, cites),
                       front_table(entry["signed"]["front"], math, root, gate_label="Additions")]

    title_symbol = math(symbol) if symbol and r"\mapsto" not in symbol else ""
    record = f"Map {escape(m['id'])}" if not m.get("preview") else "Preview map, not yet a catalogue record"
    body = f"""<article class="article">
<nav class="crumbs" aria-label="Breadcrumb"><a href="{root}index.html">Catalogue</a> › <a href="{root}objects/{owner["slug"]}/">{escape(owner["name"])}</a> › {escape(m["name"])}</nav>
<div class="article-top">{figure}
{article_head(m["name"], title_symbol, record)}
{tag_list(tags)}
{f'<section class="lead">{lead}</section>' if lead else ""}
</div>
<section id="definitions"><h2>Definitions and conventions</h2>{"".join(parts)}</section>
<section id="complexity"><h2>Computational complexity</h2>{"".join(complexity)}</section>
{cites.section()}
</article>"""
    return page(m["name"], body, None, bool(m.get("preview") or entry), root=root)


FIELD_SYMBOL = r"\mathbb{{F}}_{{{q}}}"


def distribution(stat, math):
    """Classes by tensor rank down the side and geometric border rank across the top."""
    counts = stat["counts"]
    ranks = sorted({tr for tr, _ in counts}, key=int)
    borders = sorted({br for _, br in counts if br != ""}, key=int)
    head = "".join(f"<th>{b}</th>" for b in borders)
    body = "".join(
        f'<tr><th scope="row">{r}</th>'
        + "".join(f'<td>{counts.get((r, b), 0):,}</td>' if counts.get((r, b)) else '<td class="zero">0</td>' for b in borders)
        + f'<td class="total">{sum(n for (tr, _), n in counts.items() if tr == r):,}</td></tr>' for r in ranks)
    return (f'<div class="table-scroll"><table class="data-table distribution"><thead>'
            f'<tr><th rowspan="2">Tensor rank</th><th colspan="{len(borders)}" class="span">Geometric border rank</th>'
            f'<th rowspan="2">Classes</th></tr><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>')


def law_grid(d):
    """Inputs for the structure constants: the cell in row e_i and column e_j holds the coefficients of e_i e_j."""
    head = "".join(f"<th>{'e'}<sub>{j}</sub></th>" for j in range(d))
    rows = []
    for i in range(d):
        cells = []
        for j in range(d):
            inputs = "".join(
                f'<input type="text" inputmode="numeric" maxlength="1" value="0" data-position="{k * d * d + i * d + j}" '
                f'aria-label="Coefficient of e{k} in e{i}e{j}" title="Coefficient of e{k}">' for k in range(d))
            cells.append(f"<td>{inputs}</td>")
        rows.append(f'<tr><th scope="row">e<sub>{i}</sub></th>{"".join(cells)}</tr>')
    return f'<table class="law-grid"><thead><tr><th>·</th>{head}</tr></thead><tbody>{"".join(rows)}</tbody></table>'


def family_page(f, data, stats, math):
    root = "../../"
    families = {x["id"]: x for x in data["families"]}
    cites = Citations({})
    chain, cursor = [], f.get("parent")
    while cursor:
        chain.insert(0, families[cursor])
        cursor = families[cursor].get("parent")
    crumbs = "".join(f' › <a href="{root}families/{x["slug"]}/">{escape(x["name"])}</a>' for x in chain)
    censuses = f.get("censuses", [])
    classes = sum(s["classes"] for s in stats)
    tags = [("Type", "Census" if censuses else "Family")]
    if "dimension" in f:
        tags.append(("Dimension", str(f["dimension"])))
    if censuses:
        tags.append(("Fields", math(", ".join(FIELD_SYMBOL.format(q=c["field"]) for c in censuses))))
        tags.append(("Classes", f"{classes:,}"))
    if chain:
        tags.append(("Within", f'<a href="{root}families/{chain[-1]["slug"]}/">{escape(chain[-1]["name"])}</a>'))
    lead = paragraphs(f.get("summary", ""), math, cites) + paragraphs(f.get("description", ""), math, cites)

    sections = []
    children = [x for x in data["families"] if x.get("parent") == f["id"]]
    members = [o for o in data["objects"] if f["id"] in o.get("families", [])]
    if children or members:
        items = "".join(f'<li><a href="{root}families/{x["slug"]}/">{escape(x["name"])}</a>: {prose(x["summary"], math, cites)}</li>'
                        for x in children)
        items += "".join(f'<li><a href="{root}objects/{o["slug"]}/">{escape(o["name"])}</a>: {prose(o["summary"], math, cites)}</li>'
                         for o in members)
        sections.append(f'<section id="members"><h2>Members</h2><ul class="map-list">{items}</ul></section>')

    if censuses:
        single = len(stats) == 1
        parts = []
        if single:
            stat = stats[0]
            matrix = distribution(stat, math)
            laws = f" The {stat['laws']:,} laws fall into {stat['classes']:,} isomorphism classes." if stat["laws"] else ""
            parts.append(f"<p>Number of isomorphism classes by the tensor rank and the geometric border rank of the product.{laws}</p>{matrix}")
        else:
            ranks = sorted({tr for s in stats for tr, _ in s["counts"]}, key=int)
            head = "".join(f"<th>{r}</th>" for r in ranks)
            body = "".join(
                f'<tr><th scope="row">{math(FIELD_SYMBOL.format(q=s["census"]["field"]))}</th>'
                + "".join(f'<td>{sum(n for (tr, _), n in s["counts"].items() if tr == r):,}</td>' for r in ranks)
                + f'<td>{s["classes"]:,}</td></tr>' for s in stats)
            parts.append(f"<p>Number of isomorphism classes over each field by the tensor rank of the product.</p>"
                         f'<div class="table-scroll"><table class="data-table distribution"><thead>'
                         f'<tr><th rowspan="2">Field</th><th colspan="{len(ranks)}" class="span">Tensor rank</th><th rowspan="2">Classes</th></tr>'
                         f"<tr>{head}</tr></thead><tbody>{body}</tbody></table></div>")
        d = f["dimension"]
        fields = "".join(f'<option value="{c["field"]}">{c["field"]}</option>' for c in censuses)
        chooser = (f'<label class="field-choice">Field with <select name="field">{fields}</select> elements</label>'
                   if len(censuses) > 1 else f'<input type="hidden" name="field" value="{censuses[0]["field"]}">')
        example = "1,0,0,0,0,0,0,0" if d == 2 else "0000001"
        parts.append(f"""<h3>Look up an algebra</h3>
<p>Enter the structure constants: the cell in row {math('e_i')} and column {math('e_j')} holds the coefficients of
{', '.join(math(f'e_{k}') for k in range(d))} in the product {math('e_i e_j')}{', each an integer below the order of the field' if d == 2 else ''}.
Or enter a census code, or all {d ** 3} coefficients in code order, such as <code>{example}</code>.</p>
<form class="census-lookup" data-dimension="{d}">
{chooser}
{law_grid(d)}
<label class="code-entry">Code or coefficients <input type="text" name="code" autocomplete="off" spellcheck="false"></label>
<button type="submit">Look up</button>
</form>
<div class="census-result" role="status" hidden></div>
<noscript><p class="note">The lookup needs JavaScript. Without it, download a table below, or run
<code>python -m tools.census lookup {escape(f["id"])}{" --field Q" if len(censuses) > 1 else ""} LAW</code> in the database repository.</p></noscript>""")
        columns = censuses[0]["columns"]
        meanings = "".join(f"<dt><code>{escape(name)}</code></dt><dd>{prose(c['description'], math, cites)}</dd>"
                           for name, c in columns.items())
        parts.append(f'<h3>Columns</h3><dl class="columns">{meanings}</dl>')
        downloads = "".join(
            f'<tr><th scope="row">{math(FIELD_SYMBOL.format(q=c["field"]))}</th><td><a href="{escape(c["table"])}">{escape(c["table"])}</a></td>'
            f'<td>{c["members"]:,}</td><td><code class="digest">{c["sha256"]}</code></td></tr>' for c in censuses)
        generators = ", ".join(sorted({f'<a href="{escape(c["generator"])}">{escape(c["generator"])}</a>' for c in censuses}))
        checks = "".join(paragraphs(c["checks"], math, cites) for c in censuses if c.get("checks"))
        parts.append(f'<h3>Data</h3><div class="table-scroll"><table class="data-table downloads"><thead><tr><th>Field</th><th>Table</th>'
                     f'<th>Classes</th><th>SHA-256</th></tr></thead><tbody>{downloads}</tbody></table></div>'
                     f"<p>Each table was produced by {generators}, and the database's census tool replays the whole group action "
                     f"on every row.</p>{checks}")
        sections.append(f'<section id="census"><h2>Census</h2>{"".join(parts)}</section>')

    links = "".join(f'<li><a href="{escape(url)}">{escape(label)}</a></li>' for label, url in f.get("links", {}).items())
    if links:
        sections.append(f'<section id="sources"><h2>Sources</h2><ul class="link-list">{links}</ul></section>')
    body = f"""<article class="article">
<nav class="crumbs" aria-label="Breadcrumb"><a href="{root}index.html">Catalogue</a>{crumbs} › {escape(f["name"])}</nav>
<div class="article-top">
{article_head(f["name"], math(f["symbol"]) if f.get("symbol") else "", f"Family {escape(f['id'])}")}
{tag_list(tags)}
<section class="lead">{lead}</section>
</div>
{"".join(sections)}
</article>
{'<script src="' + root + 'assets/census.js"></script>' if censuses else ""}"""
    return page(f["name"], body, None, False, root=root)
