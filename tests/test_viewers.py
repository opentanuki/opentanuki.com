"""Release graph data, stable anchors and sharing of generated circuit highlights."""

import gzip
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import circuit_pages
import graph_pages
from check_links import Document
from layout import SITE_CSS


class ProofGraphs(unittest.TestCase):
    def test_export_and_payload(self):
        with TemporaryDirectory() as tmp:
            manifest = Path(tmp) / "manifest.json"
            manifest.write_text("{}")
            graph = dict(title="ℍ", nodes=[{"id": "real"}], edges=[], declarations={}, lemmas={})
            build = dict(manifest_sha256=hashlib.sha256(b"{}").hexdigest(), exporter_sha256="pin")
            manifest.with_name("graph.json").write_text(json.dumps(dict(graph, build=build)))
            export = graph_pages.read_export(manifest, "pin")
            self.assertEqual(json.loads(gzip.decompress(graph_pages.payload(export))), graph)
            with self.assertRaises(SystemExit):
                graph_pages.read_export(manifest, "wrong")
            manifest.write_text('{"nodes":[]}')
            with self.assertRaises(SystemExit):
                graph_pages.read_export(manifest, "pin")

    def test_shared_viewer_and_source(self):
        html = ('<head><link rel="stylesheet" href="assets/style.css"></head><a href="dependency_graph.json">JSON</a>'
                '<script src="assets/data.js"></script><script src="assets/app.js"></script>')
        page = Document(graph_pages.hosted(html, "https://example.com/graph.json"))
        self.assertEqual(page.links, {f"../../{SITE_CSS}", "../viewer/style.css", "../../assets/proof-viewer.css",
                                      "../../assets/proof-viewer.js", "https://example.com/graph.json"})
        entry = dict(name="A.b", display_name="A.b", url="https://example.com/Proof.lean#L2")
        card = Document(graph_pages.catalog_link({}, entry, "lemma", {}))
        self.assertIn("decl-A.b", card.anchors)
        self.assertIn(entry["url"], card.links)


    def test_proof_navigation(self):
        from layout import site_header
        for kind, path in (("graph", "index.html"), ("catalog", "statements.html")):
            html = (f'<body data-page="{kind}"><header class="site-header">Old</header>'
                    '<main><span><a href="dependency_graph.svg">SVG</a></span></main></body>')
            view = graph_pages.hosted(html, "export.json")
            self.assertIn(site_header(None, "../../"), view)
            self.assertEqual(view.count("dependency_graph.svg"), 1)
            self.assertIn(f'href="{path}" aria-current="page"', view)
            self.assertLess(view.index("JSON ↗"), view.index("Dependency graph"))
            self.assertLess(view.index("Dependency graph"), view.index("Statement catalogue"))


class CircuitStyles(unittest.TestCase):
    def test_share_only_matching_operations(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            items = []
            for name, line in (("a", 4), ("b", 4), ("c", 5)):
                head = (f"<style>\nbody:not(.cg-live):has(#n{line}:target,#L{line}:target) #L{line},\n"
                        f"body:not(.cg-live):has(#n-{name}:target) #L1 {{ color: red; }}\n</style>\n")
                (root / name).write_text(head)
                items.append({"head": name})
            a, b, c = circuit_pages.shared_styles(root, items, root)
            self.assertEqual(Document(a).links, Document(b).links)
            css, = (root / "assets/circuit-lines").glob("*.css")
            self.assertEqual(css.read_text(), "body:not(.cg-live):has(#n4:target,#L4:target) #L4 { color: red; }")
            self.assertIn("#n-a:target", a)
            self.assertNotIn("#n-b:target", a)
            self.assertIn("#n-b:target", b)
            self.assertEqual(c, (root / "c").read_text())

    def test_other_styles_are_preserved(self):
        for head in ("", "<style>\n.cg-node { fill: red; }\n</style>\n"):
            self.assertEqual(circuit_pages.split_styles(head), ("", head))
