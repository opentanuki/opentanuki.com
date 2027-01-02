"""Pages for objects and maps, written as articles from their records and content files."""

from html import escape
import json
import re
import subprocess

import figures
import incremental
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
        # a class of domains offers a choice, while an individual domain, such as the rational numbers, is fixed
        article = "the" if domain.get("kind") == "individual" else "one of the"
        return f"{article} {name[0].lower()}{name[1:]}", name
    kind = parameter.get("type", "")
    return PARAMETER_TYPES.get(kind, (kind, kind))


PROPERTIES = {"unital": "Unital", "associative": "Associative", "alternative": "Alternative",
              "commutative": "Commutative", "division-algebra": "Division algebra", "symmetric": "Symmetric",
              "anticommutative": "Anticommutative", "flexible": "Flexible", "power-associative": "Power-associative",
              "lie": "Lie algebra", "jordan": "Jordan algebra", "simple": "Simple", "semisimple": "Semisimple",
              "local": "Local", "nilpotent": "Nilpotent", "frobenius": "Frobenius", "field": "Field",
              # groups, loops, quasigroups, and other structures with one operation
              "abelian": "Abelian", "cyclic": "Cyclic", "solvable": "Solvable", "supersolvable": "Supersolvable",
              "perfect": "Perfect", "p-group": "p-group", "finite": "Finite", "moufang": "Moufang",
              "left-bol": "Left Bol", "right-bol": "Right Bol", "bruck": "Bruck", "inverse-property": "Inverse property",
              "c-loop": "C-loop", "cc-loop": "Conjugacy closed", "automorphic": "Automorphic",
              "diassociative": "Diassociative", "idempotent": "Idempotent", "medial": "Medial",
              "totally-symmetric": "Totally symmetric", "unipotent": "Unipotent", "connected": "Connected",
              "compact": "Compact", "reductive": "Reductive",
              # rings and fields
              "integral-domain": "Integral domain", "division-ring": "Division ring", "reduced": "Reduced",
              "artinian": "Artinian", "noetherian": "Noetherian", "principal-ideal-domain": "Principal ideal domain",
              "unique-factorization-domain": "Unique factorization domain", "euclidean-domain": "Euclidean domain",
              "dedekind-domain": "Dedekind domain", "perfect-field": "Perfect field", "separable": "Separable",
              "normal": "Normal", "galois": "Galois", "irreducible": "Irreducible"}

# the order of maps wherever they are listed: an object's defining product first (its multiplication, bracket, or
# structure operation), then addition, then the other natural maps in this order, then the commutator and the
# associator, which measure how far the product is from commutative and associative
MAP_TIERS = [
    ["multiplication", "bracket", "operation", "group-operation", "loop-operation", "quasigroup-operation",
     "magma-operation", "matrix-multiplication", "simultaneous-matrix-product", "structured-matrix-product"],
    ["addition"],
    ["squaring", "inverse", "inversion", "division", "left-division", "right-division", "conjugation",
     "conjugation-action", "anti-involution", "reversion", "grade-involution", "clifford-conjugation",
     "group-involution", "transpose", "conjugate-transpose", "antipode", "norm", "field-norm", "trace",
     "field-trace", "determinant", "adjugate", "characteristic-polynomial", "permanent", "frobenius",
     "quadratic-representation", "jordan-triple-product", "p-map", "killing-form", "weight", "evolution-operator",
     "comultiplication", "fourier-transform", "hadamard-product"],
    ["commutator", "group-commutator", "associator"],
]
_MAP_RANK = {op: (tier, i) for tier, ops in enumerate(MAP_TIERS) for i, op in enumerate(ops)}


def map_order(m, variant=False):
    """The sort key of a map: its tier and place among the natural maps, then catalogue records before previews,
    then the order of the records' identifiers. A variant of a product (restricted to a subspace, specialized
    from another map of the same object, or a preview) is one of the other natural maps, after the standard ones."""
    operation = m.get("operation") or m.get("definition", {}).get("operation") or m.get("type")
    tier, place = _MAP_RANK.get(operation, (2, len(MAP_TIERS[2])))
    if tier == 0 and (variant or m.get("preview")):
        tier, place = 2, len(MAP_TIERS[2])
    return (tier, place, bool(m.get("preview")), m.get("id", ""), m.get("name", ""))


def map_order_among(maps):
    """The sort key of map_order, which recognizes a variant of a product from the maps it is related to."""
    owners = {m["id"]: {algebra_of(m), *m.get("objects", [])} - {None} for m in maps}

    def variant(m):
        for r in m.get("relationships", []):
            if r["type"] in ("restriction-of", "uses", "derived-from", "diagonal-of"):
                return True
            if r["type"] == "specialization-of" and owners.get(r.get("map"), set()) & owners[m["id"]]:
                return True
        return False
    return lambda m: map_order(m, variant(m))


# how each kind of structure is named on its page, and how its algebra over a base ring is called
STRUCTURES = {"algebra": "Algebra", "magma": "Magma", "semigroup": "Semigroup", "monoid": "Monoid", "group": "Group",
              "quasigroup": "Quasigroup", "loop": "Loop", "quandle": "Quandle", "rack": "Rack", "ring": "Ring",
              "field": "Field", "field-extension": "Field extension", "algebraic-group": "Lie group",
              "representation": "Representation"}
ALGEBRA_NAMES = {"magma": "magma algebra", "semigroup": "semigroup algebra", "monoid": "monoid algebra",
                 "group": "group algebra", "quasigroup": "quasigroup algebra", "loop": "loop algebra",
                 "quandle": "quandle algebra", "rack": "rack algebra"}
# how a relationship reads in the list of related structures when the record gives no sentence for it: the gloss
# on the page of the record that states it, and the gloss on the target's page, where "{noun}" names the page's
# own structure and "{kind}" the kind of algebra of a structure, such as group algebra
OBJECT_RELATIONS = {
    "algebra-of": ("This is its {kind}.", "Its {kind} over a base ring."),
    "lie-algebra-of": ("This is its Lie algebra.", "Its Lie algebra."),
    "representation-of": ("This is one of its representations.", "A representation of this {noun}."),
    "isomorphic-to": ("Isomorphic to this {noun}.", "Isomorphic to this {noun}."),
    "subalgebra-of": ("Contains this {noun} as a subalgebra.", "A subalgebra of this {noun}."),
    "has-subalgebra": ("A subalgebra of this {noun}.", "Contains this {noun} as a subalgebra."),
    "specialization-of": ("A family of which this {noun} is a member.", "A specialization of this {noun}."),
    "has-specialization": ("A specialization of this {noun}.", "A family of which this {noun} is a member."),
    "derived-from": ("The {noun} from which this one is derived.", "Derived from this {noun}."),
}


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


FORMULAS = incremental.Store("formulas")


def katex_version():
    """A digest of the typesetting code: the script and the KaTeX package it loads."""
    package = ROOT / "node_modules" / "katex" / "package.json"
    return incremental.code_version(ROOT / "tools" / "katex.cjs", *([package] if package.is_file() else []))


class MathML:
    """Collects formulas while pages are written and typesets them in one KaTeX run."""

    def __init__(self):
        self.formulas = []

    def __call__(self, tex, display=False):
        self.formulas.append({"tex": tex, "display": display})
        return f"\x00math{len(self.formulas) - 1}\x00"

    def finish(self, documents):
        """The documents with their formulas typeset. KaTeX runs only on formulas that no earlier build typeset
        with the same KaTeX, since its output for a formula never changes."""
        return dict(self.rendered_pages(documents))

    def rendered_pages(self, documents):
        """Yield one typeset page at a time so the release never holds two complete catalogues."""
        if not self.formulas:
            yield from documents.items()
            return
        version = katex_version()
        keys = [incremental.digest(version, f["tex"], f["display"]) for f in self.formulas]
        raw = {key: FORMULAS.get(key) for key in dict.fromkeys(keys)}
        missing = [key for key, text in raw.items() if text is None]
        if missing:
            first = {key: i for i, key in reversed(list(enumerate(keys)))}
            run = subprocess.run(["node", str(ROOT / "tools/katex.cjs")],
                                 input=json.dumps([self.formulas[first[key]] for key in missing]),
                                 capture_output=True, text=True)
            if run.returncode:
                raise SystemExit(run.stderr)
            for key, text in zip(missing, json.loads(run.stdout)):
                FORMULAS.put(key, text)
                raw[key] = text
        rendered = {key: prefix_minus(double_struck(value)) for key, value in raw.items()}
        token = re.compile("\x00math(\\d+)\x00")
        for path, text in documents.items():
            yield path, token.sub(lambda m: rendered[keys[int(m[1])]], text)


class Citations:
    """Numbers references in order of first citation and formats them in APA style, typesetting the formulas in
    their titles with the page's MathML collector when one is given."""

    def __init__(self, entries, math=None):
        self.entries, self.order, self.math = entries, [], math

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
        items = "".join(f'<li id="ref-{n}">{apa(self.entries[key], self.math)}</li>' for n, key in enumerate(self.order, 1))
        return f'<section id="references"><h2>References</h2><ol class="references">{items}</ol></section>'


def title_html(title, math=None):
    """A title as HTML, with its $...$ formulas typeset by the MathML collector when one is given."""
    if math is None:
        return escape(title)
    return "".join(math(part[1:-1]) if len(part) > 2 and part.startswith("$") and part.endswith("$") else escape(part)
                   for part in re.split(r"(\$[^$]+\$)", title))


def apa(entry, math=None):
    authors = entry["authors"]
    title = title_html(entry["title"], math)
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
        text += f"{title}. {source}."
    elif "book" in entry:
        editors = entry.get("editors", [])
        eds = (", ".join(editors) + (" (Eds.)," if len(editors) > 1 else " (Ed.),")) if editors else ""
        pages = f" (pp. {escape(str(entry['pages']))})" if "pages" in entry else ""
        text += f"{title}. In {escape(eds)} <i>{escape(entry['book'])}</i>{pages}."
        if entry.get("source"):
            text += f" {escape(entry['source'])}."
    else:
        text += f"<i>{title}</i>"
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
        elif part.startswith("[@") and cites is not None:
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


GREEK = {"alpha", "beta", "gamma", "delta", "epsilon", "zeta", "eta", "theta", "lambda", "mu", "nu", "xi", "pi",
         "rho", "sigma", "tau", "phi", "chi", "psi", "omega"}


