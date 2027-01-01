"""Typeset and wrap the optional circuit-graph viewer pages in the catalogue layout."""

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
        for item in manifest:
            body = re.sub(r'<span class="cg-tex">(.*?)</span>', lambda m: math(unescape(m[1])),
                          (built / item["fragment"]).read_text(encoding="utf-8"))
            head = '<link rel="stylesheet" href="../../../assets/circuit.css">\n' + (built / item["head"]).read_text(encoding="utf-8")
            documents[f"catalogue/circuits/{item['slug']}/index.html"] = page(
                item["name"], reserve_panel(body) + DEFINITION, "algorithms", False, root="../../../", head=head)
            folder_out = out / "catalogue" / "circuits" / item["slug"]
            folder_out.mkdir(parents=True, exist_ok=True)
            incremental.copy(built / item["slug"] / item["file"], folder_out / item["file"])
        for name in ("circuit.css", "circuit.js"):
            incremental.copy(built / "assets" / name, out / "assets" / name)
    return documents
