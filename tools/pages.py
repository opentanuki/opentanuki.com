"""Pages for objects and maps, written as articles from their records and content files."""

from html import escape
import json
import re
import subprocess

import figures
from layout import ROOT, page

try:  # the database's evaluator, to specialize a bound such as 2^(n+1) to a fixed n
    import importlib.util as _util
    _spec = _util.spec_from_file_location("expressions", ROOT.parent / "database" / "tools" / "expressions.py")
    _expressions = _util.module_from_spec(_spec)
    _spec.loader.exec_module(_expressions)
    evaluate = _expressions.evaluate
except (OSError, ImportError, AttributeError):
    evaluate = None

PARAMETER_TYPES = {
    "commutative-unital-ring": ("a commutative ring with identity", "Unital commutative rings"),
    "field": ("a field", "Fields"),
    "ring": ("a ring", "Rings"),
    "finite-field": ("a finite field", "Finite fields"),
    "integral-domain": ("an integral domain", "Integral domains"),
    "real-numbers": ("the field of real numbers", "Real numbers"),
    "nonnegative-integer": ("a nonnegative integer", "Nonnegative integers"),
    "positive-integer": ("a positive integer", "Positive integers"),
}
def scalar_words(parameter, domains):
    """A parameter's scalars as a phrase for sentences and as a label for the Domain tag.

    A parameter restricted to a class of domains, such as the fields of characteristic 2, is described by that class."""
    domain = domains.get(parameter.get("domain", ""))
    if domain:
        name = domain["name"]
        return f"one of the {name[0].lower()}{name[1:]}", name
    kind = parameter.get("type", "")
    return PARAMETER_TYPES.get(kind, (kind, kind))


PROPERTIES = {"unital": "Unital", "associative": "Associative", "alternative": "Alternative",
              "commutative": "Commutative", "division-algebra": "Division algebra", "symmetric": "Symmetric",
              "anticommutative": "Anticommutative", "flexible": "Flexible", "power-associative": "Power-associative",
              "lie": "Lie algebra", "jordan": "Jordan algebra", "simple": "Simple", "semisimple": "Semisimple",
              "local": "Local", "nilpotent": "Nilpotent", "frobenius": "Frobenius", "field": "Field"}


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
        elif "article" in entry:
            source += f", Article {escape(str(entry['article']))}"
        text += f"{escape(entry['title'])}. {source}."
    elif "book" in entry:
        editors = entry.get("editors", [])
        eds = (", ".join(editors) + (" (Eds.)," if len(editors) > 1 else " (Ed.),")) if editors else ""
        pages = f" (pp. {escape(str(entry['pages']))})" if "pages" in entry else ""
        text += f"{escape(entry['title'])}. In {escape(eds)} <i>{escape(entry['book'])}</i>{pages}."
        if entry.get("source"):
            text += f" {escape(entry['source'])}."
    else:
        text += f"<i>{escape(entry['title'])}</i>"
        if entry.get("report"):
            text += f" ({escape(entry['report'])})"
        if entry.get("note"):
            text += f" ({escape(entry['note'])})"
        if entry.get("medium"):
            text += f" [{escape(entry['medium'])}]"
        text += "."
        if entry.get("publisher"):
            text += f" {escape(entry['publisher'])}."
        if entry.get("source"):
            text += f" {escape(entry['source'])}."
    if "doi" in entry:
        text += f' <a href="https://doi.org/{escape(entry["doi"])}">https://doi.org/{escape(entry["doi"])}</a>'
    elif "url" in entry:
        text += f' <a href="{escape(entry["url"])}">{escape(entry["url"])}</a>'
    return text


def reference_entry(p):
    """A database reference as a bibliography entry for apa(), following APA style for its type."""
    def name(a):
        if a.get("name"):
            return a["name"]
        initials = " ".join(part[0] + "." for part in a.get("given", "").replace("-", " ").split())
        return f'{a.get("family", "")}, {initials}'.strip(", ")
    entry = {"authors": [name(a) for a in p.get("authors", [])] or ["Anonymous"],
             "year": str(p.get("year") or str(p.get("date", "n.d."))[:4]), "title": p["title"]}
    publication, identifiers, kind = p.get("publication", {}), p.get("identifiers", {}), p["type"]
    if kind in ("journal-article", "conference-paper") and publication.get("venue"):
        entry["journal"] = publication["venue"]
        for key in ("volume", "issue", "pages"):
            if key in publication:
                entry[key] = publication[key]
        if "pages" not in publication and publication.get("number"):
            entry["article"] = publication["number"]
    elif kind == "book-chapter" and publication.get("venue"):
        entry["book"] = publication["venue"]
        entry["editors"] = [name(a) for a in p.get("editors", [])]
        if "pages" in publication:
            entry["pages"] = publication["pages"]
    # the bracketed description and the source that APA style places after the title
    if kind == "preprint" and identifiers.get("arxiv"):
        entry["note"] = f'arXiv:{identifiers["arxiv"]}'
        entry["source"] = "arXiv"
    elif kind == "technical-report":
        entry["note"] = f'Report No. {publication["number"]}' if publication.get("number") else ""
        entry["source"] = publication.get("institution", "")
    elif kind == "thesis":
        entry["medium"] = "Doctoral dissertation" + (f', {publication["institution"]}' if publication.get("institution") else "")
    elif kind == "software":
        entry["medium"] = "Computer software"
        entry["source"] = publication.get("publisher") or ("Zenodo" if "zenodo" in identifiers.get("doi", "") else "")
    elif kind == "unpublished":
        entry["medium"] = "Unpublished manuscript"
    elif kind == "lecture-notes":
        entry["medium"] = "Lecture notes"
        entry["source"] = publication.get("institution", "")
    elif kind == "webpage":
        entry["source"] = publication.get("venue") or publication.get("publisher", "")
    elif kind == "formalization":
        entry["medium"] = f'{p.get("formalization", {}).get("assistant", "Formal")} formalization'
    if kind not in ("journal-article", "conference-paper", "software", "webpage") and publication.get("publisher"):
        entry["source"] = publication["publisher"]
    if identifiers.get("doi"):
        entry["doi"] = identifiers["doi"]
    elif kind == "preprint" and identifiers.get("arxiv"):
        entry["doi"] = f'10.48550/arXiv.{identifiers["arxiv"]}'
    elif p.get("repository", {}).get("url") or p.get("url"):
        entry["url"] = p.get("repository", {}).get("url") or p["url"]
    return entry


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
    """Paragraphs separated by blank lines, with $$...$$ set as displayed formulas between them."""
    out = []
    for block in text.strip().split("\n\n"):
        for part in re.split(r"(\$\$[\s\S]+?\$\$)", block):
            if part.startswith("$$"):
                out.append(f'<p class="display">{math(part[2:-2].strip(), display=True)}</p>')
            elif part.strip():
                out.append(f"<p>{prose(part.strip(), math, cites)}</p>")
    return "".join(out)


def value_latex(value):
    """A number or a formula of the catalogue expression language as LaTeX."""
    if isinstance(value, dict) and "expression" in value:
        return value.get("latex") or expression_latex(value["expression"])
    return str(value)