def condition(assumption, domains):
    """An assumption as LaTeX, such as char R ≠ 2, with a parameter named after a Greek letter written as one."""
    p, predicate = assumption["parameter"], assumption["predicate"]
    p = "\\" + p if p in GREEK else p
    v = value_latex(assumption.get("value"))
    forms = {
        "characteristic-not-equal": lambda: rf"\operatorname{{char}}\,{p} \neq {assumption['value']}",
        "characteristic-equal": lambda: rf"\operatorname{{char}}\,{p} = {assumption['value']}",
        "nonzero-ring": lambda: rf"{p} \neq 0",
        "equals-domain": lambda: rf"{p} = {domains[assumption['domain']]['symbol']}",
        "invertible": lambda: rf"{v} \in {p}^\times",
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
        "congruent": lambda: rf"{p} \equiv {v} \pmod{{{assumption.get('modulus')}}}",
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
    # a degree that depends on the parameters, such as n + 1, is shown as its formula
    if isinstance(degree, dict):
        degree = degree.get("expression")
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
    return f'{root}../graphs/{escape(entry["proof"])}/{node}'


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


def series(items):
    """Items joined as an English series with the Oxford comma: 2; 2 and 3; 2, 3, and 5."""
    if len(items) <= 2:
        return " and ".join(items)
    return ", ".join(items[:-1]) + ", and " + items[-1]


def ring_words(a, math, cites=None):
    """A condition on the base ring as words that follow the name of a class of rings or fields."""
    if a["predicate"] == "characteristic-not-equal":
        return f"of characteristic other than {a['value']}"
    if a["predicate"] == "characteristic-equal":
        return f"of characteristic {a['value']}"
    if a["predicate"] == "invertible":
        return f"in which {math(value_latex(a['value']))} is invertible"
    if a["predicate"] == "square":
        return f"in which {math(value_latex(a['value']))} is a square"
    if a["predicate"] == "custom":
        text = prose(a["condition"], math, cites) if cites else escape(a["condition"])
        # a condition written as "with ..." reads as it stands, and any other as "in which ..."
        return text if a["condition"].startswith("with ") else "in which " + text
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
    # several excluded characteristics read as one phrase, such as of characteristic other than 2, 3, and 5
    excluded = [a["value"] for a in ring if a["predicate"] == "characteristic-not-equal"]
    ring = [a for a in ring if a["predicate"] != "characteristic-not-equal"]
    words = ([f"of characteristic other than {series([str(v) for v in excluded])}"] if excluded else [])
    words += [ring_words(a, math, cites) or "with " + math(condition(a, domains)) for a in ring]
    if row["domain"] in domains:
        base = escape(domains[row["domain"]]["name"])
    else:
        named = any(a["predicate"] == "custom" and re.search(r"\bR\b", a["condition"]) for a in ring)
        base = ("Fields" if fields else "Rings") + (" " + math("R") if named else "")
    return base + " " + series(words) + suffix


# fixed domains that the overview tables reason about by identifier
REALS, COMPLEX, ORDERED_FIELDS, ODD_FINITE_FIELDS = "D000001", "D000013", "D000011", "D000014"
ORDERED_MEMBERS = {"D000001", "D000015"}
FIELD_TYPES = {"field", "finite-field"}
# every finite field, which the records have no domain for, as a class for the overview of maps over finite fields
FINITE_FIELDS = "finite-fields"
EVERY_FINITE_FIELD = {"id": FINITE_FIELDS, "name": "Finite fields", "kind": "class", "type": "finite-field"}


def domain_contains(outer, inner, domains):
    """Whether every member of the domain inner belongs to the domain outer, as the real numbers belong to the
    fields of characteristic 0 and the field with 4 elements to the fields of characteristic 2."""
    if outer == inner:
        return True
    a, b = domains.get(outer, {}), domains.get(inner, {})
    if outer == FINITE_FIELDS:
        return b.get("type") == "finite-field"
    if a.get("kind") != "class" or not b:
        return False
    if outer == ORDERED_FIELDS:
        return inner in ORDERED_MEMBERS
    if outer == ODD_FINITE_FIELDS:
        return b.get("type") == "finite-field" and b.get("characteristic", 2) % 2 == 1
    return (a.get("characteristic") is not None and b.get("characteristic") == a["characteristic"]
            and b.get("type") in FIELD_TYPES)


def characteristics(field, domains):
    """The characteristics of the members of a domain, as a set, or as odd or prime for a class of finite fields
    whose characteristic varies."""
    if field == ODD_FINITE_FIELDS:
        return "odd"
    if field == FINITE_FIELDS:
        return "prime"
    c = domains.get(field, {}).get("characteristic")
    return None if c is None else {c}


def field_satisfies(a, field, domains):
    """Whether every member of a domain satisfies one assumption on the base ring. An assumption that the record
    of the domain cannot decide, such as that some element is a square, counts as unsatisfied."""
    p, v = a["predicate"], a.get("value")
    is_field = domains[field].get("type") in FIELD_TYPES
    if p == "field":
        return is_field
    if p in ("nonzero-ring", "integral-domain"):
        return True
    if p == "algebraically-closed":
        return field == COMPLEX
    if p in ("equals-domain", "in-domain"):
        return isinstance(v, str) and domain_contains(v, field, domains)
    chars = characteristics(field, domains)
    if chars is None or not isinstance(v, int):
        return False
    if p == "characteristic-not-equal":
        return v % 2 == 0 if chars == "odd" else v == 0 if chars == "prime" else v not in chars
    if p == "characteristic-equal":
        return chars == {v}
    if p == "invertible":
        if v == 0:
            return False
        if not is_field or chars == "prime":
            return abs(v) == 1
        if chars == "odd":
            return abs(v) & (abs(v) - 1) == 0
        c = next(iter(chars))
        return c == 0 or v % c != 0
    return False


def covers_field(row, field, domains):
    """Whether a row's claim includes every member of a domain, so that the object overview can report the row's
    bounds over that domain. Conditions on size parameters such as n do not matter here, while a row that fixes
    parameters, such as m = n = 2, covers only a specialization of the map and is left out."""
    d = domains.get(field)
    if d is None or row.get("parameters"):
        return False
    if row.get("base") == "finite-field" and d.get("type") != "finite-field":
        return False
    if row.get("base") in FIELD_TYPES and d.get("type") not in FIELD_TYPES:
        return False
    if row["domain"]:
        return domain_contains(row["domain"], field, domains)
    return all(field_satisfies(a, field, domains) for a in row.get("assumptions", []) if a["predicate"] in RING_PREDICATES)


# the order in which the overview prefers fields that equally many bounds hold over
FIELD_ORDER = ["D000001", "D000013", "D000015", "D000003", "D000004", "D000005", "D000006", "D000007", "D000008",
               "D000009", "D000012", "D000011", "D000010", "D000014"]
# a constraint such as that F contains a primitive root of unity, or an element i with i^2 = -1, points to the complex numbers
NEEDS_COMPLEX = re.compile(r"root of unity|\bi\^2|\bi\s*with", re.I)


def base_parameter(m):
    return m.get("parameters", {}).get(m.get("base_ring", ""), {})


def natural_field(maps, data, prefer=None):
    """The field that an object's overview reports bounds over, which is the field over which the most recorded
    bounds on the tensor rank and the total operations of its maps hold. Ties go to a field that the maps are
    defined over, then to the complex numbers when a map needs roots of unity, and then to the real numbers and
    the other fields in a fixed order, after the preferred field when one is given. Without recorded bounds, it is
    the field the maps are defined over, or else the preferred field."""
    domains = overview_domains(data)
    bases = [base_parameter(m) for m in maps]
    fixed = [b.get("domain") for b in bases]
    order = [d for d in fixed if d in domains]
    if bases and all(b.get("type") == "finite-field" and not b.get("domain") for b in bases):
        order.append(FINITE_FIELDS)
    if any(NEEDS_COMPLEX.search(" ".join(b.get("constraints", []))) for b in bases):
        order.append(COMPLEX)
    order = list(dict.fromkeys(order + ([prefer] if prefer in domains else []) + [d for d in FIELD_ORDER if d in domains]))
    rows = [r for m in maps for slug in ("tensor-rank", *TOTAL_MEASURES) for r in recorded_rows(m, slug, data)]
    scores = {d: sum(covers_field(r, d, domains) for r in rows) for d in order}
    best = max(scores.values(), default=0)
    if best:
        return next(d for d in order if scores[d] == best)
    return order[0] if order else REALS


def overview_domains(data):
    """The catalogue's domains together with every finite field as a class."""
    return {**data["domains"], FINITE_FIELDS: EVERY_FINITE_FIELD}


def field_words(field, domains, math):
    """A field for a table heading: its symbol, F_q for every finite field, or a class in words."""
    if field == FINITE_FIELDS:
        return math(r"\mathbb{F}_q")
    d = domains[field]
    return math(d["symbol"]) if d.get("symbol") else escape(d["name"][0].lower() + d["name"][1:])


def reported_conditions(row, math, cites):
    """The conditions on the base ring under which the bounds of a row covering the overview's field hold, as words
    for a note under the object overview, such as 2 is invertible."""
    if row is None:
        return []
    words = []
    for a in row.get("conditions", []):
        if a["predicate"] == "invertible":
            words.append(f"{math(value_latex(a['value']))} is invertible")
        elif a["predicate"] == "characteristic-not-equal":
            words.append(f"the characteristic is not {math(value_latex(a['value']))}")
        elif a["predicate"] == "characteristic-equal":
            words.append(f"the characteristic is {math(value_latex(a['value']))}")
        elif a["predicate"] == "custom":
            words.append(prose(a["condition"], math, cites))
    return words


class Bound(str):
    """A bound shown in a table cell, as typeset text, with whether it holds only up to constant factors."""
    asymptotic = False


def expression_latex(expression):
    """LaTeX for a formula of the catalogue expression language, for formulas recorded without their own LaTeX."""
    tex = re.sub(r"\s+", "", expression)
    tex = re.sub(r"log2\(([^()]*)\)", r"\\log_2 \1", tex)
    tex = re.sub(r"logstar\(([^()]*)\)", r"\\log^{\\ast} \1", tex)
    tex = re.sub(r"log\(([^(),]*),([^()]*)\)", r"\\log_{\2} \1", tex)
    tex = re.sub(r"sqrt\(([^()]*)\)", r"\\sqrt{\1}", tex)
    tex = re.sub(r"floor\(([^()]*)\)", r"\\lfloor \1 \\rfloor", tex)
    tex = re.sub(r"ceil\(([^()]*)\)", r"\\lceil \1 \\rceil", tex)
    tex = re.sub(r"\b(min|max)\(", r"\\\1(", tex)
    tex = re.sub(r"factorial\(([A-Za-z0-9]+)\)", r"\1!", tex)
    tex = re.sub(r"factorial\(([^()]*)\)", r"(\1)!", tex)
    tex = re.sub(r"\bgcd\(", r"\\gcd(", tex)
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


def results_of(data, map_id):
    """The results on one map, in the order of data["results"], from an index built once for the results list."""
    index = data.get("_results_by_map")
    if index is None or index[0] is not data["results"] or index[1] != len(data["results"]):
        by_map = {}
        for r in data["results"]:
            by_map.setdefault(r["map"], []).append(r)
        index = data["_results_by_map"] = (data["results"], len(data["results"]), by_map)
    return index[2].get(map_id, ())


# the color and words for each recorded status; nothing-known and unassessed are not recorded judgments
STATUS_TEXT = {"well-understood": ("green", "Well understood"),
               "significant-progress": ("yellow", "Significant progress"),
               "little-known": ("red", "Little known")}


def assessment_block(record):
    """The recorded judgment of how well a map or object is understood, shown as its color and name alone."""
    a = record.get("complexity_assessment")
    if not a or a.get("status") not in STATUS_TEXT:
        return ""
    color, label = STATUS_TEXT[a["status"]]
    return (f'<p class="assessment {color}" aria-label="Status of knowledge">'
            f'<span class="assessment-dot" aria-hidden="true"></span>{label}</p>')


def recorded_rows(m, slug, data, models=None):
    """Accepted, established bounds on one measure of a map, one row for each scalar domain, set of extra
    assumptions, and choice of fixed parameters, under any of the given models. Each map's rows are computed once
    per build, since the object pages and the map pages ask for them many times; callers only read them."""
    memo = data.get("_recorded_rows")
    if memo is None or memo[0] is not data["results"] or memo[1] != len(data["results"]):
        memo = data["_recorded_rows"] = (data["results"], len(data["results"]), {})
    key = (m["id"], slug, frozenset(models) if models is not None else None)
    if key not in memo[2]:
        memo[2][key] = _recorded_rows(m, slug, data, models)
    return list(memo[2][key])


def _recorded_rows(m, slug, data, models=None):
    rows = {}
    for r in results_of(data, m["id"]):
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
                                    "ids": [], "formal": False, "results": [], "fixed": fixed, "raw": {}, "from": {},
                                    "lean_internal": False, "lean_external": False})
        row["ids"].append(r["id"])
        row["results"].append(r)
        row["formal"] = row["formal"] or any(e.get("role") == "formalization" for e in r["evidence"])
        # a row is tagged external when every Lean proof behind it lies in an external repository
        if lean_backed(r, data["verifications"]):
            row["lean_external" if lean_external(r, data["verifications"]) else "lean_internal"] = True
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
    # a symbolic value, such as an invertible 2N, cannot be compared, so only integer values count here
    not_char = ({x["value"] for x in own if x["predicate"] == "characteristic-not-equal" and type(x.get("value")) is int}
                | ({2} if r.get("domain") in ODD_CHARACTERISTIC else set()))
    units = {x["value"] for x in own if x["predicate"] == "invertible" and type(x.get("value")) is int}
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
              "positive": lambda: value > 0, "nonzero": lambda: value != 0,
              "congruent": lambda: value % a["modulus"] == v}
    try:
        return checks[a["predicate"]]() if a["predicate"] in checks else False
    except TypeError:
        return False


