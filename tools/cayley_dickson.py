"""Multiplication in the Cayley-Dickson algebras and in their loop algebras: the bounds that the formalization
cd-complexity proves for both families, and the tensor rank of split octonion multiplication that it proves as well.

Each table lists the accepted, established results on one map whose evidence cites the formalization, leaving out
those that fix a member of a family, so that every bound, scalar condition, source, and Lean proof on the page is a
field of a result record, and every row links to its result on the page of the map. Under the release build only the
results with a passed Lean check take part, as on the map pages.
"""

from html import escape
import re
from urllib.parse import quote

import frontier
import pages

SLUG, TITLE = "cayley-dickson-multiplication", "Cayley-Dickson multiplication"
# the formalization whose results the page presents
REFERENCE = "P000800"
# the two families, each by its multiplication map and its object, and then split octonion multiplication
FAMILIES = (("M000013", "O000006"), ("M000014", "O000008"))
SPLIT_OCTONIONS = "M001014"
# the measures in the order of the rows: total operations, tensor rank, and border rank
MEASURES = ("MEAS000006", "MEAS000001", "MEAS000002")
LOWER = ("lower-bound", "big-omega", "little-omega")
UPPER = ("upper-bound", "big-o", "little-o")
SIGNS = {"lower-bound": r"\geq", "upper-bound": r"\leq", "exact": "="}
ASYMPTOTIC = {"big-o": "O({})", "little-o": "o({})", "big-omega": r"\Omega({})", "little-omega": r"\omega({})",
              "big-theta": r"\Theta({})", "asymptotic-equivalence": r"\sim {}"}


def cites_reference(result):
    """Whether a result's evidence cites the formalization."""
    return any(e.get("citation", {}).get("reference") == REFERENCE for e in result.get("evidence", []))


def selected(results, map_id):
    """The results on one map that the page lists, ordered by measure, then lower bounds before exact values before
    upper bounds, and then by identifier."""
    rows = [r for r in results if r["map"] == map_id and r.get("status") == "established"
            and r.get("review") == "accepted" and r.get("lifecycle", {}).get("status", "active") == "active"
            and "parameters" not in r and r["measure"]["id"] in MEASURES and cites_reference(r)]

    def order(r):
        relation = r["relation"]
        kind = 0 if relation in LOWER else 2 if relation in UPPER else 1
        return MEASURES.index(r["measure"]["id"]), kind, int(r["id"][1:])
    return sorted(rows, key=order)


def greek(text):
    """A condition written in words, such as epsilon > 0, as LaTeX with its Greek letters as symbols."""
    return re.sub(r"[A-Za-z]+", lambda m: "\\" + m.group() if m.group() in pages.GREEK else m.group(), text)


def bound_html(r, math):
    """A result's bound as typeset text, such as ≥ 2^n or O(N log N), followed by the quantifiers and the
    definitions of its asymptotic form."""
    tex, relation = pages.value_latex(r["value"]), r["relation"]
    shown = ASYMPTOTIC[relation].format(tex) if relation in ASYMPTOTIC else f"{SIGNS[relation]} {tex}"
    kind = "ex-lower" if relation in LOWER else "ex-upper" if relation in UPPER else "ex-exact"
    asymptotic = r.get("asymptotic", {})
    words = [f"for every {math(greek(q['condition']))}" if q.get("condition") else ""
             for q in asymptotic.get("quantifiers", []) if q["quantifier"] == "for-all"]
    words += ["where " + math(name + r" \coloneqq " + pages.value_latex(value))
              for name, value in asymptotic.get("definitions", {}).items()]
    extra = ", ".join(w for w in words if w)
    return (f'<span class="ex-bound {kind}">{math(shown)}</span>'
            + (f'<br><small>{extra[0].upper() + extra[1:]}</small>' if extra else ""))


def scalars_html(r, domains, math, cites):
    """The rings or fields over which a result holds, from its domain and its assumptions."""
    row = {"domain": r.get("domain"), "assumptions": r.get("assumptions", []), "parameters": [], "base": None}
    return pages.row_label(row, domains, math, cites)