def condition(assumption, domains):
    """An assumption as LaTeX, such as char R ≠ 2."""
    p, predicate = assumption["parameter"], assumption["predicate"]
    v = value_latex(assumption.get("value"))
    forms = {
        "characteristic-not-equal": lambda: rf"\operatorname{{char}}\,{p} \neq {assumption['value']}",
        "characteristic-equal": lambda: rf"\operatorname{{char}}\,{p} = {assumption['value']}",
        "nonzero-ring": lambda: rf"{p} \neq 0",
        "equals-domain": lambda: rf"{p} = {domains[assumption['domain']]['symbol']}",
        "invertible": lambda: rf"{assumption['value']} \in {p}^\times",
        "field": lambda: rf"{p} \text{{ is a field}}",
        "algebraically-closed": lambda: rf"{p} \text{{ is algebraically closed}}",
        "at-most": lambda: rf"{p} \leq {v}",
        "at-least": lambda: rf"{p} \geq {v}",
        "less-than": lambda: rf"{p} < {v}",
        "greater-than": lambda: rf"{p} > {v}",
        "equal": lambda: rf"{p} = {v}",
        "not-equal": lambda: rf"{p} \neq {v}",
        "nonzero": lambda: rf"{p} \neq 0",
        "positive": lambda: rf"{p} > 0",
        "prime": lambda: rf"{p} \text{{ is prime}}",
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
    spaces = [m["output"], *m["inputs"]]
    return m.get("algebra") or next((s["object"] for s in spaces if s.get("object")), None) or (m.get("objects") or [None])[0]


def dimension_latex(dimension):
    """A dimension as LaTeX: a number, or a formula in the parameters such as 2^(n+1)."""
    if isinstance(dimension, dict):
        return dimension.get("latex") or re.sub(r"\^\(([^)]*)\)", r"^{\1}", dimension["expression"]).replace("*", " ")
    return "" if dimension is None else str(dimension)


def dimension_text(dimension):
    """A dimension as plain text, for tags and formats."""
    return dimension["expression"] if isinstance(dimension, dict) else ("" if dimension is None else str(dimension))


def space_symbol(space, objects, ring="R"):
    """The space's own symbol, its object's symbol, or the free module of its dimension over the base ring."""
    if space.get("space"):
        return space["space"]
    if space.get("object"):
        return objects[space["object"]]["symbol"]
    dimension = space.get("dimension", 1)
    return ring if dimension == 1 else f"{ring}^{{{dimension_latex(dimension)}}}"


def map_signature(m, objects, math):
    spaces = [space_symbol(s, objects, m.get("base_ring", "R")) for s in [*m["inputs"], m["output"]]]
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
                "unit": "Strict unit model", "divisions": "Dyadic model with divisions"}


NOT_APPLICABLE = '<span class="not-applicable" title="Does not apply to this map">N/A</span>'
UNKNOWN = '<span class="unknown" title="Not known">–</span>'


def cells(values, applies=True):
    """Table cells for bounds: N/A when the measure does not apply, and an en dash for a value not known yet."""
    if not applies:
        return [NOT_APPLICABLE] * len(values)
    return [UNKNOWN if v in (None, "") else str(v) for v in values]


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



def rank_rows(rows, math, cites, root):
    """Table rows for bounds given on a page rather than recorded as results."""
    return "".join(
        f'<tr><th scope="row">{math(r["field"])}</th>' + "".join(f"<td>{v}</td>" for v in cells([number(r.get("lower"), math), number(r.get("upper"), math)])) +
        f'<td>{prose(r.get("sources", ""), math, cites)}{" " + prose(r["note"], math, cites) if r.get("note") else ""}</td>'
        f'<td>{checked(r, root)}</td></tr>' for r in rows)


def rank_table(rows, math, cites, root):
    body = rank_rows(rows, math, cites, root)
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


def field_label(domain_id, domains, math):
    """The fields a row covers: the domain's symbol, or its name for a class of fields."""
    d = domains.get(domain_id)
    if d is None:
        return "Every admissible field"
    return math(d["symbol"]) if d.get("symbol") else escape(d["name"])


# assumptions that every row of a rank table shares, which its label leaves out
IMPLICIT = {"field", "nonzero-ring"}


# predicates that constrain the base ring, rather than a size parameter such as n
RING_PREDICATES = {"equals-domain", "in-domain", "characteristic-equal", "characteristic-not-equal", "invertible", "square",
                   "nonzero-ring", "field", "integral-domain", "algebraically-closed", "custom"}


def ring_words(a, math, cites=None):
    """A condition on the base ring as words that follow the name of a class of rings or fields."""
    if a["predicate"] == "characteristic-not-equal":
        return f"of characteristic other than {a['value']}"
    if a["predicate"] == "characteristic-equal":
        return f"of characteristic {a['value']}"
    if a["predicate"] == "invertible":
        return f"in which {math(str(a['value']))} is invertible"
    if a["predicate"] == "square":
        return f"in which {math(str(a['value']))} is a square"
    if a["predicate"] == "custom":
        return "in which " + (prose(a["condition"], math, cites) if cites else escape(a["condition"]))
    return None


def parameter_conditions(values, declared):
    """The parameter values that a result fixes, as LaTeX equations such as m = n = 2 or m = n = p, with the
    parameters in the order in which the map declares them. A fixed scalar domain or text option is left out."""
    order = {name: i for i, name in enumerate(declared)}
    groups = {}
    for name, value in values.items():
        if isinstance(value, dict) and "parameter" in value:
            groups.setdefault(("parameter", value["parameter"]), {value["parameter"]}).add(name)
        elif (isinstance(value, (int, float)) and not isinstance(value, bool)) or (isinstance(value, dict) and "expression" in value):
            groups.setdefault(("value", value_latex(value)), set()).add(name)
    equations = []
    for (kind, tail), names in sorted(groups.items(), key=lambda g: min(order.get(n, len(order)) for n in g[1])):
        names = sorted(names, key=lambda n: order.get(n, len(order)))
        equations.append(" = ".join(names + ([tail] if kind == "value" else [])))
    return equations


def row_label(row, domains, math, cites=None):
    """The rings or fields a row covers, from its domain and its extra assumptions, followed by the parameter values
    it fixes, such as m = n = 2, and any conditions on the other parameters, such as n ≥ 2."""
    extra = [a for a in row.get("assumptions", []) if a["predicate"] not in IMPLICIT]
    # a characteristic that the domain itself fixes, as for the fields of characteristic 0, is not repeated
    fixed = domains.get(row["domain"], {}).get("characteristic") if row["domain"] else None
    extra = [a for a in extra if not (a["predicate"] == "characteristic-equal" and a["value"] == fixed)]
    ring = [a for a in extra if a["predicate"] in RING_PREDICATES]
    sizes = [math(c) for c in row.get("parameters", [])]
    sizes += [math(condition(a, domains)) for a in extra if a["predicate"] not in RING_PREDICATES]
    suffix = ", for " + " and ".join(sizes) if sizes else ""
    # the base ring of a map over finite fields, or over fields, is a field without an assumption saying so
    fields = row.get("base") in ("field", "finite-field") or any(a["predicate"] == "field" for a in row.get("assumptions", []))
    if not ring:
        if row["domain"]:
            return field_label(row["domain"], domains, math) + suffix
        if row.get("base") == "finite-field":
            return "Every finite field" + suffix
        return ("Every field" if fields else "Every commutative ring") + suffix
    words = [ring_words(a, math, cites) or "with " + math(condition(a, domains)) for a in ring]
    if row["domain"] in domains:
        base = escape(domains[row["domain"]]["name"])
    else:
        named = any(a["predicate"] == "custom" for a in ring)
        base = ("Fields" if fields else "Rings") + (" " + math("R") if named else "")
    return base + " " + " and ".join(words) + suffix


def covers_reals(row):
    """Whether a row's claim includes the real numbers, so that the object overview can report it. Conditions on
    size parameters such as n do not matter here, while a row that fixes parameters, such as m = n = 2, covers only a
    specialization of the map and is left out, as is a row about a map over finite fields."""
    if row.get("parameters") or row.get("base") == "finite-field":
        return False
    if row["domain"]:
        return row["domain"] in REAL_DOMAINS
    for a in row.get("assumptions", []):
        predicate, value = a["predicate"], a.get("value")
        if predicate not in RING_PREDICATES or predicate in IMPLICIT or predicate == "integral-domain":
            continue
        if predicate == "characteristic-not-equal" and value != 0:
            continue
        if predicate == "characteristic-equal" and value == 0:
            continue
        if predicate == "invertible" and isinstance(value, int) and value != 0:
            continue
        return False
    return True


def reported_conditions(row, math, cites):
    """The conditions on the base ring under which the bounds of a row covering the real numbers hold, as words
    for a note under the object overview, such as 2 is invertible."""
    if row is None:
        return []
    words = []
    for a in row.get("conditions", []):
        if a["predicate"] == "invertible":
            words.append(f"{math(str(a['value']))} is invertible")
        elif a["predicate"] == "characteristic-not-equal":
            words.append(f"the characteristic is not {math(str(a['value']))}")
        elif a["predicate"] == "characteristic-equal":
            words.append(f"the characteristic is {math(str(a['value']))}")
        elif a["predicate"] == "custom":
            words.append(prose(a["condition"], math, cites))
    return words