# pairs (K, L) of scalar domains with K a subfield of L: an algorithm over K is one over L, so a lower bound over L
# holds over K and an upper bound over K holds over L
SUBFIELDS = {("D000001", "D000013"), ("D000003", "D000005"), ("D000003", "D000008"), ("D000004", "D000009")}
BOTH = frozenset({"lower", "upper"})


def covers(general, r, base, domains):
    """The cells, lower and upper, in which the bound of result general holds for the case that result r is about:
    both when every ring of r lies in the class of general, the lower one when the field of r is a subfield of the
    field of general, and the upper one when it is an extension of it. In every case r must fix every parameter that
    general fixes, to the same value, and every condition of general on a size parameter must hold for r."""
    cells, g, d = BOTH, general.get("domain"), r.get("domain")
    if g and not (d and domain_within(d, g, domains)):
        if (d, g) in SUBFIELDS:
            cells = frozenset({"lower"})
        elif (g, d) in SUBFIELDS:
            cells = frozenset({"upper"})
        else:
            return frozenset()
    fixed, own = r.get("parameters", {}), r.get("parameters", {})
    for k, v in general.get("parameters", {}).items():
        if k not in fixed:
            return frozenset()
        # a link such as m = n holds when the case fixes both parameters to one number
        if fixed[k] != v and not (isinstance(v, dict) and "parameter" in v and isinstance(fixed[k], int)
                                  and fixed.get(v["parameter"]) == fixed[k]):
            return frozenset()
    for a in general.get("assumptions", []):
        if a["predicate"] in RING_PREDICATES:
            # the assumptions of a result about one field describe that field, which a subfield or an extension
            # need not share
            if cells == BOTH and not satisfies(r, a, base, domains):
                return frozenset()
        elif a in r.get("assumptions", []):
            continue
        elif isinstance(own.get(a["parameter"]), int):
            if not holds_at(a, own[a["parameter"]]):
                return frozenset()
        elif a["predicate"] == "at-least" and isinstance(a.get("value"), int) and any(
                x["predicate"] == "at-least" and x["parameter"] == a["parameter"] and isinstance(x.get("value"), int)
                and x["value"] >= a["value"] for x in r.get("assumptions", [])):
            continue
        else:
            return frozenset()
    return cells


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
    memo = {}

    def cover(a, b):
        # covers() is pure, and the loops below ask about the same pairs many times
        key = (id(a), id(b))
        if key not in memo:
            memo[key] = covers(a, b, base, domains)
        return memo[key]

    home = {r["id"]: i for i, row in enumerate(rows) for r in row["results"]}
    sources = [(r, i) for i, row in enumerate(rows) for r in row["results"]]
    found = []
    for i, row in enumerate(rows):
        best = {"lower": (None, None, None), "upper": (None, None, None)}
        for g, j in sources:
            if j == i:
                continue
            allowed = BOTH
            for r in row["results"]:
                allowed = allowed & cover(g, r)
            if not allowed:
                continue
            # of two rows that cover each other, the earlier one is the source
            if j > i and all(cover(r, g2) == BOTH for r in row["results"] for g2 in rows[j]["results"]):
                continue
            cells, raw = specialized(g, row["fixed"], math)
            for cell, pick in (("lower", max), ("upper", min)):
                if cell in allowed and cells.get(cell) is not None:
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
                g = rows[home[source]]["domain"]
                other = g and g != row["domain"] and not domain_within(row["domain"], g, domains) if row["domain"] else False
                where = domains.get(g, {}).get("symbol") if other else None
                row[cell], row["from"][cell] = inherited, (source, f"proved over {math(where)}" if where and math else "proved more generally")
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
        # the removed row's results keep their anchors, sources, and checks in the row that implies them
        rows[j]["ids"] += rows[i]["ids"]
        rows[j]["references"] += [r for r in rows[i]["references"] if r not in rows[j]["references"]]
        rows[j]["checks"] += [c for c in rows[i]["checks"] if c not in rows[j]["checks"]]
        rows[j]["formal"] = rows[j]["formal"] or rows[i]["formal"]
        for flag in ("lean_internal", "lean_external"):
            rows[j][flag] = rows[j][flag] or rows[i][flag]
    return [rows[i] for i in keep]


# the tooltip of the tag that marks a Lean proof as external
EXTERNAL_NOTE = "The proof lives in an external repository and is not rebuilt with the Lean library of this site."


def external_tag():
    """The small tag that follows a Lean label or link for a proof that the database marks external."""
    return f' <span class="lean-external" title="{EXTERNAL_NOTE}">(external)</span>'


def lean_backed(record, verifications):
    """Whether a record has a Lean proof, through a formalization it cites or a proof-assistant verification."""
    return any(e.get("role") == "formalization" or verifications.get(e.get("verification"), {}).get("method")
               == "proof-assistant" for e in record.get("evidence", []))


def lean_external(record, verifications):
    """Whether every Lean proof of a record lies in an external repository: it cites a formalization marked external,
    and neither a formalization without the mark nor a verification from another source."""
    evidence = record.get("evidence", [])
    marked = {e["citation"]["reference"] for e in evidence
              if e.get("role") == "formalization" and e.get("citation", {}).get("external")}
    if not marked:
        return False
    for e in evidence:
        citation = e.get("citation", {})
        if e.get("role") == "formalization" and "declaration" in citation and not citation.get("external"):
            return False
        if "verification" in e and verifications.get(e["verification"], {}).get("source", {}).get("reference") not in marked:
            return False
    return True


def check_cell(checks, root, external=False):
    """Who or what checked a row, linking a Lean proof to its node in the proof graph and tagging it when every Lean
    proof of the row lies in an external repository."""
    cells = []
    for v, graph in checks:
        lean = v.get("method") == "proof-assistant"
        label = v.get("checker", {}).get("name") if lean else v.get("method", "").replace("-", " ").capitalize()
        tag = external_tag() if lean and external else ""
        if graph:
            cells.append(f'<a href="{root}../graphs/{escape(graph[0])}/#node-{escape(graph[1])}">{escape(label)} · proof graph</a>{tag}')
        else:
            cells.append(escape(label) + tag)
    return "<br>".join(dict.fromkeys(cells))


def checked_by(row, root):
    """The checks of a row of results: its verification records, else Lean for a cited formalization, else Published
    for results that rest on the literature alone. A row whose Lean proofs all lie in external repositories is tagged
    as such."""
    external = row.get("lean_external") and not row.get("lean_internal")
    lean = "Lean" + (external_tag() if external else "")
    return check_cell(row["checks"], root, external) or (lean if row.get("formal") else ("Published" if row["references"] else ""))


