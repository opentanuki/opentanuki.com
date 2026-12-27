"""The exponent of matrix multiplication: a question record about the value of a constant, the theorem records that
bound it, and a step plot of the best upper bound over time.

Every theorem bounds the constant from above, from below, or both at once when it gives the exact value. The plot
follows the least upper bound among the theorems that hold over the complex numbers, dated by the first work that
states or proves each of them, and it draws the steps that rest on preprints alone in their own style. Under the
release build only the theorems with a finished Lean proof take part, whether the proof belongs to the catalogue's
own Lean library or to an external formalization, as the periodic table also counts the external formalization of
the classification of finite simple groups.
"""

from html import escape
import re

import figures.exponent
import frontier
import pages

QUESTION = "QM000002"
RELATIONS = {"at-most": r"\le", "at-least": r"\ge", "exactly": "="}
UPPER, LOWER = ("at-most", "exactly"), ("at-least", "exactly")
COMPLEX = "D000013"
# works that have not been refereed, among the kinds of reference
UNREFEREED = ("preprint", "unpublished", "formalization", "repository", "software")
OWN_LIBRARY = "https://github.com/opentanuki/"


def value_latex(value):
    """A bound's value as LaTeX, from an integer or from a formula with its own rendering."""
    if not isinstance(value, dict):
        return str(value)
    return value.get("latex") or value["expression"]


def dated(reference):
    """A work's date as a fractional year, the middle of the year when only the year is known."""
    match = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", str(reference.get("date", "")))
    if match:
        y, m, d = map(int, match.groups())
        return y + (m - 1) / 12 + (d - 1) / 365
    return frontier.year(reference) + 0.5


def works(theorem):
    """The citations of the works behind a theorem: those that state or prove it, or else its formalizations."""
    def cited(*roles):
        return [e["citation"] for e in theorem["evidence"] if e["role"] in roles and "citation" in e]
    return cited("original-source") or cited("proof") or cited("formalization")


def own_library(citation, refs):
    """Whether a citation names the catalogue's own Lean library, whose proofs the plot credits as Lean proofs."""
    return refs[citation["reference"]].get("repository", {}).get("url", "").startswith(OWN_LIBRARY)


def formalization(theorem):
    """The citation of a theorem's finished Lean proof, by declaration and revision, or None."""
    return next((e["citation"] for e in theorem["evidence"] if e["role"] == "formalization"
                 and {"declaration", "revision"} <= e.get("citation", {}).keys()), None)


def covers_complex(theorem, domains):
    """Whether a theorem holds over the complex numbers: over every field, or over a listed domain that contains
    them, such as the fields of characteristic 0 or the infinite fields."""
    listed = theorem.get("domains")
    if listed is None or COMPLEX in listed:
        return True
    return any(domains[d].get("kind") == "class" and (domains[d].get("characteristic") == 0
                                                       or domains[d].get("slug") == "infinite-fields")
               for d in listed)