# the real numbers, the ordered fields, and the fields of characteristic 0
REAL_DOMAINS = {"D000001", "D000011", "D000012"}


class Bound(str):
    """A bound shown in a table cell, as typeset text, with whether it holds only up to constant factors."""
    asymptotic = False


def expression_latex(expression):
    """LaTeX for a formula of the catalogue expression language, for formulas recorded without their own LaTeX."""
    tex = re.sub(r"\s+", "", expression)
    tex = re.sub(r"log2\(([^()]*)\)", r"\\log_2 \1", tex)
    tex = re.sub(r"log\(([^(),]*),([^()]*)\)", r"\\log_{\2} \1", tex)
    tex = re.sub(r"sqrt\(([^()]*)\)", r"\\sqrt{\1}", tex)
    tex = re.sub(r"floor\(([^()]*)\)", r"\\lfloor \1 \\rfloor", tex)
    tex = re.sub(r"ceil\(([^()]*)\)", r"\\lceil \1 \\rceil", tex)
    tex = re.sub(r"\b(min|max)\(", r"\\\1(", tex)
    tex = re.sub(r"\^\(([^()]*)\)", r"^{\1}", tex)
    # a product of a number or variable with a variable or bracket is written by juxtaposition
    # a product with a logarithm keeps a thin space, as in N \, \log N
    tex = re.sub(r"(?<=[\w)])\*(?=\\log)", r" \\, ", tex)
    tex = re.sub(r"(?<=[\w)])\*(?=[A-Za-z(\\])", " ", tex)
    return tex.replace("*", r" \cdot ")


# how each asymptotic relation shows its comparison function f, and in which cells
ASYMPTOTIC = {"big-o": {"upper": "O({})"}, "little-o": {"upper": "o({})"},
              "big-omega": {"lower": r"\Omega({})"}, "little-omega": {"lower": r"\omega({})"},
              "big-theta": {"lower": r"\Omega({})", "upper": "O({})", "exact": r"\Theta({})"},
              "asymptotic-equivalence": {"lower": r"\Omega({})", "upper": "O({})", "exact": r"\sim {}"}}


def bound_cells(result, math=None):
    """What a result contributes to the lower, upper, and exact cells of a table row: integers, formulas such as
    7n, or asymptotic bounds such as O(N log N). A result of any other kind contributes nothing."""
    value, relation = result.get("value"), result["relation"]
    if isinstance(value, bool):
        return {}
    if isinstance(value, dict) and isinstance(value.get("expression"), str):
        tex = value.get("latex") or expression_latex(value["expression"])
    elif isinstance(value, int):
        tex = str(value)
    else:
        return {}

    def show(form):
        if math is None:
            bound = Bound(escape(form.format(tex)))
        else:
            bound = Bound(math(form.format(tex)))
        bound.asymptotic = relation in ASYMPTOTIC
        return bound
    if relation in ASYMPTOTIC:
        return {cell: show(form) for cell, form in ASYMPTOTIC[relation].items()}
    single = value if isinstance(value, int) else show("{}")
    return {"lower-bound": {"lower": single}, "upper-bound": {"upper": single},
            "exact": {"lower": single, "upper": single}}.get(relation, {})


def tighter(old, new, pick):
    """The tighter of two bounds: the better of two integers, a concrete bound over one up to constant factors, and
    otherwise the first."""
    if old is None:
        return new
    if new is None:
        return old
    if isinstance(old, int) and isinstance(new, int):
        return pick(old, new)
    if getattr(old, "asymptotic", False) and not getattr(new, "asymptotic", False):
        return new
    return old


def recorded_rows(m, slug, data, models=None):
    """Accepted, established bounds on one measure of a map, one row for each scalar domain, set of extra
    assumptions, and choice of fixed parameters, under any of the given models."""
    rows = {}
    for r in data["results"]:
        measure = data["measures"].get((r["measure"]["id"], r["measure"]["version"]), {})
        if models is not None and r["model"]["id"] not in models:
            continue
        if (r["map"] != m["id"] or measure.get("slug") != slug or r.get("status") != "established"
                or r.get("review") != "accepted"):
            continue
        contribution = bound_cells(r, data.get("math"))
        if not contribution:
            continue
        extra = [a for a in r.get("assumptions", []) if a["predicate"] not in IMPLICIT]
        fixed = r.get("parameters", {})
        key = (r.get("domain", ""), repr(sorted(map(repr, extra))), repr(sorted(map(repr, fixed.items()))))
        row = rows.setdefault(key, {"domain": r.get("domain", ""), "assumptions": r.get("assumptions", []), "key": key,
                                    "parameters": parameter_conditions(fixed, m.get("parameters", {})),
                                    "base": m.get("parameters", {}).get(m.get("base_ring", ""), {}).get("type"),
                                    "lower": None, "upper": None, "exact": None, "references": [], "checks": [],
                                    "ids": [], "formal": False, "results": [], "fixed": fixed, "raw": {}, "from": {}})
        row["ids"].append(r["id"])
        row["results"].append(r)
        row["formal"] = row["formal"] or any(e.get("role") == "formalization" for e in r["evidence"])
        for cell, pick in (("lower", max), ("upper", min), ("exact", max)):
            new = tighter(row[cell], contribution.get(cell), pick)
            if new is not row[cell]:
                row["raw"][cell] = raw_value(r)
            row[cell] = new
        for e in r["evidence"]:
            if "citation" in e and e["citation"]["reference"] not in row["references"]:
                row["references"].append(e["citation"]["reference"])
            if "verification" in e:
                row["checks"].append((data["verifications"].get(e["verification"], {}), data["graphs"].get(r["id"])))
    # single fields such as the real numbers come before classes of fields
    def order(row):
        domain = data["domains"].get(row["domain"], {})
        return (domain.get("kind") != "individual", not domain, domain.get("name", ""), *row["key"][1:])
    return inherit(sorted(rows.values(), key=order), m, data)


# a bound proved over a class of rings holds over every smaller class, and a bound proved for every n holds for each n


def raw_value(r):
    """A result's value in a form that two results can be compared by, such as ('expression', '2^(n+1)')."""
    v = r.get("value")
    if isinstance(v, int):
        return ("number", v)
    if isinstance(v, dict) and v.get("expression"):
        return (r["relation"] in ASYMPTOTIC, re.sub(r"\s+", "", v["expression"]))
    return None


def prime_factors(k):
    k, out, q = abs(k), set(), 2
    while q * q <= k:
        while k % q == 0:
            out.add(q); k //= q
        q += 1
    return out | ({k} if k > 1 else set())


# a class of domains that the record's characteristic alone does not describe
ODD_CHARACTERISTIC = {"D000014"}


def domain_within(inner, outer, domains):
    """Whether the scalar domain inner lies in the domain or class of domains outer."""
    if inner == outer:
        return True
    a, b = domains.get(inner, {}), domains.get(outer, {})
    if not a or b.get("kind") != "class" or a.get("type") not in ("field", "finite-field"):
        return False
    if outer in ODD_CHARACTERISTIC:
        return a.get("type") == "finite-field" and a.get("characteristic", 2) % 2 == 1
    if b.get("slug") == "ordered-fields":
        return a.get("slug") == "real-numbers"
    return b.get("type") == "field" and b.get("characteristic") is not None and a.get("characteristic") == b.get("characteristic")