def field_row(row, domains):
    """Whether a row of bounds is about fields only, rather than more general rings."""
    if row["domain"] in domains:
        return domains[row["domain"]].get("type") in ("field", "finite-field")
    return row.get("base") in ("field", "finite-field") or any(a["predicate"] == "field" for a in row.get("assumptions", []))


def inherited_note(row, cell):
    """A link from a bound that a row takes from a wider class of rings, or from every n, to the result it comes from."""
    source = row.get("from", {}).get(cell)
    if not source:
        return ""
    target, words = source
    return f'<a class="limit" href="#{escape(target)}">{words}</a>'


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
    return f"≥&nbsp;{lower}" if lower is not None else f"≤&nbsp;{upper}"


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


def question_links(record, field, data, root):
    """Links to the research pages of the questions that name the record in their field maps or objects, where
    root leads from the page to the site root."""
    found = data.get("question_pages", {})
    return "".join(f'<p class="project-link"><a href="{root}results/{found[q["id"]][0]}/">{escape(found[q["id"]][1])}'
                   "</a></p>" for q in data.get("questions", []) if record["id"] in q.get(field, []) and q["id"] in found)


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


# how a relationship reads in the list of associated maps when the record gives no sentence for it: the gloss on
# the page of the map that states it, and the gloss on the target's page
MAP_RELATIONS = {
    "specialization-of": ("A family of maps of which this map is a member.", "A specialization of this map."),
    "has-specialization": ("A specialization of this map.", "A family of maps of which this map is a member."),
    "restriction-of": ("A map of which this map is a restriction.", "A restriction of this map."),
    "has-restriction": ("A restriction of this map.", "A map of which this map is a restriction."),
    "diagonal-of": ("The map of which this map is the diagonal.", "The diagonal of this map, with equal inputs."),
    "derived-from": ("The map from which this map is derived.", "A map derived from this map."),
    "uses": ("A map that this map uses.", "A map that uses this map."),
    "subalgebra-of": ("The same operation on an algebra containing this map's algebra.",
                      "The same operation on a subalgebra."),
    "subfield-of": ("The same operation on a field containing this map's field.", "The same operation on a subfield."),
}
# how an equivalence of maps identifies their coordinates
IDENTIFICATIONS = {"identical": "Identical coordinates.",
                   "signed-permutation": "Coordinates identified up to order and sign.",
                   "basis-change": "Coordinates identified by a change of basis."}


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


def total_row(m, data, field=REALS):
    """Bounds over a field on the total number of operations of a map, with the short name of the model in which
    they hold, preferring the dyadic models without divisions."""
    models = {}
    for r in results_of(data, m["id"]):
        measure = data["measures"].get((r["measure"]["id"], r["measure"]["version"]), {})
        if r["map"] == m["id"] and measure.get("slug") in TOTAL_MEASURES:
            models.setdefault((r["model"]["id"], r["model"]["version"]), measure["slug"])
    for (key, version), slug in sorted(models.items(), key=lambda x: (x[0][0] not in BASE_MODELS, x[0])):
        row = combined(r for r in recorded_rows(m, slug, data, {key}) if covers_field(r, field, overview_domains(data)))
        if row:
            model = data["model_records"].get((key, version), {})
            return row, MODEL_SHORT.get(model.get("slug"), model.get("name", key))
    return None, ""


