"""Exercise report import and comparison without a native build or database checkout."""

import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import measurements
from test_algorithms import directory_cards


class Measurements(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.timing = dict(map="transform", commit="local", scalar_agreement=True, processor="test",
                           platform="test", blocks=3, min_ms=1, output_sha256="test", results=[])
        group = dict(dtype="float32", cases=4, methods={})
        self.stability = dict(map="transform", commit="local", scalar_agreement=True, seed=1, samples=4,
                              digest="test", implementations={}, groups=[group])
        rows = []
        for i, (name, ns) in enumerate([("first", 2.754), ("second", 2.751), ("direct", 4.0)]):
            folder = self.root / "kernels" / "transform" / name
            folder.mkdir(parents=True)
            kernel, key, impl = f"K{i}", f"C{i}", f"I{i}"
            manifest = dict(map="M1", algorithm="A1", circuit=key, id=impl, variants={"scalar": dict(kernel=kernel)})
            (folder / "implementation.yml").write_text(json.dumps(manifest))
            self.stability["implementations"][name] = dict(id=impl, backends=["scalar"], kernels={"scalar": kernel},
                                                           fused_multiply_add={"scalar": False})
            group["methods"][name] = dict(relative={"count": 4, "max": 0.0})
            for batch, time in [(64, ns), (1, i + 1)]:
                self.timing["results"].append(dict(implementation=name, implementation_id=impl, kernel=kernel,
                                                   dtype="float32", backend="scalar", layout="rows",
                                                   batch=batch, median_ns=time))
            rows.append(dict(id=key, name=name, mapId="M1", algorithm="A1", path=f"catalogue/circuits/{name}/",
                             inputs=[3], output=2, ops=9, products=4, depth=5))
        self.data = dict(rows=rows, forms={"V": "V"}, maps={"M1": dict(name="Transform", inputForm="V",
                         outputForm="V", label="Transform", slug="transform")})

    def collect(self):
        return measurements.collect(self.root, "a" * 40, self.timing, self.stability, dtype="float32", backend="scalar")

    def test_import_and_order(self):
        report = self.collect()
        (self.root / "snapshot.json").write_text(json.dumps(report))
        found = measurements.load([dict(id="M1", slug="transform")], self.root)
        measurements.attach(self.data["rows"], self.data["maps"], found)
        cards = directory_cards(self.data)
        for key, card in zip(["C2", "C1", "C0"], cards, strict=True):
            self.assertIn(f'data-record="{key}"', card)
            self.assertIn(")(x)", card)
        self.assertIn("1.45×", cards[1])
        self.assertIn("3.00×", directory_cards(self.data, "1")[1])
        self.assertNotIn("vs. direct", directory_cards(self.data, "32")[0])

    def test_incomparable_dimensions(self):
        self.data["rows"][1]["output"] = 1
        measurements.attach(self.data["rows"], self.data["maps"], {"M1": self.collect()})
        self.assertNotIn("vs. direct", directory_cards(self.data)[1])

    def test_no_direct(self):
        report = self.collect()
        report["direct"] = None
        measurements.attach(self.data["rows"], self.data["maps"], {"M1": report})
        self.assertNotIn("vs. direct", "".join(directory_cards(self.data)))

    def test_mismatched_map_and_missing_batch(self):
        report = self.collect()
        self.data["rows"][0]["mapId"] = "M2"
        with self.assertRaises(ValueError):
            measurements.attach(self.data["rows"], self.data["maps"], {"M1": report})
        self.timing["results"].pop()
        self.assertEqual(self.collect()["other_batches_ns"], {})

    def test_invalid_reports(self):
        self.timing["results"][0]["median_ns"] = float("nan")
        with self.assertRaises(ValueError):
            self.collect()
        self.stability["map"] = "unrelated"
        with self.assertRaises(ValueError):
            self.collect()
