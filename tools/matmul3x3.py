"""The tensor rank of 3x3 matrix multiplication: every recorded bound on the tensor rank and the border rank of the
product of two 3x3 matrices, with its scalars, sources, and Lean proof.

Every bound, scalar condition, source, and proof on the page is a field of a result record on matrix multiplication
at m = n = p = 3, and every row links to its result on the page of the map. Under the release build only the results
with a passed Lean check take part.
"""

from html import escape

import cayley_dickson
import pages

SLUG, TITLE = "matrix-multiplication-3x3-tensor-rank", "Tensor rank of 3×3 matrix multiplication"
MAP = "M000100"
INSTANCE = {"m": 3, "n": 3, "p": 3}
# tensor rank first, then border rank
MEASURES = ("MEAS000001", "MEAS000002")
LOWER, UPPER = ("lower-bound",), ("upper-bound",)


def selected(results):
    """The established, accepted, active results on 3x3 matrix multiplication for the two measures, ordered by
    measure, then lower bounds (strongest first) before exact values before upper bounds."""
    rows = [r for r in results if r["map"] == MAP and r.get("status") == "established"
            and r.get("review") == "accepted" and r.get("lifecycle", {}).get("status", "active") == "active"
            and {k: v for k, v in (r.get("parameters") or {}).items() if k in INSTANCE} == INSTANCE
            and r["measure"]["id"] in MEASURES and not r.get("asymptotic") and isinstance(r.get("value"), int)]

    def order(r):
        kind = 0 if r["relation"] in LOWER else 2 if r["relation"] in UPPER else 1
        value = -r["value"] if kind == 0 else r["value"]
        return MEASURES.index(r["measure"]["id"]), kind, value, int(r["id"][1:])
    return sorted(rows, key=order)


def page_body(database, data, references, release):
    """The body of the page and the MathML collector that holds its formulas."""
    refs = {p["id"]: p for p in references}
    maps = {m["id"]: m for m in data["maps"] if not m.get("preview")}
    measures, domains = data["measures"], data["domains"]
    math = pages.MathML()
    cites = pages.Citations(data["catalogue_references"], math)
    rows = selected(data["results"])
    intro = (f"<p>For a field {math('K')}, the tensor rank of {math(r'3 \times 3')} matrix multiplication over "
             f"{math('K')} is the least number {math('r')} of products, each of a linear form in the entries of the "
             f"first matrix and a linear form in the entries of the second, whose linear combinations give every "
             f"entry of the product. The border rank is the least such {math('r')} for products that "
             "approximate the matrix product arbitrarily closely. Both depend on the field, so each bound below "
             "is listed with the scalars over which it holds.</p>")
    notes, sections = [], []
    for measure_id, heading in (("MEAS000001", "Tensor rank"), ("MEAS000002", "Border rank")):
        part = [r for r in rows if r["measure"]["id"] == measure_id]
        if part:
            sections.append(f"<section><h2>{escape(heading)}</h2>"
                            f"{cayley_dickson.table_html(part, maps, measures, refs, domains, math, cites, notes)}"
                            "</section>")
    empty = "" if sections else '<p class="note">No result on this instance is recorded yet.</p>'
    notes_html = (f'<section><h2>Notes</h2><ol class="af-notes">{"".join(notes)}</ol></section>' if notes else "")
    lede = '<p class="proof-link">Each identifier links to the result on the page of its map.</p>'
    body = f"""<article class="article af-article ex-article">
<nav class="crumbs" aria-label="Breadcrumb"><a href="../">Results</a> › Research projects</nav>
<header class="article-head"><h1>{escape(TITLE)}</h1></header>
<div class="lead">{intro}</div>
{empty}{"".join(sections)}{lede if sections else ""}{notes_html}
{cites.section()}
</article>"""
    return body, math