def combined(rows):
    """One row from several rows of bounds that all hold over one field, keeping the tightest bounds, the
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
    for r in results_of(data, m["id"]):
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
                  f'is at least one of the pairs below in both counts. {least} Sources: {sources}. Checked by: {check_cell(checks, root, lean_external(front, data["verifications"]))}.</p>',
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
        for r in results_of(data, m["id"]):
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
    for r in results_of(data, m["id"]):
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


LEAN_TOKENS = re.compile(r'(?P<doc>/--[\s\S]*?-/)|(?P<cm>/-[\s\S]*?-/|--[^\n]*)|(?P<str>"(?:\\.|[^"\\])*")'
                         r'|(?P<kw>(?<![\w.])(?:def|abbrev|theorem|lemma|structure|class|instance|inductive|where|fun|let|in|if|then'
                         r'|else|match|with|by|do|have|show|from|noncomputable|private|protected|deriving|extends|Type|Sort|Prop)(?![\w.]))')


def lean_code(source):
    """Lean source as HTML with its keywords, docstrings, comments, and strings marked for styling."""
    out, last = [], 0
    for m in LEAN_TOKENS.finditer(source):
        out.append(escape(source[last:m.start()]))
        out.append(f'<span class="{m.lastgroup}">{escape(m.group(0))}</span>')
        last = m.end()
    out.append(escape(source[last:]))
    return "".join(out)


def lean_definition(record, data, cites, what, heading=True):
    """The Lean declarations that define an object or map, with links to their lines at the recorded commit."""
    f = record.get("formalization")
    if not f:
        return []
    repo = data.get("catalogue_references", {}).get(f["reference"], {}).get("url", "")
    parts = (["<h3>Lean definition</h3>"] if heading else []) + [
             f'<p>The module <code>{escape(f["module"])}</code> of the Lean library defines {what} as follows '
             f'{cites.cite(f["reference"])}.</p>']
    # the main declaration and an object's basis are shown, and helpers that they use are folded away
    shown = [d for k, d in enumerate(f["declarations"]) if k == 0 or d["name"].endswith(".basis")]
    helpers = [d for d in f["declarations"] if d not in shown]
    blocks = []
    for d in shown + helpers:
        link = ""
        # a declaration from another module, such as the algebra a record is built from, names its own file
        path = d.get("path", f["path"])
        if repo and f.get("revision"):
            a, b = d["lines"]
            link = (f'<p class="lean-source"><a href="{escape(repo)}/blob/{escape(f["revision"])}/{escape(path)}#L{a}-L{b}">'
                    f'<code>{escape(d["name"])}</code></a>, lines {a} to {b} of <code>{escape(path)}</code></p>')
        elif path != f["path"]:
            link = f'<p class="lean-source"><code>{escape(d["name"])}</code>, from the module <code>{escape(d["module"])}</code></p>'
        blocks.append(f'<pre class="lean"><code>{lean_code(d["source"])}</code></pre>{link}')
    parts += blocks[:len(shown)]
    if helpers:
        parts.append(f'<details class="lean-helpers"><summary>Supporting definitions ({len(helpers)})</summary>'
                     f'{"".join(blocks[len(shown):])}</details>')
    return parts


def census_lean(f, data, cites):
    """The Lean data modules of a census, each with the declarations that check its rows and a link to its file at
    the recorded commit."""
    entries = f.get("formalizations", [])
    if not entries:
        return []
    items = []
    for e in entries:
        repo = data.get("catalogue_references", {}).get(e["reference"], {}).get("url", "")
        names = ", ".join(f'<code>{escape(d["name"].rsplit(".", 1)[-1])}</code>' for d in e["declarations"])
        module = f'<code>{escape(e["module"])}</code>'
        if repo and e.get("revision"):
            module = f'<a href="{escape(repo)}/blob/{escape(e["revision"])}/{escape(e["path"])}">{module}</a>'
        items.append(f"<li>{module}: {names}</li>")
    return [f'<h3>Lean</h3><p>These modules of the Lean library store the rows and check them '
            f'{cites.cite(entries[0]["reference"])}.</p><ul class="plain">{"".join(items)}</ul>']


def specialization_symbol(family, member, bindings):
    """The notation of a specialization, such as A_1(R) or Cl_{1,3}(R): the family's symbol with the bound
    parameters substituted and the base ring appended when the symbol leaves it out, or the member's own symbol
    when a binding is not a number or a parameter."""
    symbol = family.get("symbol")
    if not symbol or not bindings:
        return member.get("symbol")
    values = {}
    for name, value in bindings.items():
        if isinstance(value, int) and not isinstance(value, bool):
            values[name] = str(value)
        elif isinstance(value, dict) and "parameter" in value:
            values[name] = value["parameter"]
        else:
            return member.get("symbol")
    def substitute(match):
        value = values[match.group(0)]
        return value if len(value) == 1 else "{" + value + "}"
    names = "|".join(sorted(map(re.escape, values), key=len, reverse=True))
    result = re.sub(rf"(?<![A-Za-z\\])(?:{names})(?![A-Za-z])", substitute, symbol)
    ring = family.get("base_ring")
    if ring and ring in values and not re.search(rf"(?<![A-Za-z\\]){re.escape(ring)}(?![A-Za-z])", symbol):
        result += f"({values[ring]})"
    return result


def related_structures(o, objects, cites, math):
    """The section of structures related to an object, in two lists: its specializations, each with its
    notation, and the associated structures, each glossed in at most one sentence. A relationship's own
    description glosses it on the page of the record that states it; on the target's page a generated gloss
    replaces a description written about the other record. A Lean theorem that proves a relationship is linked."""
    noun = STRUCTURES.get(o.get("structure", "algebra"), "Algebra").lower()

    def link(other):
        return f'<a href="../{escape(other["slug"])}/">{escape(other["name"])}</a>'

    def lean(rel):
        proof = rel.get("proof")
        return (f' <span class="property-proof"><a href="../../../graphs/{escape(proof["graph"])}/#node-{escape(proof["node"])}">'
                f'Lean · proof graph</a></span>') if proof else ""

    def generated(rel, side, structure):
        phrases = OBJECT_RELATIONS.get(rel["type"])
        if not phrases:
            return None
        return escape(phrases[side].format(noun=noun, kind=ALGEBRA_NAMES.get(structure, "algebra")))

    specializations, associated = [], []
    for rel in o.get("relationships", []):
        other = objects.get(rel["object"])
        if not other:
            continue
        if rel["type"] == "has-specialization":
            specializations.append(((), other, other.get("symbol"), rel))
            continue
        gloss = prose(rel["description"], math, cites) if rel.get("description") else generated(rel, 0, other.get("structure"))
        if gloss:
            associated.append(f"<li>{link(other)}: {gloss}{lean(rel)}</li>")
    for x in objects.values():
        for rel in x.get("relationships", []):
            if rel["object"] != o["id"] or x["id"] == o["id"]:
                continue
            if rel["type"] == "specialization-of":
                bindings = rel.get("bindings") or {}
                order = tuple(v for v in bindings.values() if isinstance(v, int) and not isinstance(v, bool))
                specializations.append((order, x, specialization_symbol(o, x, bindings), rel))
                continue
            description = rel.get("description", "")
            neutral = description and not re.match(r"\s*(It|Its|This)\b", description)
            gloss = prose(description, math, cites) if neutral else generated(rel, 1, o.get("structure"))
            if gloss:
                associated.append(f"<li>{link(x)}: {gloss}{lean(rel)}</li>")
    parts = []
    if specializations:
        rows = "".join(f'<tr><th scope="row">{link(x)}{lean(rel)}</th><td>{math(symbol) if symbol else ""}</td></tr>'
                       for _, x, symbol, rel in sorted(specializations, key=lambda e: (e[0], e[1]["name"])))
        parts.append(f'<h3>Specializations</h3><table class="data-table properties specializations"><tbody>{rows}</tbody></table>')
    if associated:
        parts.append(f'<h3>Associated structures</h3><ul class="map-list">{"".join(associated)}</ul>')
    if not parts:
        return ""
    return f'<section id="related"><h2>Related structures</h2>{"".join(parts)}</section>'


def binding_values(bindings, math):
    """The parameter values that a relationship fixes, such as n = 2, c = −1, without the parameters it passes on."""
    items = []
    for name, value in (bindings or {}).items():
        if isinstance(value, bool) or isinstance(value, dict) and "parameter" in value:
            continue
        if isinstance(value, (int, float)):
            items.append(math(f"{name} = {value}"))
        elif isinstance(value, dict) and "expression" in value:
            items.append(math(f"{name} = {value_latex(value)}"))
        elif isinstance(value, dict) and "literal" in value:
            items.append(f"{math(name)}: {escape(value['literal'])}")
    return ", ".join(items)


def related_maps(m, data, cites, math, root):
    """The section of maps related to a map, in three lists: the equivalent maps, with the base rings over which
    they agree and how their coordinates are identified; the specializations, each with its parameter values; and
    the associated maps, each glossed in at most one sentence. A relationship is declared on one of its maps and
    shown on both pages. A relationship's own description glosses it on the page of the record that states it,
    and on the target's page when it names its subject, while a generated gloss replaces a description that starts
    from the other record. A Lean theorem cited for an equivalence is named."""
    maps = {x["id"]: x for x in data["maps"]}
    domains = data["domains"]

    def link(other):
        return f'<a href="{root}maps/{escape(other["slug"])}/">{escape(other["name"])}</a>'

    def lean(rel):
        names = [e["citation"]["declaration"] for e in rel.get("evidence", [])
                 if e.get("role") == "formalization" and "declaration" in e.get("citation", {})]
        return "".join(f' Lean theorem <code>{escape(n)}</code>.' for n in names)

    def scope(declaring, rel):
        base = declaring.get("parameters", {}).get(declaring.get("base_ring", ""), {})
        words = [escape(scalar_words(base, domains)[1])]
        words += [math(condition(a, domains)) for a in rel.get("assumptions", [])]
        return ", ".join(words)

    def generated(rel, side):
        phrases = MAP_RELATIONS.get(rel["type"])
        return escape(phrases[side]) if phrases else None

    # every relationship that touches this map, as (declaring map, relationship, other map, side), where side 0
    # means that this map states it
    links = [(m, rel, maps[rel["map"]], 0) for rel in m.get("relationships", []) if rel["map"] in maps]
    links += [(x, rel, x, 1) for x in data["maps"] if x["id"] != m["id"]
              for rel in x.get("relationships", []) if rel["map"] == m["id"]]
    # a specialization that is also an equivalence with the same parameter values is listed once, as an equivalence
    same = {(d["id"], rel["map"], json.dumps(rel.get("bindings", {}), sort_keys=True))
            for d, rel, _, _ in links if rel["type"] == "isomorphic-to"}
    equivalent, specializations, associated = [], [], []
    for declaring, rel, other, side in links:
        key = (declaring["id"], rel["map"], json.dumps(rel.get("bindings", {}), sort_keys=True))
        if rel["type"] != "isomorphic-to" and key in same:
            continue
        description = rel.get("description", "")
        neutral = description and not re.match(r"\s*(It|Its|This)\b", description)
        if rel["type"] == "isomorphic-to":
            values = binding_values(rel.get("bindings"), math)
            name = link(other) + (f" ({values})" if values and side == 0 else "")
            where = scope(declaring, rel)
            if values and side == 1:
                where = f"{values}; {where[0].lower()}{where[1:]}"
            how = IDENTIFICATIONS.get(rel.get("identification", {}).get("type"), "")
            gloss = prose(description, math, cites) if side == 0 or neutral else ""
            text = " ".join(t for t in (how, gloss) if t)
            equivalent.append(f'<tr><th scope="row">{name}</th><td>{where}</td><td>{text}{lean(rel)}</td></tr>')
        elif (rel["type"], side) in (("has-specialization", 0), ("specialization-of", 1)):
            specializations.append((other["name"], f'<tr><th scope="row">{link(other)}</th>'
                                                   f'<td>{binding_values(rel.get("bindings"), math)}</td></tr>'))
        else:
            gloss = prose(description, math, cites) if side == 0 or neutral else generated(rel, side)
            if gloss:
                associated.append(f"<li>{link(other)}: {gloss}</li>")
    parts = []
    if equivalent:
        parts.append('<h3>Equivalent maps</h3><p>Each of these maps is isomorphic to this map over the stated base '
                     'rings: invertible linear changes of the coordinates of the inputs and the output carry one '
                     'map to the other.</p><div class="table-scroll"><table class="data-table properties '
                     'equivalences"><thead><tr><th>Map</th><th>Scope</th><th>Identification</th></tr></thead>'
                     f'<tbody>{"".join(equivalent)}</tbody></table></div>')
    if specializations:
        rows = "".join(row for _, row in sorted(specializations))
        parts.append(f'<h3>Specializations</h3><table class="data-table properties specializations"><tbody>{rows}'
                     '</tbody></table>')
    if associated:
        parts.append(f'<h3>Associated maps</h3><ul class="map-list">{"".join(associated)}</ul>')
    if not parts:
        return ""
    return f'<section id="related"><h2>Related maps</h2>{"".join(parts)}</section>'


def maps_table(listed, content, data, settings, math, cites):
    """The overview table of some maps of an object: for each map, bounds on its tensor rank and its total operations
    over the field that suits the maps, with the model of the operation counts. It returns the table, whether any
    bound is recorded, the marks of conditions on the base ring with their notes, and the field in words."""
    measures, complexity = settings.get("measures", {}), data.get("complexity", {})
    rows, recorded, marks = [], False, {}
    # the table reports bounds over the field that suits the object, which is where most of its bounds hold, and
    # leaves out the tensor rank when no map in it is bilinear
    field = content.get("complexity_field") or natural_field(listed, data)
    over, scope = field_words(field, overview_domains(data), math), overview_domains(data)
    with_rank = any(map_kind(m) == "Bilinear" for m in listed)
    for m in listed:
        entry = complexity.get(m["id"])
        bilinear = map_kind(m) == "Bilinear"
        # a rank proved over the field itself, or over a class of fields or rings that contains it
        rank_row = combined(r for r in recorded_rows(m, "tensor-rank", data) if covers_field(r, field, scope))
        total, model = total_row(m, data, field)
        if rank_row or total:
            tensor = db_triple(rank_row) if rank_row else ["", "", ""]
            cost = db_triple(total) if total else ["", "", ""]
        elif entry:
            symbol = scope.get(field, {}).get("symbol")
            real = next((r for r in entry.get("tensor_rank", []) if r["field"] == symbol), None)
            tensor = triple(real, math) if real else ["", "", ""]
            cost = triple(entry["dyadic"], math) if "dyadic" in entry else ["", "", ""]
            model = MODEL_SHORT.get(entry.get("dyadic", {}).get("model"), "")
        else:
            tensor = bounds(data["results"], m["id"], measures.get("tensor-rank", [])) if bilinear else ["", "", ""]
            cost = bounds(data["results"], m["id"], measures.get("total-operations", []))
        recorded = recorded or any([*tensor, *cost])
        # a dagger marks a map whose bounds hold under a condition on the base ring, explained under the table
        both = [*(rank_row or {}).get("conditions", []), *(total or {}).get("conditions", [])]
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
        for values, row in ((tensor, rank_row), (cost, total)):
            for i, cell in enumerate(("lower", "upper", "exact")):
                limits = [a for a in (row or {}).get("limits", {}).get(cell, []) if isinstance(a.get("value"), int) and a["value"] > 1]
                if limits and values[i] not in (UNKNOWN, NOT_APPLICABLE):
                    values[i] += '<span class="limit">' + ", ".join(math(rf"{a['parameter']} \geq {a['value']}") for a in limits) + "</span>"
        rows.append(f'<tr><th scope="row"><a href="../../maps/{m["slug"]}/">{escape(m["name"])}</a>{preview_tag(m)}'
                    f'{f"<sup>{mark}</sup>" if mark else ""}</th>'
                    + "".join(f"<td>{v}</td>" for v in [*(tensor if with_rank else []), *cost])
                    + f'<td class="model">{escape(model)}</td></tr>')
    triple_heads = "<th>Lower</th><th>Upper</th><th>Exact</th>"
    table = (f'<table class="data-table complexity"><thead><tr><th rowspan="2">Map</th>'
             + (f'<th colspan="3">Tensor rank over {over}</th>' if with_rank else "")
             + f'<th colspan="3">Total operations over {over}</th><th rowspan="2">Model</th></tr>'
             f'<tr>{triple_heads * (2 if with_rank else 1)}</tr></thead><tbody>{"".join(rows)}</tbody></table>')
    return table, recorded, marks, over


def degree_list(degrees, math):
    """Character degrees with their multiplicities, such as 1 (×2), 2 (×(n−1)/2)."""
    def one(d):
        m = d["multiplicity"]
        times = "" if m == 1 else f" (×{math(value_latex(m))})"
        return math(value_latex(d["degree"])) + times
    return ", ".join(one(d) for d in degrees)


# words in the name of a map derived from a product, which is never the product itself
DERIVED_WORDS = re.compile(r"commutator|bracket|associator|jordan", re.I)


def group_algebra_product(maps):
    """The multiplication of the group algebra on a finite group's page: the first bilinear map from an algebra to
    itself, in the site's order of maps, which puts the defining product first."""
    for m in maps:
        spaces = {s.get("object") for s in [*m["inputs"], m["output"]]}
        if map_kind(m) == "Bilinear" and len(spaces) == 1 and None not in spaces and not DERIVED_WORDS.search(m["name"]):
            return m
    return None