def satisfies(r, a, base, domains):
    """Whether every ring that result r is about satisfies the assumption a on the base ring."""
    own = r.get("assumptions", [])
    if a in own:
        return True
    dom = domains.get(r.get("domain"), {})
    preds = {x["predicate"] for x in own}
    field = base in ("field", "finite-field") or dom.get("type") in ("field", "finite-field") or bool(preds & {"field", "algebraically-closed"})
    nonzero = field or bool(dom) or bool(preds & {"nonzero-ring", "integral-domain"})
    char = dom.get("characteristic", next((x["value"] for x in own if x["predicate"] == "characteristic-equal"), None))
    not_char = {x["value"] for x in own if x["predicate"] == "characteristic-not-equal"} | ({2} if r.get("domain") in ODD_CHARACTERISTIC else set())
    units = {x["value"] for x in own if x["predicate"] == "invertible"}
    closed = "algebraically-closed" in preds or dom.get("slug") == "complex-numbers"
    p, v = a["predicate"], a.get("value")
    if p == "field":
        return field
    if p == "nonzero-ring":
        # the tables leave the zero ring aside, as their labels do (see IMPLICIT)
        return True
    if p == "integral-domain":
        return field or dom.get("type") == "integral-domain"
    if p == "algebraically-closed":
        return closed
    if p == "characteristic-equal":
        return char is not None and char == v
    if p == "characteristic-not-equal":
        return v in not_char or (char is not None and char != v) or (nonzero and v in units and v in prime_factors(v))
    if p == "invertible" and isinstance(v, int):
        if v in units or v in (1, -1):
            return True
        return field and v != 0 and (char == 0 or (bool(char) and v % char != 0) or prime_factors(v) <= not_char)
    if p == "square" and isinstance(v, int):
        return v in (0, 1) or closed or (dom.get("slug") == "real-numbers" and v >= 0)
    if p in ("equals-domain", "in-domain"):
        return r.get("domain") == a.get("domain")
    return False


def holds_at(a, value):
    """Whether a condition on a size parameter holds at a fixed number."""
    v = a.get("value")
    checks = {"at-least": lambda: value >= v, "at-most": lambda: value <= v, "greater-than": lambda: value > v,
              "less-than": lambda: value < v, "equal": lambda: value == v, "not-equal": lambda: value != v,
              "positive": lambda: value > 0, "nonzero": lambda: value != 0}
    try:
        return checks[a["predicate"]]() if a["predicate"] in checks else False
    except TypeError:
        return False


def covers(general, r, base, domains):
    """Whether the bound of result general holds in the case that result r is about: every ring of r lies in the
    class of general, r fixes every parameter that general fixes, to the same value, and every condition of general
    on a size parameter holds for r."""
    if general.get("domain") and not (r.get("domain") and domain_within(r["domain"], general["domain"], domains)):
        return False
    fixed, own = r.get("parameters", {}), r.get("parameters", {})
    for k, v in general.get("parameters", {}).items():
        if k not in fixed:
            return False
        # a link such as m = n holds when the case fixes both parameters to one number
        if fixed[k] != v and not (isinstance(v, dict) and "parameter" in v and isinstance(fixed[k], int)
                                  and fixed.get(v["parameter"]) == fixed[k]):
            return False
    for a in general.get("assumptions", []):
        if a["predicate"] in RING_PREDICATES:
            if not satisfies(r, a, base, domains):
                return False
        elif a in r.get("assumptions", []):
            continue
        elif isinstance(own.get(a["parameter"]), int):
            if not holds_at(a, own[a["parameter"]]):
                return False
        elif a["predicate"] == "at-least" and isinstance(a.get("value"), int) and any(
                x["predicate"] == "at-least" and x["parameter"] == a["parameter"] and isinstance(x.get("value"), int)
                and x["value"] >= a["value"] for x in r.get("assumptions", [])):
            continue
        else:
            return False
    return True


