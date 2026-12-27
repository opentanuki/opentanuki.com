"""The catalogue's circuit pages, built by the circuit-graph tool, and the Circuits sections of map pages.

The tool draws each circuit from the database checkout and writes the body and head of its page with a manifest of
the circuits. This module runs it, typesets the formulas that the tool leaves as TeX, wraps each page in the site's
frame, and lists each map's circuits from the manifest.
"""

from html import escape, unescape
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from layout import page


def build(tool, database, out, math, keys=None):
    """The circuit pages keyed by their paths in the site, and the manifest of the circuits."""
    script = tool / "circuit_graph.py"
    if not script.is_file():
        raise SystemExit(f"No circuit-graph tool at {tool}; give its checkout with --circuit-graph")
    documents = {}
    with tempfile.TemporaryDirectory() as folder:
        built = Path(folder)
        run = subprocess.run([sys.executable, str(script), str(database), *(keys or ["--all"]), "--fragments",
                              "--link-root", "../../", "--asset-root", "../../../assets/", "--output", str(built)],
                             capture_output=True, text=True)
        if run.returncode:
            raise SystemExit(run.stderr or run.stdout)
        manifest = json.loads((built / "manifest.json").read_text(encoding="utf-8"))["circuits"]
        for item in manifest:
            body = re.sub(r'<span class="cg-tex">(.*?)</span>', lambda m: math(unescape(m[1])),
                          (built / item["fragment"]).read_text(encoding="utf-8"))
            head = '<link rel="stylesheet" href="../../../assets/circuit.css">\n' + (built / item["head"]).read_text(encoding="utf-8")
            documents[f"catalogue/circuits/{item['slug']}/index.html"] = page(item["name"], body, None, False, root="../../../", head=head)
            folder_out = out / "catalogue" / "circuits" / item["slug"]
            folder_out.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(built / item["slug"] / item["file"], folder_out / item["file"])
        for name in ("circuit.css", "circuit.js"):
            shutil.copyfile(built / "assets" / name, out / "assets" / name)
    return documents, manifest


def map_sections(manifest, root="../../"):
    """The Circuits section of each map page, listing every circuit for the map with the counts read from it."""
    by_map = {}
    for item in sorted(manifest, key=lambda i: i["id"]):
        by_map.setdefault(item["map"], []).append(item)
    head = ("<thead><tr><th>Circuit</th><th>Products</th><th>Additions and subtractions</th>"
            "<th>Multiplications by a constant</th><th>Depth</th></tr></thead>")
    sections = {}
    for key, items in by_map.items():
        rows = "".join(f'<tr><td><a href="{root}circuits/{i["slug"]}/">{escape(i["name"])}</a></td>'
                       + "".join(f"<td>{i['counts'][k]}</td>" for k in ("products", "additions", "scalings", "depth"))
                       + "</tr>" for i in items)
        sections[key] = ('<section id="circuits"><h2>Circuits</h2><p>A circuit fixes every arithmetic operation of one '
                         'way to compute the map, and the counts below are read from its program.</p>'
                         f'<div class="table-scroll"><table class="data-table cg-compare">{head}<tbody>{rows}</tbody>'
                         '</table></div></section>')
    return sections