def group_complexity(o, maps, content, data, settings, math, cites):
    """The complexity section of a finite group, whose operation is measured through its group algebra. The section
    gives the group's characters, which decide the complex group algebra, the multiplication of the group algebra
    over each field, the Fourier transform on the group, and the other maps of the group algebra."""
    domains = data["domains"]
    group = math(o.get("symbol", "G"))
    algebra = math(rf"\mathbb{{C}}[{o.get('symbol', 'G')}]")
    parts = [f'<p>The complexity of {group} is measured through its group algebra. Over {math(r"\mathbb{C}")}, '
             f"Wedderburn's theorem splits {algebra} into one matrix algebra {math(r'M_d(\mathbb{C})')} for each "
             f"irreducible character of degree {math('d')}, and the Fourier transform on {group} is such a splitting. "
             f"The character degrees therefore determine the complex group algebra up to isomorphism.</p>"]
    cases = o.get("characters", [])
    if cases:
        conditional = any(c.get("assumptions") for c in cases)
        # an entry proved in Lean links to its node, once the graph that holds it has been built
        built = {graph for graph, _ in data.get("graphs", {}).values()}
        proved = [c.get("proof") if c.get("proof", {}).get("graph") in built else None for c in cases]
        head = (("<th>Condition</th>" if conditional else "") + "<th>Conjugacy classes</th><th>Character degrees</th>"
                + ("<th>Proof</th>" if any(proved) else ""))
        rows, members, notes, references = [], [], [], []
        for c, proof in zip(cases, proved):
            when = ", ".join(math(condition(a, domains)) for a in c.get("assumptions", []))
            if "class_number" in c:
                lean = (f'<td><a href="../../../graphs/{escape(proof["graph"])}/#node-{escape(proof["node"])}">Lean · proof graph</a></td>'
                        if proof else ("<td></td>" if any(proved) else ""))
                rows.append("<tr>" + (f"<td>{when}</td>" if conditional else "")
                            + f"<td>{math(value_latex(c['class_number']))}</td><td>{degree_list(c['degrees'], math)}</td>{lean}</tr>")
            if c.get("description"):
                notes.append(prose(c["description"], math, cites))
            for v in c.get("values", []):
                at = ", ".join(math(f"{k} = {value_latex(x)}") for k, x in v["parameters"].items())
                members.append(f"<tr><td>{at}</td><td>{math(str(v['class_number']))}</td><td>{degree_list(v['degrees'], math)}</td></tr>")
            references += c.get("references", [])
        parts.append("<h3>Characters</h3>")
        if rows:
            parts.append(f'<div class="table-scroll"><table class="data-table characters"><thead><tr>{head}</tr></thead>'
                         f'<tbody>{"".join(rows)}</tbody></table></div>')
        parts += [f"<p>{n}</p>" for n in notes]
        if members:
            parts.append('<div class="table-scroll"><table class="data-table characters"><thead><tr><th>Member</th>'
                         f'<th>Conjugacy classes</th><th>Character degrees</th></tr></thead><tbody>{"".join(members)}</tbody></table></div>')
        parts.append(sources_line(references, cites))
    else:
        parts.append('<p class="note">The characters of this group are not recorded yet.</p>')
    product = group_algebra_product(maps)
    fourier = [m for m in maps if "fourier" in m["name"].lower()]
    rest = [m for m in maps if m is not product and m not in fourier]
    if product:
        parts.append("<h3>Multiplication in the group algebra</h3>")
        if any(recorded_rows(product, slug, data) for slug, _ in RANK_MEASURES):
            parts.append(overview_table(product, RANK_MEASURES, data, math, "../../"))
        else:
            parts.append(f'<p class="note">No bounds on the rank of <a href="../../maps/{product["slug"]}/">'
                         f'{escape(in_sentence(product["name"]))}</a> are recorded yet.</p>')
    notes = []
    for title, chosen in (("Fourier transform", fourier), ("Other maps of the group algebra", rest)):
        if not chosen:
            continue
        # a group algebra is most naturally measured over the complex numbers when no bound says otherwise
        field = content.get("complexity_field") or natural_field(chosen, data, prefer=COMPLEX)
        table, recorded, marks, _ = maps_table(chosen, {**content, "complexity_field": field}, data, settings, math, cites)
        parts += [f"<h3>{title}</h3>", f'<div class="table-scroll">{table}</div>']
        if not recorded:
            parts.append('<p class="note">No complexity results are recorded for these maps yet.</p>')
        parts += [f'<p class="note"><sup>{mark}</sup> {note}</p>' for mark, note in marks.values()]
    return "".join(parts)