def page_body(database, data, references, release):
    """The body of the page and the MathML collector that holds its formulas."""
    expressions = frontier.database_module(database, "expressions")
    question = next(q for q in frontier.load(database, "question") if q["id"] == QUESTION)
    theorems = [t for t in frontier.load(database, "theorem") if t["question"] == QUESTION]
    if release:
        theorems = [t for t in theorems if t["id"] in data["verified_theorems"]]
    refs = {p["id"]: p for p in references}
    domains, scalars = data["domains"], question["scalars"]
    symbol = question["constant"]["symbol"]
    math = pages.MathML()
    cites = pages.Citations(data["catalogue_references"], math)

    def value(t):
        v = t["bound"]["value"]
        return expressions.approximate(v["expression"]) if isinstance(v, dict) else float(v)

    def first(t):
        cited = works(t)
        return min(dated(refs[c["reference"]]) for c in cited) if cited else 10 ** 4

    def preprint(t):
        """Whether every work that states or proves a theorem is unrefereed, such as a preprint."""
        cited = works(t)
        return bool(cited) and all(refs[c["reference"]]["type"] in UNREFEREED for c in cited)

    def bound_plain(t, symbol_tex):
        """A bound as plain text for a hover title, such as ω(ℂ) ≤ log2(7) ≈ 2.8074."""
        v = t["bound"]["value"]
        text = v["expression"] if isinstance(v, dict) else str(v)
        if not re.fullmatch(r"[0-9.]+(/[0-9]+)?", text):
            text += f" ≈ {value(t):.4f}"
        name = frontier.plain_symbol(symbol_tex.replace("\\omega", "ω"))
        return f"{name} {dict(zip(RELATIONS, '≤≥='))[t['bound']['relation']]} {text}"

    def bound_tex(t, symbol_tex=symbol):
        v = t["bound"]["value"]
        tex = f"{symbol_tex} {RELATIONS[t['bound']['relation']]} {value_latex(v)}"
        # a value that is not written as a decimal also shows its first digits
        if isinstance(v, dict) and not re.fullmatch(r"[0-9.]+", value_latex(v)):
            tex += rf" \approx {value(t):.4f}"
        return tex

    # the opening and the question come first, so that the references are numbered in the order of the page
    intro = (f"<p>For a field {math('K')}, the exponent of matrix multiplication {math(symbol)} is the infimum of the "
             f"real numbers {math(r'\tau')} for which two {math(r'n \times n')} matrices over {math('K')} can be "
             f"multiplied with {math(r'O(n^{\tau})')} arithmetic operations. Each faster algorithm lowers an upper "
             "bound on it, while a lower bound shows that no algorithm can do better.</p>")
    statement = pages.paragraphs(question["statement"], math, cites)
    history = pages.paragraphs(question["notes"], math, cites) if question.get("notes") else ""
    history += pages.sources_line(question.get("references", []), cites)

    # the plot: the least upper bound over the complex numbers, lowered by each theorem in the order of its date
    complex_symbol = re.sub(r"\(K\)", r"(\\mathbb{C})", symbol)
    candidates = sorted((t for t in theorems if t["bound"]["relation"] in UPPER and covers_complex(t, domains)
                         and works(t)), key=lambda t: (first(t), -value(t), t["id"]))
    steps, best = [], None
    for t in candidates:
        if best is None or value(t) < best - 1e-12:
            best = value(t)
            work = min(works(t), key=lambda c: dated(refs[c["reference"]]))
            # a proof in the catalogue's own Lean library is named as such, as the frontier labels its tiles
            who = "Lean proof" if own_library(work, refs) and refs[work["reference"]]["type"] == "formalization" \
                else frontier.credit(refs[work["reference"]])
            steps.append({"x": first(t), "y": best, "preprint": preprint(t),
                          "title": f"{who}: {bound_plain(t, complex_symbol)}"})
    chart, key = "", ""
    if steps:
        start = min(1969, int(steps[0]["x"]))
        lowest = min(2.0, min(s["y"] for s in steps))
        caption = ("Upper bounds on $\\omega(\\mathbb{C})$ proved in Lean, by year." if release else
                   "Best known upper bound on $\\omega(\\mathbb{C})$, by year.")
        svg = figures.exponent.bound_steps(steps, start - 1, 2028, lowest, 3.0, re.sub(r"\$", "", caption))
        chart = (f'<figure class="ex-figure svg-figure"><div class="ex-scroll">{svg}</div>'
                 f"<figcaption>{pages.prose(caption, math, cites)}</figcaption></figure>")
        kinds = {s["preprint"] for s in steps}
        key = "".join(f'<li><span class="ex-swatch ex-{kind}"></span>{label}</li>' for kind, label, present in (
            ("published", "Bound from a refereed publication", False in kinds),
            ("preprint", "Bound from a preprint or a formalization, not refereed", True in kinds)) if present)
        key = f'<div class="af-key ex-key"><ul>{key}</ul></div>'
    lede = (f"<p>Every theorem below that holds over the complex numbers bounds {math(complex_symbol)}, and the step "
            "plot follows the least of these upper bounds over time, dated by the first work that states or proves "
            "each theorem. Hovering over a marker names that work.</p>")

    # the table of every theorem in the order of its date, with its notes and the remarks of other sources below it
    notes, rows = [], []
    for t in sorted(theorems, key=lambda t: (first(t), t["id"])):
        cited = []
        for c in (e["citation"] for e in t["evidence"] if e["role"] in ("original-source", "proof") and "citation" in e):
            reference = refs[c["reference"]]
            where = f", {escape(c['locator'])}" if c.get("locator") else ""
            kind = ", preprint" if reference["type"] == "preprint" else ""
            cited.append(f"{escape(frontier.credit(reference))} {cites.cite(c['reference'])}{where}{kind}")
        for e in t["evidence"]:
            if "derivation" in e:
                notes.append(f'<li id="note-{len(notes) + 1}">On {escape(t["id"])}: '
                             f'{pages.prose(e["derivation"], math, cites)}</li>')
                cited.append(f'<a href="#note-{len(notes)}">Proof in Note {len(notes)}</a>')
        for key_ in t.get("references", []):
            cited.append(f"See also {escape(frontier.credit(refs[key_]))} {cites.cite(key_)}")
        if t.get("notes"):
            notes.append(f'<li id="note-{len(notes) + 1}">On {escape(t["id"])}: {pages.prose(t["notes"], math, cites)}'
                         "</li>")
            cited.append(f'<a href="#note-{len(notes)}">Note {len(notes)}</a>')
        for a in t.get("annotations", []):
            by = f"{escape(frontier.credit(refs[a['reference']]))} {cites.cite(a['reference'])}"
            where = f", {escape(a['locator'])}" if a.get("locator") else ""
            notes.append(f'<li id="note-{len(notes) + 1}">On {escape(t["id"])}, {by}{where}: '
                         f'{pages.prose(a["notes"], math, cites)}</li>')
            cited.append(f'<a href="#note-{len(notes)}">Note {len(notes)}</a>')
        lean = "—"
        formal = formalization(t)
        if formal:
            link = escape(frontier.lean_link(formal, refs[formal["reference"]]))
            # the database marks a proof in an external repository that was not rebuilt for the catalogue
            mark = pages.external_tag() if formal.get("external") else ""
            lean = (f'<a href="{link}">{escape(formal["declaration"].rsplit(".", 1)[-1])}</a>{mark} '
                    f"{cites.cite(formal['reference'])}")
        relation = t["bound"]["relation"]
        kind = "ex-upper" if relation == "at-most" else "ex-lower" if relation == "at-least" else "ex-exact"
        fields = frontier.fields_math(t.get("domains"), domains, scalars, math)
        rows.append(f'<tr><td><span class="af-id">{escape(t["id"])}</span> {escape(t["name"])}</td>'
                    f'<td class="ex-bound {kind}">{math(bound_tex(t))}</td><td>{fields[0].upper() + fields[1:]}</td>'
                    f'<td>{"<br>".join(cited) or "—"}</td><td class="af-proof">{lean}</td></tr>')
    table = ('<div class="table-scroll"><table class="data-table af-theorems ex-theorems"><thead><tr><th>Theorem</th>'
             "<th>Bound</th><th>Fields</th><th>Sources</th><th>Lean proof</th></tr></thead>"
             f'<tbody>{"".join(rows)}</tbody></table></div>')
    notes_html = f'<h3>Notes</h3><ol class="af-notes">{"".join(notes)}</ol>' if notes else ""

    # the external formalizations are credited by name, as the periodic table credits the classification
    outside = {}
    for t in theorems:
        formal = formalization(t)
        if formal and formal.get("external"):
            outside.setdefault(formal["reference"], []).append(t["id"])
    credit_html = ""
    if outside:
        named = pages.series([f"{escape(frontier.credit(refs[r]))} {cites.cite(r)} for {pages.series(ids)}"
                              for r, ids in outside.items()])
        credit_html = (f'<p class="proof-link">The Lean proofs marked external come from formalizations outside the '
                       f"catalogue's own Lean library, namely {named}. Each proves its theorem for its own Lean "
                       "definition of the exponent, which the notes compare with the definition above, and these "
                       "proofs have not been rebuilt for this catalogue.</p>")
    empty = "" if theorems else '<p class="note">No theorem with a Lean proof bounds the exponent yet.</p>'

    body = f"""<article class="article af-article ex-article">
<nav class="crumbs" aria-label="Breadcrumb"><a href="../">Results</a> › Research projects</nav>
<header class="article-head"><h1>Exponent of matrix multiplication</h1></header>
<div class="lead">{intro}</div>
<section><h2>The question</h2>{statement}{history}</section>
{f'<section><h2>Upper bounds over time</h2>{lede}{chart}{key}</section>' if steps else ""}
<section><h2>Theorems</h2>{empty}{table if theorems else ""}{credit_html}{notes_html}</section>
{cites.section()}
</article>"""
    return body, math
