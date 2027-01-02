"""Publish the proof-graph viewer from committed Lean exports, without rebuilding Lean projects."""

import gzip
import hashlib
from html import escape
import importlib.util
import json
import subprocess
from urllib.parse import quote

import incremental

DRAWINGS = incremental.Store("proof-drawings")
WORDS = incremental.Store("proof-words")


def load_viewer(tool, revision):
    actual = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=tool, text=True).strip()
    if actual != revision:
        raise SystemExit(f"Check out proof-graph at {revision} before rendering the graphs")
    spec = importlib.util.spec_from_file_location("proof_viewer", tool / "viewer.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read_export(manifest, exporter):
    path = manifest.with_name("graph.json")
    graph = json.loads(path.read_bytes())
    if (graph["build"]["manifest_sha256"] != hashlib.sha256(manifest.read_bytes()).hexdigest()
            or graph["build"]["exporter_sha256"] != exporter):
        raise SystemExit(f"Stale proof graph export: {path}")
    return graph


def catalog_link(graph, entry, group, used_in):
    """Keep anchors and pinned Lean source links in HTML. The viewer expands the full entries."""
    label = escape(entry["display_name"])
    if entry["url"]:
        label = f'<a href="{escape(entry["url"])}">{label}</a>'
    return f'<div class="catalog-static" id="decl-{escape(entry["name"])}"><code>{label}</code></div>'


def payload(graph):
    keys = ("title", "nodes", "edges", "declarations", "lemmas")
    data = json.dumps({k: graph[k] for k in keys}, ensure_ascii=False, separators=(",", ":"))
    return gzip.compress(data.encode(), compresslevel=5, mtime=0)


def hosted(html, url):
    # Share the viewer assets across graphs and link the exact export on GitHub.
    return (html.replace('"assets/', '"../viewer/')
            .replace('<script src="../viewer/data.js"></script>', '')
            .replace('../viewer/app.js', '../../assets/proof-viewer.js')
            .replace('</head>', '<link rel="stylesheet" href="../../assets/proof-viewer.css"></head>')
            .replace('href="dependency_graph.json"', f'href="{url}"')
            .replace('<div class="brand">', '<a class="brand" href="../../">')
            .replace('</span></div><nav class="site-nav"', '</span></a><nav class="site-nav"'))


def publish(graphs, out, tool):
    pin = incremental.read_yaml(graphs / "proof-graph.yml")
    viewer = load_viewer(tool, pin["revision"])
    # This private viewer module is used only for the hosted build.
    viewer.catalog_card = catalog_link
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=graphs, text=True).strip()
    version = subprocess.check_output(["dot", "-V"], stderr=subprocess.STDOUT)
    folder = out / "graphs"
    incremental.copytree(viewer.ASSETS, folder / "viewer")
    for manifest in sorted((graphs / "graphs").glob("*/manifest.json")):
        slug = manifest.parent.name
        target = folder / slug
        if target.is_symlink():
            target.unlink()
        graph = read_export(manifest, pin["exporter_sha256"])
        dot = viewer.render_dot(graph)
        key = incremental.digest(version, dot)
        svg = DRAWINGS.get(key)
        if svg is None:
            svg = subprocess.check_output(["dot", "-Tsvg"], input=dot, text=True, timeout=120)
            DRAWINGS.put(key, svg)
        url = f"https://github.com/opentanuki/proof-graphs/blob/{revision}/graphs/{quote(slug)}/graph.json"
        key = incremental.digest(pin["revision"], graph["build"]["manifest_sha256"])
        words = WORDS.get(key)
        if words is None:
            words = viewer.statements_in_words(graph)
            WORDS.put(key, words)
        for node in graph["nodes"]:
            node["informal_html"] = words.get(node["id"])
        incremental.write(target / "index.html", hosted(viewer.graph_page(graph, svg), url))
        incremental.write(target / "statements.html", hosted(viewer.catalog_page(graph), url))
        incremental.write(target / "graph.bin", payload(graph))
        incremental.write(target / "dependency_graph.dot", dot)
        incremental.write(target / "dependency_graph.svg", svg)