def object_page(o, content, data, settings, math):
    cites = Citations({**data.get("catalogue_references", {}), **data.get("references", {}), **content.get("references", {})},
                      math)
    domains = data["domains"]
    # a structure's page also lists the maps of its algebra R[S], such as the group algebra product, which is how
    # its operation is measured
    owners = {o["id"]} | {x["id"] for x in data["objects"]
                          if any(r["type"] == "algebra-of" and r["object"] == o["id"] for r in x.get("relationships", []))}
    maps = [m for m in data["maps"] if algebra_of(m) in owners or owners & set(m.get("objects", []))
            or any(s.get("object") in owners for s in [*m["inputs"], m["output"]])]
    objects = {x["id"]: x for x in data["objects"]}
    parameters = o.get("parameters", {})
    base = parameters.get(o.get("base_ring", ""), {})
    domain_label = scalar_words(base, domains)[1]
    always = [PROPERTIES.get(p["property"], p["property"]) for p in o.get("properties", [])
              if p["value"] is True and not p.get("assumptions")]
    kind = STRUCTURES.get(o.get("structure", "algebra"), "Algebra")
    tags = [("Domain", escape(domain_label))] if o.get("base_ring") else []
    tags += [("Type", kind),
            *([("Dimension", math(dimension_latex(o["dimension"])))] if "dimension" in o else []),
            *([("Order", math(dimension_latex(o["order"])))] if "order" in o else []),
            ("Properties", escape(" · ".join(always)) or "–")]
    family_names = {x["id"]: x for x in data.get("families", [])}
    for key in o.get("families", []):
        tags.insert(2, ("Family", f'<a href="../../families/{family_names[key]["slug"]}/">{escape(family_names[key]["name"])}</a>'))

    # the illustration floats beside the introduction, like a figure in a textbook
    figure = figure_html(figures.for_object(o, content.get("figure"), {x["id"]: x for x in data.get("families", [])},
                                            settings.get("categories", []), objects,
                                            {k: c.get("figure") for k, c in data.get("object_content", {}).items()}), math)

    # the opening paragraphs come first, so that their citations are numbered first
    # the opening paragraphs come first, so that their citations are numbered first
    intro, history = content.get("introduction", o.get("summary", "")), content.get("history", "")
    lead = paragraphs(intro, math, cites) + paragraphs(history, math, cites)
    lead += question_links(o, "objects", data, "../../../")

    # Definitions and conventions, in the same order on every page: the parameters, what the object is, how its
    # elements are written, its invariants, its Lean definition, and the properties proved from that definition
    construction = o["construction"]
    parameter_text = "".join(
        f"<li>{math(name)}: {escape(scalar_words(p, domains)[0])}. {prose(p.get('description', ''), math, cites)}</li>"
        for name, p in parameters.items())
    coefficient = domains.get(construction.get("coefficient_ring", ""), {})
    basis = ", ".join(o.get("basis", []))
    noun = "the " + o.get("structure", "algebra").replace("-", " ")
    definitions = [
        "<h3>Parameters</h3>", f'<ul class="plain">{parameter_text}</ul>',
        "<h3>Definition</h3>", paragraphs(construction["definition"], math, cites),
        sources_line(o.get("references", []), cites),
    ]
    # a module over the base ring shows its basis under its elements
    module = bool(o.get("base_ring") and "dimension" in o)
    elements = []
    if construction.get("elements"):
        elements.append(paragraphs(construction["elements"], math, cites))
    elif module:
        rank = math(dimension_latex(o["dimension"]))
        opening = f"The basis is {math(basis)}, so {noun}" if basis else noun[0].upper() + noun[1:]
        constants = f", and the structure constants lie in {math(coefficient['symbol'])}" if coefficient.get("symbol") else ""
        elements.append(f"<p>{opening} is free of rank {rank} over {math(o['base_ring'])}{constants}.</p>")
    if "multiplication_table" in content:
        table = content["multiplication_table"]
        rows = "".join("<tr>" + f'<th scope="row">{math(label)}</th>' + "".join(f"<td>{math(c)}</td>" for c in row) + "</tr>"
                       for label, row in zip(table["header"], table["rows"]))
        header = "".join(f"<th>{math(h)}</th>" for h in table["header"])
        elements.append(f'<table class="mult-table inline"><caption>Products of basis elements, with the row element on the left</caption>'
                        f'<thead><tr><th>{math(r"\cdot")}</th>{header}</tr></thead><tbody>{rows}</tbody></table>')
    if elements:
        definitions += [f"<h3>{'Elements and basis' if module else 'Elements'}</h3>", *elements]
    if o.get("invariants"):
        # references shared by every invariant are cited once below the table, and others in their rows
        shared = [k for k in o["invariants"][0].get("references", [])
                  if all(k in i.get("references", []) for i in o["invariants"])]
        rows = "".join(f'<tr><th scope="row">{escape(i["name"])}</th><td>{prose(i["value"].strip(), math, cites)}'
                       f'{"".join(" " + cites.cite(k) for k in i.get("references", []) if k not in shared)}</td></tr>'
                       for i in o["invariants"])
        definitions += ["<h3>Invariants</h3>", f'<table class="data-table invariants"><tbody>{rows}</tbody></table>',
                        sources_line(shared, cites, "Sources" if len(shared) > 1 else "Source")]
    definitions += lean_definition(o, data, cites, noun)
    # a property proved in Lean links to its node, when the graph that holds it has been built
    built = {graph for graph, _ in data.get("graphs", {}).values()}
    proofs = [p["proof"] for p in o.get("properties", []) if p.get("proof", {}).get("graph") in built]
    properties = []
    for p in o.get("properties", []):
        # a conditional value reads "Yes, when A", "Yes, when A and B", or "Yes, when A, B, and C"
        # a condition written in words, with its formulas in dollar signs, is set as prose
        conditions = [prose(a["condition"], math, cites) if a["predicate"] == "custom" and a.get("condition")
                      else math(condition(a, domains)) for a in p.get("assumptions", [])]
        listed = (" and ".join(conditions) if len(conditions) < 3
                  else ", ".join(conditions[:-1]) + ", and " + conditions[-1])
        scope = ", when " + listed if conditions else ""
        verdict = "Yes" if p["value"] else "No"
        proof = p.get("proof") if p.get("proof", {}).get("graph") in built else None
        external = p.get("proof") if "url" in p.get("proof", {}) else None
        lean = (f' <span class="property-proof"><a href="../../../graphs/{escape(proof["graph"])}/#node-{escape(proof["node"])}">'
                f'Lean · proof graph</a></span>') if proof else ""
        # a theorem of an external formalization links to the page that shows its proof, tagged when it was not rebuilt
        if external:
            tag = external_tag() if external.get("external") else ""
            lean = (f' <span class="property-proof"><a href="{escape(external["url"])}" title="{escape(external["declaration"])}">'
                    f'Lean{tag} · {escape(external["label"])}</a></span>')
        properties.append(f'<tr><th scope="row">{escape(PROPERTIES.get(p["property"], p["property"]))}</th>'
                          f'<td class="verdict {verdict.lower()}">{verdict}{scope}</td><td>{prose(p.get("justification", ""), math, cites)}'
                          f'{"".join(" " + cites.cite(k) for k in p.get("references", []))}{lean}</td></tr>')
    definitions.append("<h3>Properties</h3>")
    if proofs:
        graphs = sorted({q["graph"] for q in proofs})
        links = " and ".join(f'<a href="../../../graphs/{escape(g)}/">Lean proof graph</a>' for g in graphs)
        every = "every property below" if len(proofs) == len(properties) else "the properties marked Lean below"
        definitions.append(f'<p class="proof-link">The {links} proves {every} from the Lean definition above.</p>')
    elif data.get("property_graphs", {}).get(o["id"]) in built:
        # the family's graph proves special cases of these properties, but no claim in full yet
        g = data["property_graphs"][o["id"]]
        definitions.append(f'<p class="proof-link">The <a href="../../../graphs/{escape(g)}/">Lean proof graph</a> of this family proves '
                           f'some of the properties below in special cases; none is yet proved in the generality stated.</p>')
    externals = [p["proof"] for p in o.get("properties", []) if "url" in p.get("proof", {})]
    for label in dict.fromkeys(e["label"] for e in externals):
        source = next(e for e in externals if e["label"] == label)
        rebuilt = (" These proofs are not rebuilt with the Lean library of this site."
                   if all(e.get("external") for e in externals if e["label"] == label) else "")
        definitions.append(f'<p class="proof-link">The links marked {escape(label)} lead to Lean proofs in an external '
                           f'formalization {cites.cite(source["reference"])}, which proves these properties for its own '
                           f'Lean definitions of the groups.{rebuilt}</p>')
    definitions.append(f'<table class="data-table properties"><tbody>{"".join(properties)}</tbody></table>')

    map_list = "".join(f'<li><a href="../../maps/{m["slug"]}/">{escape(m["name"])}</a>{preview_tag(m)}: '
                       f'{prose(m.get("summary", ""), math, cites)}</li>' for m in maps)
    # maps with recorded rank results get one table each, with a row for every field
    ranked = [m for m in maps if any(recorded_rows(m, slug, data) for slug, _ in RANK_MEASURES)] if content.get("complexity_layout") == "by-field" else []
    listed = [m for m in maps if m not in ranked]
    table, recorded, marks, over = maps_table(listed, content, data, settings, math, cites)
    after = []
    if ranked:
        overview = "".join(overview_table(m, RANK_MEASURES, data, math, "../../") for m in ranked)
        if content.get("complexity"):
            overview = paragraphs(content["complexity"], math, cites) + overview
        table = "" if not listed else table
    if not recorded and not ranked:
        elsewhere = any(results_of(data, m["id"]) for m in maps)
        after.append('<p class="note">' + (f"The recorded bounds hold over other fields than {over}, and the pages "
                                           "of the maps list them." if elsewhere else
                                           "No complexity results are recorded for these maps yet.") + '</p>')
    after += [f'<p class="note"><sup>{mark}</sup> {note}</p>' for mark, note in marks.values()]
    if data.get("notes", {}).get(o["id"]):
        after.append(paragraphs(data["notes"][o["id"]], math, cites))

    # a finite group is measured through its group algebra, so its section starts from the group's characters
    if o.get("structure") == "group" and o.get("order") is not None and group_algebra_product(maps):
        complexity_body = group_complexity(o, maps, content, data, settings, math, cites)
    else:
        complexity_body = ((overview if ranked else "")
                           + (f'<div class="table-scroll">{table}</div>' if table else "") + "".join(after))

    reading = further_reading(o, content)
    title_symbol = math(content.get("title_symbol", o.get("symbol", "")))
    preview = any(m.get("preview") for m in maps)
    body = f"""<article class="article">
<nav class="crumbs" aria-label="Breadcrumb"><a href="../../">Catalogue</a> › {escape(o["name"])}</nav>
<div class="article-top">{figure}
{article_head(o["name"], title_symbol, f"Object {escape(o['id'])}")}
{tag_list(tags)}
{assessment_block(o)}
<section class="lead">{lead}</section>
</div>
{reading}
<section id="definitions"><h2>Definitions and conventions</h2>{"".join(definitions)}</section>
{related_structures(o, objects, cites, math)}
{f'<section id="maps"><h2>Maps</h2><ul class="map-list">{map_list}</ul></section>' if maps else ""}
{f'<section id="complexity"><h2>Computational complexity</h2>{complexity_body}</section>' if maps else ""}
{cites.section()}
</article>"""
    return page(o["name"], body, None, preview, root="../../../")


