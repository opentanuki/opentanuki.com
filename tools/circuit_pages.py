"""Circuit pages and the circuit sections of map pages, built from the circuit records and their program files.

Every count and drawing comes from the database: the records, and each circuit's program file as parsed by the
database's own checker in tools/circuits.py.
"""

from html import escape
import importlib.util
import shutil
import subprocess

import circuit_graph
from layout import page
from pages import Citations, prose

# the repository whose files the Source links open
DATABASE_REPOSITORY = "https://github.com/opentanuki/database"


def load_checker(database):
    """The database's circuit checker, loaded from its path."""
    spec = importlib.util.spec_from_file_location("catalogue_circuits", database / "tools" / "circuits.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Circuits:
    """The circuits of the catalogue with their parsed programs and the counts read from them."""

    def __init__(self, database, data, circuits, algorithms):
        self.checker = load_checker(database)
        self.database = database
        self.data = data
        self.algorithms = {a["id"]: a for a in algorithms}
        maps = {m["id"]: m for m in data["maps"]}
        self.entries = []
        for record, path in circuits:
            program = self.checker.parse((path.parent / record["file"]).read_text(encoding="utf-8"))
            analysis = self.checker.analyze(program)
            algorithm = self.algorithms[record["algorithm"]]
            self.entries.append({
                "record": record, "path": path, "program": program, "analysis": analysis,
                "algorithm": algorithm, "map": maps[algorithm["map"]],
                "counts": {"products": analysis.products, "additions": analysis.additions_and_subtractions,
                           "scalings": analysis.scalar_multiplications, "depth": analysis.depth},
            })
        self.by_map = {}
        for entry in self.entries:
            self.by_map.setdefault(entry["map"]["id"], []).append(entry)


def git(database, *args):
    """The output of a read-only git command in the database checkout, or None when it fails."""
    try:
        run = subprocess.run(["git", "-C", str(database), *args], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    return run.stdout.strip() if run.returncode == 0 else None


def source_link(entry, database):
    """The circuit's program file in the database repository, at the last commit that changed it when the checkout
    holds that version, and on the main branch otherwise."""
    path = (entry["path"].parent / entry["record"]["file"]).relative_to(database).as_posix()
    revision = git(database, "log", "-1", "--format=%H", "--", path)
    clean = revision and git(database, "diff", "--quiet", "HEAD", "--", path) is not None
    return f"{DATABASE_REPOSITORY}/blob/{revision if clean else 'main'}/{path}"


def located(citation, data):
    """A link to a file or declaration in a cited repository, at the cited revision when there is one."""
    if citation.get("url"):
        return citation["url"]
    repo = data.get("catalogue_references", {}).get(citation.get("reference"), {}).get("url")
    if not repo:
        return None
    if citation.get("path"):
        return f"{repo}/blob/{citation.get('revision') or 'HEAD'}/{citation['path']}"
    return repo


def lean_link(entry, data):
    """A Lean proof of the circuit: a formalization or proof-assistant verification that the circuit record cites or
    that names the circuit as a target, or else one cited by a result that names the circuit's algorithm."""
    record = entry["record"]
    verifications = data.get("verifications", {})

    def from_verification(check, key):
        if check.get("method") != "proof-assistant":
            return None
        for target in check.get("targets") or [check.get("target", {})]:
            if key in target.values():
                return located({**check.get("source", {}), **{k: target[k] for k in ("path",) if k in target}}, data)
        return located(check.get("source", {}), data)

    def from_evidence(items, key):
        for item in items:
            if item["role"] == "formalization" and "citation" in item:
                link = located(item["citation"], data)
                if link:
                    return link
            if "verification" in item and item["verification"] in verifications:
                link = from_verification(verifications[item["verification"]], key)
                if link:
                    return link
        return None

    link = from_evidence(record.get("evidence", []), record["id"])
    if link:
        return link
    for check in verifications.values():
        targets = check.get("targets") or [check.get("target", {})]
        if any(t.get("circuit") == record["id"] for t in targets):
            link = from_verification(check, record["id"])
            if link:
                return link
    for result in data.get("results", []):
        named = set(result.get("algorithms", []))
        value = result.get("value")
        for point in value.get("points", []) if isinstance(value, dict) else []:
            named.update(point.get("algorithms", []))
        if record["algorithm"] in named:
            link = from_evidence(result.get("evidence", []), result["id"])
            if link:
                return link
    return None


def circuit_link(entry, root):
    return f'<a href="{root}circuits/{entry["record"]["slug"]}/">{escape(entry["record"]["name"])}</a>'


def line_targets(program, full):
    """The drawing node that each program line links to, or None for a line without one."""
    targets = {}
    if not full:
        return targets
    alias = {name: f"n-{name}" for names in program.inputs for name in names}
    for line in program.lines:
        alias[line.name] = alias[line.terms[0][1]] if line.is_copy else f"n{line.number}"
        targets[line.number] = alias[line.name]
    outputs = {name: f"n-out{j}" for j, name in reversed(list(enumerate(program.outputs)))}
    for line in program.lines:
        if line.is_copy and line.name in outputs:
            targets[line.number] = outputs[line.name]
    return targets


def code_block(program, full):
    """The program file verbatim, with an anchor on every line and links to and from the drawing."""
    targets = line_targets(program, full)
    out = []
    for number, raw in enumerate(program.source, 1):
        text = raw.rstrip()
        if text.startswith("#") or not text.strip():
            body = f'<span class="cm">{escape(text)}</span>' if text else ""
        elif full and (number in program.input_lines or number == program.output_line):
            words = text.split()
            names = []
            for k, word in enumerate(words[1:]):
                target = f"n-{word}" if number in program.input_lines else f"n-out{k}"
                names.append(f'<a href="#{target}">{escape(word)}</a>')
            body = f'<span class="kw">{escape(words[0])}</span> ' + " ".join(names)
        else:
            body = escape(text)
        target = targets.get(number)
        gutter = (f'<a class="ln" href="#{target}" title="Show in the drawing">{number}</a>' if target
                  else f'<a class="ln" href="#L{number}">{number}</a>')
        out.append(f'<span class="code-line" id="L{number}">{gutter}{body}</span>')
    # each line is an inline block on a line of its own, so that copied text keeps its line breaks
    return "\n".join(out)


def counts_cells(entry):
    c = entry["counts"]
    return "".join(f"<td>{c[key]}</td>" for key in ("products", "additions", "scalings", "depth"))


def comparison_table(entries, root, current=None):
    head = ("<thead><tr><th>Circuit</th><th>Products</th><th>Additions and subtractions</th>"
            "<th>Multiplications by a constant</th><th>Depth</th></tr></thead>")
    rows = "".join(f'<tr{" class=current" if e is current else ""}><td>{circuit_link(e, root)}</td>{counts_cells(e)}</tr>'
                   for e in entries)
    return f'<div class="table-scroll"><table class="data-table cg-compare">{head}<tbody>{rows}</tbody></table></div>'


def map_section(mapping, circuits, root="../../"):
    """The Circuits section of a map page, listing every circuit for the map with its counts."""
    entries = sorted(circuits.by_map.get(mapping["id"], []), key=lambda e: e["record"]["id"])
    if not entries:
        return ""
    return ('<section id="circuits"><h2>Circuits</h2><p>A circuit fixes every arithmetic operation of one way to '
            'compute the map, and the counts below are read from its program.</p>'
            f'{comparison_table(entries, root)}</section>')


def circuit_page(entry, circuits, data, math):
    """A compact page like the proof graph pages: the title, then the drawing and the program side by side."""
    root = "../../"
    record, mapping, program = entry["record"], entry["map"], entry["program"]
    cites = Citations(data.get("catalogue_references", {}))
    objects = {o["id"]: o for o in data["objects"]}
    owner_id = mapping["definition"].get("object") or next((s.get("object") for s in mapping["inputs"] if s.get("object")), None)
    owner = objects.get(owner_id)
    full = len(program.lines) <= circuit_graph.FULL_GRAPH_LIMIT
    title = f"Drawing of the circuit {record['name']}"
    if full:
        drawing, rules = circuit_graph.svg(program, entry["analysis"], circuits.checker, title)
    else:
        drawing, rules = circuit_graph.summary_svg(program, entry["analysis"], circuits.checker, title), ""
    file = record["file"]
    crumbs = (f'<a href="{root}index.html">Catalogue</a> › '
              + (f'<a href="{root}objects/{owner["slug"]}/">{escape(owner["name"])}</a> › ' if owner else "")
              + f'<a href="{root}maps/{mapping["slug"]}/">{escape(mapping["name"])}</a> › {escape(record["name"])}')
    summary = f'<p class="cg-summary">{prose(record["summary"], math, cites)}</p>' if record.get("summary") else ""
    counts = entry["counts"]
    size = f"{len(program.lines)} lines · {counts['products']} products"
    lean = lean_link(entry, data)
    links = ([f'<a href="{escape(lean)}">Lean proof ↗</a>'] if lean else []) + [
        f'<a href="{escape(source_link(entry, circuits.database))}">Source ↗</a>',
        f'<a href="{escape(file)}" download>{escape(file)} ↓</a>']
    key = circuit_graph.key() if full else ""
    body = f"""<div class="cg-page">
<div class="cg-heading"><div><nav class="crumbs" aria-label="Breadcrumb">{crumbs}</nav>
<h1>{escape(record["name"])}</h1>{summary}</div>
<p class="cg-direction">{"Inputs at the top → outputs at the bottom" if full else "First band at the top → outputs at the bottom"}</p></div>
<section class="cg-viewer" id="drawing" aria-label="Drawing and program">
<div class="cg-toolbar"><span class="cg-toolbar-count">{escape(record["id"])} · {size}</span>
<span class="cg-toolbar-help js-only">Drag to pan · scroll or pinch to zoom · select a node or a line</span>
<span class="cg-toolbar-help nojs-only">Scroll the drawing to move around · select a node or a line</span>
<div class="cg-zoom js-only" role="group" aria-label="Drawing view"><button type="button" id="cg-zoom-out" title="Zoom out" aria-label="Zoom out">−</button><button type="button" id="cg-zoom-in" title="Zoom in" aria-label="Zoom in">+</button><button type="button" id="cg-fit">Fit</button></div></div>
<div class="cg-workspace"><div class="cg-stage"><div class="cg-viewport" id="cg-viewport">{drawing}</div>{key}</div>
<aside class="cg-program" id="program" aria-label="Program"><div class="cg-program-head"><span>Program</span></div>
<div class="cg-code" tabindex="0"><pre><code>{code_block(program, full)}</code></pre></div></aside></div>
<div class="cg-bottom">{"".join(links)}</div>
</section>
</div>
<script src="{root}assets/circuit.js"></script>"""
    head = f"<style>\n{rules}\n</style>\n" if rules else ""
    return page(record["name"], body, None, False, root=root, head=head)


def publish(circuits, out):
    """Copy every circuit's program file beside its page."""
    for entry in circuits.entries:
        folder = out / "circuits" / entry["record"]["slug"]
        folder.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(entry["path"].parent / entry["record"]["file"], folder / entry["record"]["file"])
