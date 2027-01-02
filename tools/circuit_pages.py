"""Typeset and wrap the optional circuit-graph viewer pages in the catalogue layout."""

from collections import Counter
from html import unescape
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

import incremental
from layout import page


# The graph tool owns the drawing and the linked program. The website adds catalogue metadata.
PANEL = "<!-- circuit-information -->"
DEFINITION = "<!-- algorithm-definition -->"


def reserve_panel(body):
    aside = re.search(r'<aside\b[^>]*\bid="program"[^>]*>', body)
    if not aside:
        raise ValueError("Circuit viewer fragment has no program panel")
    return body[:aside.end()] + PANEL + body[aside.end():]


def split_styles(head):
    """Separate numbered operations from named inputs, outputs and constants.

    The drawing tool emits flat selector lists, one selector per line. Only
    split those lists. An unknown head is left intact, including its order.
    """
    start, end = "<style>\n", "\n</style>\n"
    if not head.startswith(start) or not head.endswith(end):
        return "", head
    operations, other = [], []
    for rule in head[len(start):-len(end)].split("}\n"):
        selectors, sep, value = rule.removesuffix("}").partition(" {")
        if not sep or "{" in value or "}" in value:
            return "", head
        numbered, named = [], []
        for selector in selectors.split(",\n"):
            if not selector.startswith("body:not(.cg-live):has("):
                return "", head
            group = numbered if re.search(r":has\(#n\d+:target,", selector) else named
            group.append(selector)
        for group, rules in ((numbered, operations), (named, other)):
            if group:
                rules.append(",\n".join(group) + " {" + value + "}")
    local = start + "\n".join(other) + end if other else ""
    return "\n".join(operations), local


def shared_styles(built, manifest, out):
    """Share byte-identical operation selectors. Unique rules stay inline."""
    counts = Counter()
    for item in manifest:
        css, _ = split_styles((built / item["head"]).read_text(encoding="utf-8"))
        if css:
            counts[incremental.digest(css)] += 1
    written = set()
    for item in manifest:
        head = (built / item["head"]).read_text(encoding="utf-8")
        css, local = split_styles(head)
        key = incremental.digest(css)
        if counts[key] < 2:
            yield head
            continue
        path = f"assets/circuit-lines/{key}.css"
        if key not in written:
            incremental.write(out / path, css)
            written.add(key)
        yield f'<link rel="stylesheet" href="../../../{path}">\n' + local


def build(tool, database, out, math, keys=None):
    """The circuit pages keyed by their paths in the site."""
    script = tool / "circuit_graph.py"
    if not script.is_file():
        raise SystemExit(f"No circuit-graph tool at {tool}; give its checkout with --circuit-graph")
    documents = {}
    with tempfile.TemporaryDirectory() as folder:
        built = Path(folder)
        # the tool redraws only the circuits whose fingerprints are not in its cache
        run = subprocess.run([sys.executable, str(script), str(database), *(keys or ["--all"]), "--fragments",
                              "--link-root", "../../", "--asset-root", "../../../assets/", "--output", str(built),
                              "--cache", str(incremental.CACHE / "circuits")],
                             capture_output=True, text=True)
        if run.returncode:
            raise SystemExit(run.stderr or run.stdout)
        manifest = json.loads((built / "manifest.json").read_text(encoding="utf-8"))["circuits"]
        for item, style in zip(manifest, shared_styles(built, manifest, out)):
            body = re.sub(r'<span class="cg-tex">(.*?)</span>', lambda m: math(unescape(m[1])),
                          (built / item["fragment"]).read_text(encoding="utf-8"))
            head = '<link rel="stylesheet" href="../../../assets/circuit.css">\n' + style
            documents[f"catalogue/circuits/{item['slug']}/index.html"] = page(
                item["name"], reserve_panel(body) + DEFINITION, "algorithms", False, root="../../../", head=head)
            folder_out = out / "catalogue" / "circuits" / item["slug"]
            folder_out.mkdir(parents=True, exist_ok=True)
            incremental.copy(built / item["slug"] / item["file"], folder_out / item["file"])
        for name in ("circuit.css", "circuit.js"):
            incremental.copy(built / "assets" / name, out / "assets" / name)
    return documents