def map_page(m, content, object_content, data, settings, math):
    root = "../../"
    cites = Citations({**data.get("catalogue_references", {}), **data.get("references", {}),
                       **object_content.get("references", {}), **content.get("references", {})}, math)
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
    lead += question_links(m, "maps", data, root + "../")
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
    # inputs that lie in other spaces than the first, such as a point acted on by a dual quaternion, are named with their own spaces
    groups = {}
    for s in m["inputs"]:
        groups.setdefault(space_symbol(s, objects, m.get("base_ring", "R")), []).append(s.get("symbol"))
    first_space = space_symbol(first, objects, m.get("base_ring", "R"))
    if len(groups) > 1:
        items = [f"{', '.join(math(x) for x in syms if x)} in {where if space == first_space else math(space)}"
                 for space, syms in groups.items()]
        # the first item ends in a description of its space, so even two items are separated by a comma
        spaces = ", and ".join(items) if len(items) == 2 else series(items)
    else:
        spaces = f"{spaces} in {where}"
    if r"\mapsto" in symbol:
        # a symbol such as q ↦ q² already names the inputs, so the sentence states the spaces in words
        values = math(space_symbol(m['output'], objects, m.get('base_ring', 'R')))
        inputs = (f"<p>The map {math(symbol)} takes {spaces}. Its values lie in {values}.</p>" if len(groups) > 1
                  else f"<p>The map {math(symbol)} takes {spaces}, and its values lie in {values}.</p>")
    else:
        inputs = f"<p>The map {map_signature(m, objects, math)} takes {spaces}.</p>"
    parts = [
        "<h3>Inputs and output</h3>",
        inputs,
        # the description introduces the variables, so it comes before the formula that uses them
        "<h3>Definition</h3>", paragraphs(definition.get("description", ""), math, cites),
        f'<p class="display">{math(definition["expression"], display=True)}</p>',
        sources_line([*m.get("references", []), *(owner.get("references", []) if owner else [])], cites),
    ]
    # the coordinates of the value, and then the conventions by which two such maps count as equal
    if content.get("coordinates"):
        parts += ["<h3>Coordinates</h3>", f"<p>{prose(content.get('coordinates_intro', ''), math, cites)}</p>",
                  f'<p class="display">{math(content["coordinates"], display=True)}</p>']
    if m["kind"] == "polynomial":
        poly = m.get("polynomial", {})
        degree = poly.get("degree")
        # a degree that depends on the parameters is typeset, and a map without a recorded degree says nothing of it
        degree_text = (f" of total degree {math(value_latex(degree))}" if isinstance(degree, dict)
                       else f" of total degree {degree}" if degree is not None else "")
        parts += ["<h3>Conventions</h3>",
                  f"<p>The coordinates are {'homogeneous ' if poly.get('homogeneous') else ''}polynomials{degree_text}"
                  f", and two such maps are equal when their polynomials have the same coefficients "
                  f"{'(formal equality)' if poly.get('equality') == 'formal' else '(equality as functions)'}.</p>"]
    if m["kind"] == "rational":
        parts += ["<h3>Conventions</h3>",
                  "<p>The coordinates are quotients of polynomials, and the map is defined at the inputs where their "
                  "denominators are invertible. Two such maps are equal when they agree as rational functions.</p>"]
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
<nav class="crumbs" aria-label="Breadcrumb"><a href="{root}">Catalogue</a> › {f'<a href="{root}objects/{owner["slug"]}/">{escape(owner["name"])}</a> › ' if owner else ""}{escape(m["name"])}</nav>
<div class="article-top">{figure}
{article_head(m["name"], title_symbol, record)}
{tag_list(tags)}
{assessment_block(m)}
{f'<section class="lead">{lead}</section>' if lead else ""}
</div>
{further_reading(m, content)}
<section id="definitions"><h2>Definitions and conventions</h2>{"".join(parts + lean_definition(m, data, cites, "the map"))}</section>
{related_maps(m, data, cites, math, root)}
<section id="complexity"><h2>Computational complexity</h2>{"".join(complexity)}</section>
{data.get("circuit_sections", {}).get(m["id"], "")}
{cites.section()}
</article>"""
    return page(m["name"], body, None, bool(m.get("preview") or entry), root=root + "../")


FIELD_SYMBOL = r"\mathbb{{F}}_{{{q}}}"


def census_field_label(q, math):
    """The scalars of a census table: the field with q elements, or each row's own prime ring for finite rings."""
    return "each prime ring" if q == "prime-ring" else math(FIELD_SYMBOL.format(q=q))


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
    cites = Citations({**data.get("catalogue_references", {}), **content.get("references", {})}, math)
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
        tags.append(("Fields", ", ".join(census_field_label(c["field"], math) for c in censuses)))
        tags.append(("Classes", f"{classes:,}"))
    if chain:
        tags.append(("Within", f'<a href="{root}families/{chain[-1]["slug"]}/">{escape(chain[-1]["name"])}</a>'))
    # a written introduction replaces the record's summary and description at the top of the page
    if content.get("introduction"):
        lead = paragraphs(content["introduction"], math, cites)
    else:
        lead = paragraphs(f.get("summary", ""), math, cites) + paragraphs(f.get("description", ""), math, cites)
    lead += sources_line(f.get("references", []), cites)
    if f["slug"] == "finite-simple-groups" and (ROOT / "content" / "periodic-table.yml").is_file():
        lead += f'<p><a href="{root}../results/periodic-table/">Periodic table of the finite simple groups</a></p>'

    sections = []
    children = [x for x in data["families"] if x.get("parent") == f["id"]]
    members = [o for o in data["objects"] if f["id"] in o.get("families", [])]
    if children or members:
        items = "".join(f'<li><a href="{root}families/{x["slug"]}/">{escape(x["name"])}</a>: {prose(x["summary"], math, cites)}</li>'
                        for x in children)
        items += "".join(f'<li><a href="{root}objects/{o["slug"]}/">{escape(o["name"])}</a>: {prose(o["summary"], math, cites)}</li>'
                         for o in members)
        sections.append(f'<section id="members"><h2>Members</h2><ul class="map-list">{items}</ul></section>')

    if censuses and "dimension" not in f:
        # a census of structures: classes over each field, by the tensor rank of the algebra where it is known
        parts = []
        ranks = sorted({tr for s in stats for tr, _ in s["counts"] if tr != ""}, key=int)
        head = "".join(f"<th>{r}</th>" for r in ranks)
        body = "".join(
            f'<tr><th scope="row">{census_field_label(s["census"]["field"], math)}</th>'
            + "".join(f'<td>{sum(n for (tr, _), n in s["counts"].items() if tr == r):,}</td>' for r in ranks)
            + f'<td>{sum(n for (tr, _), n in s["counts"].items() if tr == ""):,}</td><td>{s["classes"]:,}</td></tr>'
            for s in stats)
        parts.append("<p>Number of isomorphism classes over each field by the tensor rank of the algebra, where it is "
                     "known exactly; the table gives bounds for the others.</p>"
                     f'<div class="table-scroll"><table class="data-table distribution"><thead>'
                     f'<tr><th rowspan="2">Field</th><th colspan="{max(len(ranks), 1)}" class="span">Tensor rank</th>'
                     f'<th rowspan="2">Bounds only</th><th rowspan="2">Classes</th></tr>'
                     f"<tr>{head or '<th></th>'}</tr></thead><tbody>{body}</tbody></table></div>")
        columns = censuses[0]["columns"]
        meanings = "".join(f"<dt><code>{escape(name)}</code></dt><dd>{prose(c['description'], math, cites)}</dd>"
                           for name, c in columns.items())
        parts.append(f'<h3>Columns</h3><dl class="columns">{meanings}</dl>')
        downloads = "".join(
            f'<tr><th scope="row">{census_field_label(c["field"], math)}</th><td><a href="{escape(c["table"])}">{escape(c["table"])}</a></td>'
            f'<td>{c["members"]:,}</td><td><code class="digest">{c["sha256"]}</code></td></tr>' for c in censuses)
        generators = ", ".join(sorted({f'<a href="{escape(c["generator"])}">{escape(c["generator"])}</a>' for c in censuses}))
        checks = "".join(paragraphs(c["checks"], math, cites) for c in censuses if c.get("checks"))
        parts.append(f'<h3>Tables</h3><div class="table-scroll"><table class="data-table"><thead><tr><th>Field</th><th>Table</th>'
                     f'<th>Rows</th><th>SHA-256</th></tr></thead><tbody>{downloads}</tbody></table></div>'
                     f'<p>Generated by {generators}.</p>{checks}')
        parts += census_lean(f, data, cites)
        sections.append(f'<section id="census"><h2>Census</h2>{"".join(parts)}</section>')
    elif censuses:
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
                f'<tr><th scope="row">{census_field_label(s["census"]["field"], math)}</th>'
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
            f'<tr><th scope="row">{census_field_label(c["field"], math)}</th><td><a href="{escape(c["table"])}">{escape(c["table"])}</a></td>'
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
<nav class="crumbs" aria-label="Breadcrumb"><a href="{root}">Catalogue</a>{crumbs} › {escape(f["name"])}</nav>
<div class="article-top">{figure}
{article_head(f["name"], math(f["symbol"]) if f.get("symbol") else "", f"Family {escape(f['id'])}")}
{tag_list(tags)}
<section class="lead">{lead}</section>
</div>
{"".join(sections)}
{cites.section()}
</article>
{'<script src="' + root + '../assets/census.js"></script>' if censuses else ""}"""
    return page(f["name"], body, None, False, root=root + "../")


# the columns of the periodic table of the finite simple groups that show five members in rows 2 to 6, while the
# columns of the exceptional families show three members in rows 4 to 6, below the key
PERIODIC_WIDE = {1, 2, 13, 14, 15, 16, 17, 18}
PERIODIC_CLASSES = [
    ("cyclic", "Cyclic"), ("alternating", "Alternating"), ("classical-chevalley", "Classical Chevalley"),
    ("chevalley", "Exceptional Chevalley"), ("classical-steinberg", "Classical Steinberg"),
    ("steinberg", "Exceptional Steinberg"), ("suzuki", "Suzuki"), ("ree-tits", "Ree and Tits"),
    ("mathieu", "Mathieu"), ("leech-lattice", "Leech lattice"), ("monster-section", "Monster sections"),
    ("pariah", "Pariahs")]


def periodic_order(order, math):
    """A group order for a cell: in full up to ten digits, and otherwise rounded to three significant digits."""
    digits = str(order).replace(",", "").strip()
    if len(digits) <= 10:
        return f"{int(digits):,}"
    mantissa = f"{int(digits[:3]) / 100:.2f}"
    return math(rf"{mantissa} \times 10^{{{len(digits) - 1}}}")


def periodic_table_page(table, data, math):
    """The periodic table of the finite simple groups: the 18 infinite families as columns with their smallest
    members, the generic member of each family in the seventh row, and the sporadic groups in two rows below, each
    cell linked to its record."""
    objects = {o["id"]: o for o in data["objects"]}

    def href(record):
        o = objects.get(record)
        return f"../../catalogue/objects/{escape(o['slug'])}/" if o else None

    def cell(entry, kind, column, row, generic=False, record=None):
        target = href(record or entry.get("record"))
        alternates = ", ".join(math(a) for a in entry.get("alternates", []))
        order = entry.get("generic_order") if generic else entry.get("order")
        order_html = (math(order) if generic else periodic_order(order, math)) if order else ""
        title = escape(f"order {entry['order']}" if entry.get("order") and not generic else "")
        inner = (f'<span class="pt-alt">{alternates}</span><span class="pt-symbol">{math(entry["label"])}</span>'
                 f'<span class="pt-order">{order_html}</span>')
        style = f"grid-column: {column}; grid-row: {row};"
        classes = f"pt-cell pt-{kind}{' pt-generic' if generic else ''}"
        if target:
            return f'<a class="{classes}" style="{style}" href="{target}" title="{title}">{inner}</a>'
        return f'<div class="{classes}" style="{style}" title="{title}">{inner}</div>'

    cells = []
    c2_label = (table.get("c2") or {}).get("label")
    for column, family in enumerate(table["columns"], 1):
        members = [m for m in family.get("members", []) if m.get("label") != c2_label]
        if column == 11 and table.get("tits"):
            # the Tits group stands at the head of the column of the Ree groups of type 2F4, as its derived group
            members = [table["tits"]] + members
            first_row, shown = 4, members[:3]
            cells += [cell(m, "ree-tits", column, first_row + i, record=m.get("record") or family["record"])
                      for i, m in enumerate(shown)]
        else:
            first_row, count = (2, 5) if column in PERIODIC_WIDE else (4, 3)
            cells += [cell(m, family["class"], column, first_row + i, record=family["record"])
                      for i, m in enumerate(members[:count])]
        cells.append(cell(family, family["class"], column, 7, generic=True))
    if table.get("trivial"):
        cells.append(cell(table["trivial"], "trivial", 1, 1))
    if table.get("c2"):
        cells.append(cell(table["c2"], "cyclic", 18, 1, record=table["columns"][-1]["record"]))
    for i, group in enumerate(table.get("sporadic", [])):
        row, column = (9, 4 + i) if i < 13 else (10, 4 + i - 13)
        cells.append(cell(group, group["class"], column, row))
    key = "".join(f'<li><span class="pt-swatch pt-{kind}"></span>{escape(label)}</li>' for kind, label in PERIODIC_CLASSES)
    cells.append(f'<div class="pt-title" style="grid-column: 3 / 17; grid-row: 1;">Finite simple groups</div>')
    cells.append(f'<div class="pt-key" style="grid-column: 3 / 13; grid-row: 2 / 4;"><ul>{key}</ul></div>')
    cells.append('<div class="pt-label" style="grid-column: 1 / 4; grid-row: 9 / 11;">Sporadic groups</div>')
    body = f"""<section class="hero"><h1>Periodic table of the finite simple groups</h1>
<p class="lede">By the classification of finite simple groups, every finite simple group is a cyclic group of prime
order, an alternating group of degree at least five, a group of Lie type in one of sixteen families, or one of
twenty-six sporadic groups. This table arranges the eighteen infinite families as columns, each with its smallest
members above the generic member in the seventh row, places the twenty-six sporadic groups in the two rows below, and
shows at the upper left of a cell its isomorphic copies in other families, apart from
{math(r"B_n(2^m) \cong C_n(2^m)")}.</p></section>
<p class="lede">The finiteness and simplicity of every group in this table, and the classification itself, are proved
in Lean by the formalization of the classification of finite simple groups by Axiom Math, for the definitions of
TauCeti, and its <a href="https://cfsg.axiommath.ai/proof-map">proof map</a> shows the whole proof.</p>
<div class="table-scroll pt-scroll"><div class="periodic-table">{"".join(cells)}</div></div>"""
    return page("Periodic table of the finite simple groups", body, "results", False, root="../../")