def specialized(general, fixed, math):
    """What the bound of result general contributes to a row that fixes more parameters: the bound itself when it
    does not depend on them, its value at the fixed numbers otherwise, or nothing when that value is unknown."""
    extra = {k: v for k, v in fixed.items() if k not in general.get("parameters", {})}
    contribution = bound_cells(general, math)
    value = general.get("value")
    if not extra or isinstance(value, int):
        return contribution, raw_value(general)
    if general["relation"] in ASYMPTOTIC or evaluate is None or not all(isinstance(v, int) for v in extra.values()):
        return {}, None
    names = dict(extra)
    try:
        for name, d in (general.get("asymptotic") or {}).get("definitions", {}).items():
            names[name] = evaluate(d["expression"], names)
        number = evaluate(value["expression"], names)
    except Exception:
        return {}, None
    lower, upper = -((-number.numerator) // number.denominator), number.numerator // number.denominator
    cells = {"lower-bound": {"lower": lower}, "upper-bound": {"upper": upper},
             "exact": {"lower": lower, "upper": upper} if lower == upper else {}}.get(general["relation"], {})
    return cells, ("number", next(iter(cells.values()))) if cells else None


def inherit(rows, m, data):
    """Add to each row the bounds of every result that covers all of the row's cases, marking the result each such
    bound comes from, and drop a row whose own bounds are no better than these, moving its anchors to the row that
    the bound comes from."""
    base = m.get("parameters", {}).get(m.get("base_ring", ""), {}).get("type")
    domains, math = data["domains"], data.get("math")
    home = {r["id"]: i for i, row in enumerate(rows) for r in row["results"]}
    sources = [(r, i) for i, row in enumerate(rows) for r in row["results"]]
    found = []
    for i, row in enumerate(rows):
        best = {"lower": (None, None, None), "upper": (None, None, None)}
        for g, j in sources:
            if j == i or not all(covers(g, r, base, domains) for r in row["results"]):
                continue
            # of two rows that cover each other, the earlier one is the source
            if j > i and all(covers(r, g2, base, domains) for r in row["results"] for g2 in rows[j]["results"]):
                continue
            cells, raw = specialized(g, row["fixed"], math)
            for cell, pick in (("lower", max), ("upper", min)):
                if cells.get(cell) is not None:
                    new = tighter(best[cell][0], cells[cell], pick)
                    if new is not best[cell][0]:
                        best[cell] = (new, raw, g["id"])
        found.append(best)
    keep, target = [], {}
    for i, (row, best) in enumerate(zip(rows, found)):
        redundant = row["exact"] is None or isinstance(row["exact"], int)
        for cell, better in (("lower", lambda a, b: a > b), ("upper", lambda a, b: a < b)):
            own, (inherited, raw, source) = row[cell], best[cell]
            if own is None and inherited is None:
                continue
            if inherited is None:
                redundant = False
            elif own is None or (isinstance(own, int) and isinstance(inherited, int) and better(inherited, own)):
                row[cell], row["from"][cell] = inherited, source
            elif not (row["raw"].get(cell) == raw or (isinstance(own, int) and isinstance(inherited, int) and own == inherited)):
                redundant = False
        source = best["lower"][2] or best["upper"][2]
        # a row checked in Lean gives way only to a row that is checked in Lean too
        if redundant and source and (not row["formal"] or rows[home[source]]["formal"]):
            target[i] = home[source]
        else:
            keep.append(i)
    for i, j in target.items():
        while j in target:
            j = target[j]
        rows[j]["ids"] += rows[i]["ids"]
    return [rows[i] for i in keep]


def check_cell(checks, root):
    """Who or what checked a row, linking a Lean proof to its node in the proof graph."""
    cells = []
    for v, graph in checks:
        label = v.get("checker", {}).get("name") if v.get("method") == "proof-assistant" else v.get("method", "").replace("-", " ").capitalize()
        if graph:
            cells.append(f'<a href="{root}../{escape(graph[0])}/#node-{escape(graph[1])}">{escape(label)} · proof graph</a>')
        else:
            cells.append(escape(label))
    return "<br>".join(dict.fromkeys(cells))


def checked_by(row, root):
    """The checks of a row of results: its verification records, else Lean for a cited formalization, else Published
    for results that rest on the literature alone."""
    return check_cell(row["checks"], root) or ("Lean" if row.get("formal") else ("Published" if row["references"] else ""))


def field_row(row, domains):
    """Whether a row of bounds is about fields only, rather than more general rings."""
    if row["domain"] in domains:
        return domains[row["domain"]].get("type") in ("field", "finite-field")
    return row.get("base") in ("field", "finite-field") or any(a["predicate"] == "field" for a in row.get("assumptions", []))


def inherited_note(row, cell):
    """A link from a bound that a row takes from a wider class of rings, or from every n, to the result it comes from."""
    source = row.get("from", {}).get(cell)
    return f'<a class="limit" href="#{escape(source)}">proved more generally</a>' if source else ""


def values_table(rows, data, math, cites, root, extra=""):
    """Bounds on one measure over each field or ring, with their sources and checks."""
    body = "".join(
        # every result in the row has an anchor named by its ID, so that lists of results can link to it
        f'<tr><th scope="row">{"".join(f"<span id={chr(34)}{i}{chr(34)}></span>" for i in r.get("ids", []))}'
        f'{row_label(r, data["domains"], math, cites)}</th>'
        + "".join(f"<td>{v}{inherited_note(r, cell)}</td>" for v, cell in zip(cells([r["lower"], r["upper"]]), ("lower", "upper"))) +
        f'<td>{", ".join(cites.cite(key) for key in r["references"])}</td><td>{checked_by(r, root)}</td></tr>'
        for r in rows)
    first = "Field" if all(field_row(r, data["domains"]) for r in rows) else "Field or ring"
    return (f'<div class="table-scroll"><table class="data-table results"><thead><tr><th>{first}</th><th>Lower</th><th>Upper</th>'
            f'<th>Sources</th><th>Checked by</th></tr></thead><tbody>{body}{extra}</tbody></table></div>')


def interval(row):
    """A bound in a single cell: the exact value, both bounds, or the one that is known."""
    lower, upper = row["lower"], row["upper"]
    if row.get("exact") is not None:
        return str(row["exact"])
    if lower is not None and lower == upper:
        return str(lower)
    if lower is not None and upper is not None:
        return f"{lower} to {upper}"
    if lower is None and upper is None:
        return UNKNOWN
    return f"at least {lower}" if lower is not None else f"at most {upper}"


def overview_table(m, measures, data, math, root):
    """Several measures of one map side by side, one row for each field on which any is known."""
    columns = {slug: {r["key"]: r for r in recorded_rows(m, slug, data)} for slug, _ in measures}
    labels = {key: row for rows in columns.values() for key, row in rows.items()}
    keys = sorted(labels, key=lambda k: (data["domains"].get(k[0], {}).get("kind") != "individual", not k[0],
                                         data["domains"].get(k[0], {}).get("name", ""), *k[1:]))
    head = "".join(f"<th>{escape(title)}</th>" for _, title in measures)
    body = "".join(
        f'<tr><th scope="row">{row_label(labels[k], data["domains"], math)}</th>'
        + "".join(f'<td>{interval(columns[slug][k]) if k in columns[slug] else UNKNOWN}</td>' for slug, _ in measures) + "</tr>"
        for k in keys)
    return (f'<div class="table-scroll"><table class="data-table complexity"><caption><a href="{root}maps/{m["slug"]}/">'
            f'{escape(m["name"])}</a></caption><thead><tr><th>Field</th>{head}</tr></thead><tbody>{body}</tbody></table></div>')


def in_sentence(name):
    """A record name inside a sentence: its first letter lowered, unless the name starts with a proper noun."""
    first = name.split(" ")[0]
    if not name or first.split("-")[0] in PROPER_NOUNS or any(c.isupper() for c in first[1:]):
        return name
    return name[0].lower() + name[1:]


# first words of record names that are proper nouns and keep their capital inside a sentence
PROPER_NOUNS = {"Toeplitz", "Hankel", "Walsh", "Vandermonde", "Gram", "Cayley", "Hamilton", "Kronecker", "Clifford",
                "Lie", "Jordan", "Hecke", "Temperley", "Kiselman", "Motzkin", "Coppersmith", "Leibniz", "Novikov",
                "Schönhage", "Zorn", "Heisenberg", "Witt", "Brauer", "Hopf", "Grassmann", "Weyl", "Boolean", "Strassen"}


def sources_line(keys, cites, what="Sources"):
    """A sentence citing the database references that define or establish what precedes it."""
    keys = list(dict.fromkeys(k for k in keys if k))
    if not keys:
        return ""
    return f'<p class="sources">{what}: {", ".join(cites.cite(k) for k in keys)}.</p>'


# labels of record links that belong under further reading, rather than among a record's sources
READING_SUFFIXES = (", Wikipedia", ", Wolfram MathWorld")


def further_reading(record, content):
    """Further reading for a page: the content's list, then the record's encyclopedia links, without repeated URLs."""
    entries = [(r["label"], r["url"]) for r in content.get("further_reading", [])]
    entries += [(label, url) for label, url in record.get("links", {}).items() if label.endswith(READING_SUFFIXES)]
    seen, items = set(), []
    for label, url in entries:
        if url not in seen:
            seen.add(url)
            items.append(f'<li><a href="{escape(url)}">{escape(label)}</a></li>')
    return f'<section id="further-reading"><h2>Further reading</h2><ul class="link-list">{"".join(items)}</ul></section>' if items else ""


# how a relationship reads in a sentence about the map whose record states it
RELATION_PHRASES = {
    "restriction-of": "This map is a restriction of {}",
    "diagonal-of": "This map is the diagonal of {}",
    "specialization-of": "This map is a specialization of the {}",
    "subalgebra-of": "This map is the multiplication of a subalgebra of {}",
    "isomorphic-to": "This map is isomorphic to the {}",
    "uses": "This map uses the {}",
    "derived-from": "This map is derived from {}",
    "subfield-of": "This map comes from a subfield of {}",
}


RANK_MEASURES = [("tensor-rank", "Tensor rank"), ("border-rank", "Border rank")]
# the dyadic models without divisions, which the object overview prefers when a map has costs in several models
BASE_MODELS = {"MOD000003", "MOD000004"}


# short names of the models of computation in the object overview, by model slug and by preview key
MODEL_SHORT = {"separated-dyadic-circuits": "Dyadic circuits", "dyadic-straight-line-programs": "Dyadic programs",
               "dyadic-straight-line-programs-with-divisions": "Dyadic programs with divisions",
               "straight-line-programs": "Straight-line programs",
               "separated": "Dyadic circuits", "general": "Dyadic programs", "divisions": "Dyadic programs with divisions",
               "strict": "Strict dyadic programs", "unit": "Strict unit programs"}
TOTAL_MEASURES = ("total-operations", "total-operations-with-divisions")


def total_row(m, data):
    """Bounds over the real numbers on the total number of operations of a map, with the short name of the model in
    which they hold, preferring the dyadic models without divisions."""
    models = {}
    for r in data["results"]:
        measure = data["measures"].get((r["measure"]["id"], r["measure"]["version"]), {})
        if r["map"] == m["id"] and measure.get("slug") in TOTAL_MEASURES:
            models.setdefault((r["model"]["id"], r["model"]["version"]), measure["slug"])
    for (key, version), slug in sorted(models.items(), key=lambda x: (x[0][0] not in BASE_MODELS, x[0])):
        row = combined(r for r in recorded_rows(m, slug, data, {key}) if covers_reals(r))
        if row:
            model = data["model_records"].get((key, version), {})
            return row, MODEL_SHORT.get(model.get("slug"), model.get("name", key))
    return None, ""


def combined(rows):
    """One row from several rows of bounds that all hold over the real numbers, keeping the tightest bounds, the
    conditions on the base ring of each row without a domain that supplies one of them, and for each bound the
    lower limits, such as n >= 4, on the size parameters of the row that supplies it."""
    out = None
    for r in rows:
        if out is None:
            out = {**r, "lower": None, "upper": None, "exact": None, "conditions": [], "limits": {}}
        used = False
        for cell, pick in (("lower", max), ("upper", min), ("exact", max)):
            new = tighter(out[cell], r.get(cell), pick)
            if new is not out[cell]:
                used = True
                out["limits"][cell] = [a for a in r.get("assumptions", []) if a["predicate"] == "at-least"]
            out[cell] = new
        for a in [] if r["domain"] or not used else r.get("assumptions", []):
            if a["predicate"] in RING_PREDICATES and a["predicate"] not in IMPLICIT and a not in out["conditions"]:
                out["conditions"].append(a)
    return out


def db_triple(row):
    """Lower bound, upper bound, and exact value of a recorded row, as table cells."""
    lower, upper = row["lower"], row["upper"]
    exact = row.get("exact") or (lower if lower is not None and lower == upper else None)
    return ["" if lower is None else str(lower), "" if upper is None else str(upper), "" if exact is None else str(exact)]


def frontier_sections(m, data, math, cites, root):
    """For each model with a recorded Pareto front, the model's definition and a table of the front and its least total."""
    fronts, totals = {}, {}
    for r in data["results"]:
        measure = data["measures"].get((r["measure"]["id"], r["measure"]["version"]), {})
        if r["map"] != m["id"] or r.get("status") != "established" or r.get("review") != "accepted":
            continue
        if measure.get("slug") == "products-and-additions" and r["relation"] == "complete-frontier":
            fronts[r["model"]["id"]] = r
        elif measure.get("slug") == "total-operations" and r["relation"] == "exact":
            totals[r["model"]["id"]] = r
    parts = []
    for key in sorted(fronts):
        model = data["model_records"].get((key, fronts[key]["model"]["version"]), {})
        front = fronts[key]
        checks = [(data["verifications"].get(e["verification"], {}), data["graphs"].get(front["id"]))
                  for e in front["evidence"] if "verification" in e]
        rows = "".join(
            f'<tr><td>{p["costs"]["products"]}</td><td>{p["costs"]["additions"]}</td>'
            f'<td>{p["costs"]["products"] + p["costs"]["additions"]}</td></tr>' for p in front["value"]["points"])
        total = totals.get(key)
        least = f'The least total is {total["value"]}.' if total else ""
        sources = ", ".join(dict.fromkeys(cites.cite(e["citation"]["reference"]) for e in front["evidence"] if "citation" in e))
        # the front and its least total have anchors named by their IDs, so that lists of results can link to them
        ids = [front["id"]] + ([total["id"]] if total else [])
        parts += [f'<h4>{"".join(f"<span id={chr(34)}{i}{chr(34)}></span>" for i in ids)}{escape(model.get("name", key))}</h4>',
                  paragraphs(model.get("definition", ""), math, cites),
                  f'<p class="table-intro">Every pair of products and additions with which a computation of this kind computes the map '
                  f'is at least one of the pairs below in both counts. {least} Sources: {sources}. Checked by: {check_cell(checks, root)}.</p>',
                  f'<div class="table-scroll"><table class="data-table results"><thead><tr><th>Products</th><th>Additions</th>'
                  f'<th>Total</th></tr></thead><tbody>{rows}</tbody></table></div>']
    return parts


# what each measure of total cost or of additions counts
TOTAL_COUNTS = {"total-operations": "operations", "total-operations-with-divisions": "products, divisions, and additions",
                "additions": "additions"}


def total_sections(m, data, math, cites, root):
    """For each model in which only bounds on the total cost or on the number of additions are recorded, the model's
    definition and a table of the bounds over each field."""
    parts = []
    for slug in TOTAL_COUNTS:
        models, fronts = {}, set()
        for r in data["results"]:
            measure = data["measures"].get((r["measure"]["id"], r["measure"]["version"]), {})
            if r["map"] != m["id"] or r.get("status") != "established" or r.get("review") != "accepted":
                continue
            if measure.get("slug") == slug:
                models[r["model"]["id"]] = r["model"]["version"]
            elif measure.get("slug") == "products-and-additions" and r["relation"] == "complete-frontier":
                fronts.add(r["model"]["id"])
        for key in sorted(set(models) - fronts):
            rows = recorded_rows(m, slug, data, {key})
            if not rows:
                continue
            model = data["model_records"].get((key, models[key]), {})
            parts += [f'<h4>{escape(model.get("name", key))}</h4>', paragraphs(model.get("definition", ""), math, cites),
                      f'<p class="table-intro">Bounds on the least number of {TOTAL_COUNTS[slug]} in a computation of this kind:</p>',
                      values_table(rows, data, math, cites, root)]
    return parts


# measures that have sections of their own on a map page
SECTIONED = {"tensor-rank", "border-rank", "products-and-additions", *TOTAL_COUNTS}


def other_sections(m, data, math, cites, root):
    """For every other combination of model and measure with recorded bounds on the map, such as the products of a
    quadratic algorithm, the model's definition and a table of the bounds over each field."""
    pairs = {}
    for r in data["results"]:
        if r["map"] != m["id"] or r.get("status") != "established" or r.get("review") != "accepted":
            continue
        measure = data["measures"].get((r["measure"]["id"], r["measure"]["version"]), {})
        if measure.get("slug") and measure["slug"] not in SECTIONED:
            pairs[(r["model"]["id"], r["model"]["version"], measure["slug"])] = measure
    parts = []
    for (key, version, slug), measure in sorted(pairs.items()):
        rows = recorded_rows(m, slug, data, {key})
        if not rows:
            continue
        model = data["model_records"].get((key, version), {})
        parts += [f'<h4>{escape(model.get("name", key))}</h4>', paragraphs(model.get("definition", ""), math, cites),
                  f'<p class="table-intro">Bounds on the least number of {escape(in_sentence(measure.get("name", slug)))} '
                  f'in a computation of this kind:</p>', values_table(rows, data, math, cites, root)]
    return parts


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


def figure_html(fig, math):
    """A registered figure as the page's illustration, with its caption typeset."""
    if not fig:
        return ""
    return (f'<figure class="article-illustration svg-figure figure-{fig.key}">{fig.draw()}'
            f'<figcaption>{prose(fig.caption, math, Citations({}))}</figcaption></figure>')


def map_figure(m, content, object_content, math, owner_slug=None):
    """The map's illustration: the figure its content names, the multiplication table or product figure of its
    object's content, and otherwise the registered figure of the map or of its operation."""
    operation = m.get("operation") or m["definition"].get("operation")
    named = content.get("figure")
    if named and named != "multiplication-table":
        return figure_html(figures.figure(named), math)
    if operation == "multiplication" and "multiplication_table" in object_content and not m.get("preview"):
        return multiplication_table(object_content["multiplication_table"], math,
                                    "Products of basis elements, with the row element on the left.")
    if operation == "multiplication" and "product_figure" in object_content:
        figure = object_content["product_figure"]
        return (f'<figure class="article-illustration formula-figure"><div class="formula-panel compact">{math(figure["formula"], display=True)}</div>'
                f'<figcaption>{prose(figure["caption"], math, Citations({}))}</figcaption></figure>')
    return figure_html(figures.for_map(m, owner_slug), math)


def preview_tag(m):
    return '<span class="preview-mark" title="Preview data, not a catalogue record">◇</span>' if m.get("preview") else ""


def object_page(o, content, data, settings, math):
    cites = Citations({**data.get("catalogue_references", {}), **data.get("references", {}), **content.get("references", {})})
    domains = data["domains"]
    maps = [m for m in data["maps"] if algebra_of(m) == o["id"] or o["id"] in m.get("objects", [])
            or any(s.get("object") == o["id"] for s in [*m["inputs"], m["output"]])]
    objects = {x["id"]: x for x in data["objects"]}
    parameters = o.get("parameters", {})
    base = parameters.get(o.get("base_ring", ""), {})
    domain_label = scalar_words(base, domains)[1]
    always = [PROPERTIES.get(p["property"], p["property"]) for p in o.get("properties", [])
              if p["value"] is True and not p.get("assumptions")]
    kind = "Algebra" if "algebra" in o.get("tags", []) else "Loop" if "loop" in o.get("tags", []) else "Object"
    tags = [("Domain", escape(domain_label))] if o.get("base_ring") else []
    tags += [("Type", kind),
            *([("Dimension", math(dimension_latex(o["dimension"])))] if "dimension" in o else []),
            ("Properties", escape(" · ".join(always)) or "–")]
    family_names = {x["id"]: x for x in data.get("families", [])}
    for key in o.get("families", []):
        tags.insert(2, ("Family", f'<a href="../../families/{family_names[key]["slug"]}/">{escape(family_names[key]["name"])}</a>'))

    # the illustration floats beside the introduction, like a figure in a textbook
    figure = figure_html(figures.for_object(o, content.get("figure"), {x["id"]: x for x in data.get("families", [])},
                                            settings.get("categories", [])), math)

    # the opening paragraphs come first, so that their citations are numbered first
    intro, history = content.get("introduction", o.get("summary", "")), content.get("history", "")
    lead = paragraphs(intro, math, cites) + paragraphs(history, math, cites)

    # Definitions and conventions
    construction = o["construction"]
    parameter_text = "".join(
        f"<li>{math(name)}: {escape(scalar_words(p, domains)[0])}. {prose(p.get('description', ''), math, cites)}</li>"
        for name, p in parameters.items())
    coefficient = domains.get(construction.get("coefficient_ring", ""), {})
    basis = ", ".join(o.get("basis", []))
    definitions = [
        "<h3>Parameters</h3>", f'<ul class="plain">{parameter_text}</ul>',
        "<h3>Construction</h3>", paragraphs(construction["definition"], math, cites),
        sources_line(o.get("references", []), cites),
    ]
    # a module over the base ring: its basis if listed, its rank, and where the structure constants lie
    if o.get("base_ring") and "dimension" in o:
        rank = math(dimension_latex(o["dimension"]))
        opening = f"The basis is {math(basis)}, so the algebra" if basis else "The algebra"
        constants = f", and the structure constants lie in {math(coefficient['symbol'])}" if coefficient.get("symbol") else ""
        definitions.append(f"<p>{opening} is free of rank {rank} over {math(o['base_ring'])}{constants}.</p>")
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
                          f'<td class="verdict {verdict.lower()}">{verdict}{scope}</td><td>{prose(p.get("justification", ""), math, cites)}'
                          f'{"".join(" " + cites.cite(k) for k in p.get("references", []))}</td></tr>')
    definitions += ["<h3>Properties</h3>", f'<table class="data-table properties"><tbody>{"".join(properties)}</tbody></table>']

    map_list = "".join(f'<li><a href="../../maps/{m["slug"]}/">{escape(m["name"])}</a>{preview_tag(m)}: '
                       f'{prose(m.get("summary", ""), math, cites)}</li>' for m in maps)
    measures, complexity = settings.get("measures", {}), data.get("complexity", {})
    # maps with recorded rank results get one table each, with a row for every field
    ranked = [m for m in maps if any(recorded_rows(m, slug, data) for slug, _ in RANK_MEASURES)] if content.get("complexity_layout") == "by-field" else []
    rows, recorded, marks = [], False, {}
    for m in [m for m in maps if m not in ranked]:
        entry = complexity.get(m["id"])
        bilinear = map_kind(m) == "Bilinear"
        # a rank proved over the reals, the ordered fields, or every field of characteristic other than some p
        real_rank = combined(r for r in recorded_rows(m, "tensor-rank", data) if covers_reals(r))
        total, model = total_row(m, data)
        if real_rank or total:
            tensor = db_triple(real_rank) if real_rank else ["", "", ""]
            cost = db_triple(total) if total else ["", "", ""]
        elif entry:
            real = next((r for r in entry.get("tensor_rank", []) if r["field"] == r"\mathbb{R}"), None)
            tensor = triple(real, math) if real else ["", "", ""]
            cost = triple(entry["dyadic"], math) if "dyadic" in entry else ["", "", ""]
            model = MODEL_SHORT.get(entry.get("dyadic", {}).get("model"), "")
        else:
            tensor = bounds(data["results"], m["id"], measures.get("tensor-rank", [])) if bilinear else ["", "", ""]
            cost = bounds(data["results"], m["id"], measures.get("total-operations", []))
        recorded = recorded or any([*tensor, *cost])
        # a dagger marks a map whose bounds hold under a condition on the base ring, explained under the table
        both = [*(real_rank or {}).get("conditions", []), *(total or {}).get("conditions", [])]
        # over a field a characteristic other than p means that p is invertible, and over a ring the latter suffices
        both = [{"parameter": a["parameter"], "predicate": "invertible", "value": a["value"]}
                if a["predicate"] == "characteristic-not-equal" and a.get("value") else a for a in both]
        unique = [a for i, a in enumerate(both) if a not in both[:i]]
        words = reported_conditions({"conditions": unique}, math, cites)
        key = json.dumps(sorted(json.dumps(a, sort_keys=True) for a in unique)) if words else ""
        if key and key not in marks:
            marks[key] = ("†‡§¶"[len(marks)] if len(marks) < 4 else str(len(marks) + 1), "When " + " and ".join(words) + ".")
        mark = marks[key][0] if key else ""
        # tensor rank is defined only for bilinear maps
        tensor, cost = cells(tensor, bilinear), cells(cost)
        # a bound that holds only from some size on, such as n >= 4, says so in its cell
        for values, row in ((tensor, real_rank), (cost, total)):
            for i, cell in enumerate(("lower", "upper", "exact")):
                limits = [a for a in (row or {}).get("limits", {}).get(cell, []) if isinstance(a.get("value"), int) and a["value"] > 1]
                if limits and values[i] not in (UNKNOWN, NOT_APPLICABLE):
                    values[i] += '<span class="limit">' + ", ".join(math(rf"{a['parameter']} \geq {a['value']}") for a in limits) + "</span>"
        rows.append(f'<tr><th scope="row"><a href="../../maps/{m["slug"]}/">{escape(m["name"])}</a>{preview_tag(m)}'
                    f'{f"<sup>{mark}</sup>" if mark else ""}</th>'
                    + "".join(f"<td>{v}</td>" for v in [*tensor, *cost]) + f'<td class="model">{escape(model)}</td></tr>')
    table = (f'<table class="data-table complexity"><thead><tr><th rowspan="2">Map</th><th colspan="3">Tensor rank over {math(r"\mathbb{R}")}</th>'
             f'<th colspan="3">Total operations</th><th rowspan="2">Model</th></tr><tr><th>Lower</th><th>Upper</th><th>Exact</th>'
             f'<th>Lower</th><th>Upper</th><th>Exact</th></tr></thead><tbody>{"".join(rows)}</tbody></table>')
    after = []
    if ranked:
        overview = "".join(overview_table(m, RANK_MEASURES, data, math, "../../") for m in ranked)
        if content.get("complexity"):
            overview = paragraphs(content["complexity"], math, cites) + overview
        table = "" if not rows else table
    if not recorded and not ranked:
        after.append('<p class="note">No complexity results are recorded for these maps yet.</p>')
    after += [f'<p class="note"><sup>{mark}</sup> {note}</p>' for mark, note in marks.values()]
    if data.get("notes", {}).get(o["id"]):
        after.append(paragraphs(data["notes"][o["id"]], math, cites))

    reading = further_reading(o, content)
    title_symbol = math(content.get("title_symbol", o.get("symbol", "")))
    preview = any(m.get("preview") for m in maps)
    body = f"""<article class="article">
<nav class="crumbs" aria-label="Breadcrumb"><a href="../../index.html">Catalogue</a> › {escape(o["name"])}</nav>
<div class="article-top">{figure}
{article_head(o["name"], title_symbol, f"Object {escape(o['id'])}")}
{tag_list(tags)}
<section class="lead">{lead}</section>
</div>
{reading}
<section id="definitions"><h2>Definitions and conventions</h2>{"".join(definitions)}</section>
{f'<section id="maps"><h2>Maps</h2><ul class="map-list">{map_list}</ul></section>' if maps else ""}
{f'<section id="complexity"><h2>Computational complexity</h2>{overview if ranked else ""}{chr(60) + "div class=" + chr(34) + "table-scroll" + chr(34) + chr(62) + table + "</div>" if table else ""}{"".join(after)}</section>' if maps else ""}
{cites.section()}
</article>"""
    return page(o["name"], body, None, preview, root="../../")