def table_html(rows, maps, measures, refs, domains, math, cites, notes):
    """One table of results, with a row for each result that links to the result on the page of its map."""
    body = []
    for r in rows:
        cited = []
        for e in r.get("evidence", []):
            c = e.get("citation", {})
            if e["role"] in ("original-source", "proof") and c:
                where = f", {escape(c['locator'])}" if c.get("locator") else ""
                cited.append(f"{escape(frontier.credit(refs[c['reference']]))} {cites.cite(c['reference'])}{where}")
            elif "derivation" in e:
                notes.append(f'<li id="note-{len(notes) + 1}">On {escape(r["id"])}: '
                             f'{pages.prose(e["derivation"], math, cites)}</li>')
                cited.append(f'<a href="#note-{len(notes)}">Proof in Note {len(notes)}</a>')
        lean = []
        for e in r.get("evidence", []):
            c = e.get("citation", {})
            if e["role"] == "formalization" and "declaration" in c:
                link = escape(frontier.lean_link(c, refs[c["reference"]]))
                name = escape(c["declaration"].rsplit(".", 1)[-1])
                # the database marks a proof in an external repository that was not rebuilt for the catalogue
                mark = pages.external_tag() if c.get("external") else ""
                lean.append((f'<a href="{link}">{name}</a>' if link else name) + mark)
        mapping = maps[r["map"]]
        href = f"../../catalogue/maps/{quote(mapping['slug'])}/#{quote(r['id'])}"
        measure = measures.get((r["measure"]["id"], r["measure"]["version"]), {})
        body.append(f'<tr><td><a class="af-id" href="{href}">{escape(r["id"])}</a></td>'
                    f'<td>{escape(measure.get("name", r["measure"]["id"]))}</td><td>{bound_html(r, math)}</td>'
                    f'<td>{scalars_html(r, domains, math, cites)}</td><td>{"<br>".join(cited) or "—"}</td>'
                    f'<td class="af-proof">{"<br>".join(lean) or "—"}</td></tr>')
    return ('<div class="table-scroll"><table class="data-table af-theorems ex-theorems"><thead><tr><th>Result</th>'
            "<th>Measure</th><th>Bound</th><th>Scalars</th><th>Sources</th><th>Lean proof</th></tr></thead>"
            f'<tbody>{"".join(body)}</tbody></table></div>')


def page_body(database, data, references, release):
    """The body of the page and the MathML collector that holds its formulas. The results are those of the build,
    which the release build has already limited to the ones with a passed Lean check."""
    refs = {p["id"]: p for p in references}
    maps = {m["id"]: m for m in data["maps"] if not m.get("preview")}
    objects = {o["id"]: o for o in data["objects"]}
    # every version of every measure, keyed by identifier and version
    measures, domains = data["measures"], data["domains"]
    math = pages.MathML()
    cites = pages.Citations(data["catalogue_references"], math)
    source = refs[REFERENCE]

    # the opening names the two families by their records and credits the formalization, so it is cited first
    (cd_map, cd_object), (loop_map, loop_object) = FAMILIES
    cd, loop = objects[cd_object], objects[loop_object]
    intro = (f"<p>For a commutative ring {math('R')} and an integer {math(r'n \geq 0')}, the Cayley-Dickson algebra "
             f"{math(cd['symbol'])} over {math('R')} has dimension {math(pages.dimension_latex(cd['dimension']))}, "
             f"and the loop algebra {math(loop['symbol'])} of its Cayley-Dickson loop has dimension "
             f"{math(pages.dimension_latex(loop['dimension']))}. The tables below collect the bounds on the cost of "
             f"multiplication in both families that the Lean formalization {escape(source['title'])} by "
             f"{escape(frontier.credit(source))} {cites.cite(REFERENCE)} proves, together with the tensor rank of "
             f"{escape(maps[SPLIT_OCTONIONS]['name'].lower())}.</p>")

    notes, sections = [], []
    for heading, map_id in ((cd["name"], cd_map), (loop["name"], loop_map),
                            (maps[SPLIT_OCTONIONS]["name"], SPLIT_OCTONIONS)):
        rows = selected(data["results"], map_id)
        if rows:
            sections.append(f"<section><h2>{escape(heading)}</h2>"
                            f"{table_html(rows, maps, measures, refs, domains, math, cites, notes)}</section>")
    empty = "" if sections else '<p class="note">No result of the formalization is recorded yet.</p>'
    notes_html = (f'<section><h2>Notes</h2><ol class="af-notes">{"".join(notes)}</ol></section>' if notes else "")
    lede = ('<p class="proof-link">Each identifier links to the result on the page of its map, and the Lean proofs '
            "marked external are not rebuilt with the Lean library of this site.</p>")

    body = f"""<article class="article af-article ex-article">
<nav class="crumbs" aria-label="Breadcrumb"><a href="../">Results</a> › Research projects</nav>
<header class="article-head"><h1>{escape(TITLE)}</h1></header>
<div class="lead">{intro}</div>
{empty}{"".join(sections)}{lede if sections else ""}{notes_html}
{cites.section()}
</article>"""
    return body, math
