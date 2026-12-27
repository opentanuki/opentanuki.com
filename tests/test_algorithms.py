"""Directory coverage, card data and links to the article and circuit pages."""

import json
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
DATABASE = ROOT.parent / "database"
sys.path.insert(0, str(ROOT / "tools"))
import algorithms
import quaternion_cards
import yaml


class Directory(unittest.TestCase):
    def test_standalone(self):
        mapping = dict(id="M1", name="Product", slug="product", definition={},
                       inputs=[dict(dimension=2), dict(dimension=2)], output=dict(dimension=2))
        algorithm = dict(id="A1", name="Formula", slug="formula", map="M1",
                         definition=dict(type="formula", description="Multiply the inputs."))
        documents = {}
        row, = algorithms.index(DATABASE, documents, [mapping], [], [algorithm], [], None)
        self.assertNotIn("ops", row)
        self.assertNotIn("times", row)
        self.assertEqual(row["inputs"], ["2", "2"])
        self.assertIn("Multiply the inputs.", documents[row["path"] + "index.html"])

    @unittest.skipUnless((DATABASE / "tools/circuits.py").exists(), "requires sibling database checkout")
    def test_quaternion_directory(self):
        def load(path):
            return yaml.safe_load(path.read_text(encoding="utf-8"))
        snapshot = json.loads(quaternion_cards.SNAPSHOT.read_text())
        paths = [DATABASE / "circuits" / ("quaternion-multiplication-" + r["slug"]) / "circuit.yml"
                 for r in snapshot["circuits"].values()]
        mapping = load(DATABASE / "maps/quaternion-multiplication/map.yml")
        obj = load(DATABASE / "objects/quaternions/object.yml")
        needed = {row["algorithm"] for row in snapshot["circuits"].values()}
        methods = []
        for path in (DATABASE / "algorithms").rglob("algorithm.yml"):
            match = re.search(r"^id: (A\d+)$", path.read_text(encoding="utf-8"), re.MULTILINE)
            if match and match[1] in needed:
                methods.append(load(path))
                needed.remove(methods[-1]["id"])
                if not needed:
                    break
        target = "catalogue/circuits/quaternion-multiplication-direct/index.html"
        docs = {target: "existing viewer"}
        rows = algorithms.index(DATABASE, docs, [mapping], [obj], methods,
                                [(load(p), p) for p in paths], snapshot)
        self.assertEqual(len(rows), len(paths))
        self.assertEqual(docs[target], "existing viewer")
        self.assertEqual({r["id"] for r in rows if r["ops"] == 28}, {"C000010", "C000008"})
        direct, = [r for r in rows if r["direct"]]
        for row in rows:
            self.assertIn(row["path"] + "index.html", docs)
            self.assertEqual(row["inputs"], [4, 4])
            self.assertIn("Hamilton product", row["terms"])
            for batch, ns in row["times"].items():
                self.assertIn(f'{direct["times"][batch] / ns:.2f}×', row["cards"][batch])
                self.assertIn(f'href="../{row["path"]}"', row["cards"][batch])