def map_page(m, content, object_content, data, settings, math):
    root = "../../"
    cites = Citations({**data.get("catalogue_references", {}), **data.get("references", {}),
                       **object_content.get("references", {}), **content.get("references", {})})
    objects = {x["id"]: x for x in data["objects"]}
    # maps on spaces of matrices or vectors belong to no algebra
    owner = objects.get(algebra_of(m))
    base = m.get("parameters", {}).get(m.get("base_ring", ""), {})
    domain_label = scalar_words(base, data["domains"])[1]
    dimensions = [s.get("dimension") or objects[s["object"]].get("dimension") for s in [*m["inputs"], m["output"]]]
    sizes = [dimension_text(d) for d in dimensions]
    fmt = m.get("format") or ("×".join(sizes) if m["kind"] == "multilinear"
                              else f"{'×'.join(sizes[:-1])} → {sizes[-1]}")
    tags = [("Domain", escape(domain_label)), ("Kind", escape(map_kind(m))), ("Format", escape(fmt))]
    if owner:
        tags.append(("Algebra", f'<a href="{root}objects/{owner["slug"]}/">{escape(owner["name"])}</a>'))

    figure = map_figure(m, content, object_content, math, owner["slug"] if owner else None)

    lead = paragraphs(content.get("introduction", m.get("summary", "")), math, cites)
    symbols = [s.get("symbol") for s in m["inputs"]]
    spaces = ", ".join(f"{math(sym)}" for sym in symbols if sym)
    first = m["inputs"][0]
    ring = f"{math(m.get('base_ring', ''))} that is {escape(scalar_words(base, data['domains'])[0])}"
    owner_link = f'<a href="{root}objects/{owner["slug"]}/">{escape(in_sentence(owner["name"]))}</a>' if owner else ""
    if not owner:
        where = f"{math(space_symbol(first, objects, m.get('base_ring', 'R')))}, over a base ring {ring}"
    elif first.get("object") == owner["id"]:
        where = f"{math(space_symbol(first, objects, m.get('base_ring', 'R')))}, the {owner_link} over a base ring {ring}"
    else:
        where = f"{math(space_symbol(first, objects, m.get('base_ring', 'R')))}, built from the {owner_link} over a base ring {ring}"
    definition = m["definition"]
    symbol = m.get("symbol", "")
    if r"\mapsto" in symbol:
        # a symbol such as q ↦ q² already names the inputs, so the sentence states the spaces in words
        inputs = f"<p>The map {math(symbol)} takes {spaces} in {where}, and its values lie in {math(space_symbol(m['output'], objects, m.get('base_ring', 'R')))}.</p>"
    else:
        inputs = f"<p>The map {map_signature(m, objects, math)} takes {spaces} in {where}.</p>"
    parts = [
        "<h3>Inputs and output</h3>",
        inputs,
        # the description introduces the variables, so it comes before the formula that uses them
        "<h3>Definition</h3>", paragraphs(definition.get("description", ""), math, cites),
        f'<p class="display">{math(definition["expression"], display=True)}</p>',
        sources_line([*m.get("references", []), *(owner.get("references", []) if owner else [])], cites),
    ]
    if content.get("coordinates"):
        parts += [f"<p>{prose(content.get('coordinates_intro', ''), math, cites)}</p>",
                  f'<p class="display">{math(content["coordinates"], display=True)}</p>']
    if m["kind"] == "polynomial":
        poly = m.get("polynomial", {})
        parts.append(f"<p>The coordinates are {'homogeneous ' if poly.get('homogeneous') else ''}polynomials of total degree "
                     f"{poly.get('degree')}, and two such maps are equal when their polynomials have the same coefficients "
                     f"{'(formal equality)' if poly.get('equality') == 'formal' else '(equality as functions)'}.</p>")
    if m["kind"] == "rational":
        parts.append("<p>The coordinates are quotients of polynomials, and the map is defined at the inputs where their "
                     "denominators are invertible. Two such maps are equal when they agree as rational functions.</p>")
    for rel in m.get("relationships", []):
        target = next((x for x in data["maps"] if x["id"] == rel["map"]), None)
        if target:
            link = f'<a href="{root}maps/{target["slug"]}/">{escape(in_sentence(target["name"]))}</a>'
            scope = (" when " + ", ".join(math(condition(a, data["domains"])) for a in rel["assumptions"])
                     if rel.get("assumptions") else "")
            parts.append(f'<p>{RELATION_PHRASES.get(rel["type"], "This map is related to {}").format(link)}{scope}. '
                         f'{prose(rel.get("description", ""), math, cites)}</p>')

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
        ]
        tensor = recorded_rows(m, "tensor-rank", data)
        if tensor:
            # bounds from the literature that are not yet records follow the recorded ones
            shown = {data["domains"].get(r["domain"], {}).get("symbol") for r in tensor}
            others = [r for r in entry.get("tensor_rank", []) if r["field"] not in shown and r["field"] != r"\mathbb{Q}"]
            complexity.append(values_table(tensor, data, math, cites, root, rank_rows(others, math, cites, root)))
        else:
            complexity.append(rank_table(entry["tensor_rank"], math, cites, root) if entry.get("tensor_rank") else none_yet("tensor rank"))
        for note in (entry.get("tensor_rank_note"), content.get("tensor_rank")):
            if note:
                complexity.append(paragraphs(note, math, cites))
        complexity += [
            "<h4>Border rank</h4>",
            f"<p>The border rank is the least {math('r')} for which the map is a limit of maps of tensor rank {math('r')}, "
            f"so that it can be computed approximately with {math('r')} products depending on a parameter {math(r't \to 0')}.</p>",
        ]
        border = recorded_rows(m, "border-rank", data)
        if border:
            complexity.append(values_table(border, data, math, cites, root))
        else:
            complexity.append(rank_table(entry["border_rank"], math, cites, root) if entry.get("border_rank") else none_yet("border rank"))
        if content.get("border_rank"):
            complexity.append(paragraphs(content["border_rank"], math, cites))
    complexity.append("<h3>Arithmetic complexity</h3>")
    if entry.get("products_note"):
        complexity.append(paragraphs(entry["products_note"], math, cites))
    recorded_fronts = frontier_sections(m, data, math, cites, root)
    recorded_fronts += total_sections(m, data, math, cites, root)
    recorded_fronts += other_sections(m, data, math, cites, root)
    complexity += recorded_fronts
    dyadic = None if recorded_fronts else entry.get("dyadic")
    if dyadic:
        model = dyadic["model"]
        complexity += [f"<h4>{MODEL_TITLES[model]}</h4>", paragraphs(models.get(model, SEPARATED_MODEL), math, cites)]
        complexity.append(paragraphs(dyadic.get("summary", ""), math, cites))
        complexity.append(graph_link(dyadic, dyadic.get("proof_label", "these results"), root))
        if dyadic.get("front"):
            complexity += [f'<p class="table-intro">The best known programs for each number of products, with the proved lower bound on their total cost:</p>',
                           front_table(dyadic["front"], math, root)]
    elif not recorded_fronts and not entry.get("products_note"):
        complexity.append(none_yet("arithmetic complexity"))

    title_symbol = math(symbol) if symbol and r"\mapsto" not in symbol else ""
    record = f"Map {escape(m['id'])}" if not m.get("preview") else "Preview map, not yet a catalogue record"
    body = f"""<article class="article">
<nav class="crumbs" aria-label="Breadcrumb"><a href="{root}index.html">Catalogue</a> › {f'<a href="{root}objects/{owner["slug"]}/">{escape(owner["name"])}</a> › ' if owner else ""}{escape(m["name"])}</nav>
<div class="article-top">{figure}
{article_head(m["name"], title_symbol, record)}
{tag_list(tags)}
{f'<section class="lead">{lead}</section>' if lead else ""}
</div>
{further_reading(m, content)}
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


def family_page(f, data, stats, math, content=None, settings=None):
    root = "../../"
    content = content or {}
    families = {x["id"]: x for x in data["families"]}
    figure = figure_html(figures.figure(content["figure"]) if content.get("figure") else
                         figures.for_family(f, families, (settings or {}).get("categories", [])), math)
    cites = Citations({**data.get("catalogue_references", {}), **content.get("references", {})})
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
    # a written introduction replaces the record's summary and description at the top of the page
    if content.get("introduction"):
        lead = paragraphs(content["introduction"], math, cites)
    else:
        lead = paragraphs(f.get("summary", ""), math, cites) + paragraphs(f.get("description", ""), math, cites)
    lead += sources_line(f.get("references", []), cites)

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

    reading = further_reading(f, content)
    if reading:
        sections.insert(0, reading)
    links = "".join(f'<li><a href="{escape(url)}">{escape(label)}</a></li>' for label, url in f.get("links", {}).items()
                    if not label.endswith(READING_SUFFIXES))
    if links:
        sections.append(f'<section id="sources"><h2>Sources</h2><ul class="link-list">{links}</ul></section>')
    body = f"""<article class="article">
<nav class="crumbs" aria-label="Breadcrumb"><a href="{root}index.html">Catalogue</a>{crumbs} › {escape(f["name"])}</nav>
<div class="article-top">{figure}
{article_head(f["name"], math(f["symbol"]) if f.get("symbol") else "", f"Family {escape(f['id'])}")}
{tag_list(tags)}
<section class="lead">{lead}</section>
</div>
{"".join(sections)}
{cites.section()}
</article>
{'<script src="' + root + 'assets/census.js"></script>' if censuses else ""}"""
    return page(f["name"], body, None, False, root=root)
