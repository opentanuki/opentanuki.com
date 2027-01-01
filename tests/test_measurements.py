"""Exercise report import and comparison without a native build or database checkout."""

import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import algorithms
import circuit_pages
import leaders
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
                             inputs=[3], output=2, ops=9, products=4, depth=5, additions=5, scalings=0, divisions=0))
        self.data = dict(rows=rows, forms={"V": "V"}, maps={"M1": dict(name="Transform", inputForm="V",
                         outputForm="V", label="Transform", slug="transform")})

    def collect(self, **options):
        return measurements.collect(self.root, "a" * 40, self.timing, self.stability, dtype="float32", backend="scalar", **options)

    def test_import_and_order(self):
        report = self.collect()
        leaders.save(self.root, report)
        found = measurements.load([dict(id="M1", slug="transform")], self.root)
        measurements.attach(self.data["rows"], self.data["maps"], found)
        cards = directory_cards(self.data)
        for key, card in zip(["C2", "C1", "C0"], cards, strict=True):
            self.assertIn(f'data-record="{key}"', card)
            self.assertNotIn("ot.algorithm.get", card)
        self.assertIn("1.45×", cards[1])
        self.assertIn("3.00×", directory_cards(self.data, "1")[1])
        self.assertNotIn("vs. direct", directory_cards(self.data, "32")[0])

    def test_incomparable_dimensions(self):
        self.data["rows"][1]["output"] = 1
        measurements.attach(self.data["rows"], self.data["maps"], {"M1/transform": self.collect()})
        self.assertNotIn("vs. direct", directory_cards(self.data)[1])

    def test_no_direct(self):
        report = self.collect()
        report["direct"] = None
        measurements.attach(self.data["rows"], self.data["maps"], {"M1/transform": report})
        self.assertNotIn("vs. direct", "".join(directory_cards(self.data)))

    def test_mismatched_map_and_missing_batch(self):
        report = self.collect()
        self.data["rows"][0]["mapId"] = "M2"
        with self.assertRaises(ValueError):
            measurements.attach(self.data["rows"], self.data["maps"], {"M1/transform": report})
        self.timing["results"].pop()
        self.assertEqual(self.collect()["other_batches_ns"], {})

    def test_invalid_reports(self):
        self.timing["results"][0]["median_ns"] = float("nan")
        with self.assertRaises(ValueError):
            self.collect()
        self.stability["map"] = "unrelated"
        with self.assertRaises(ValueError):
            self.collect()

    def test_submission_reads_only_incumbents(self):
        def submit(name, expected):
            with patch.object(Path, "glob", side_effect=AssertionError("unexpected scan")), \
                    patch.object(leaders, "read_json", wraps=leaders.read_json) as read:
                winners = leaders.save(self.root, self.collect(candidate=name))
                self.assertEqual([c.args[0].name for c in read.call_args_list], expected)
                return winners

        self.assertEqual(submit("direct", []), dict(fastest="C2", most_accurate="C2"))
        # Equal errors leave the original winner in place. Both metrics share one read.
        self.assertEqual(submit("first", ["profile.json", "C2.json"]), dict(fastest="C0", most_accurate="C2"))
        # The two times round to the same display value. Only the reference batch is required.
        self.timing["results"] = [r for r in self.timing["results"] if r["batch"] == 64]
        self.assertEqual(submit("second", ["profile.json", "C0.json", "C2.json"]),
                         dict(fastest="C1", most_accurate="C2"))
        data = leaders.load(self.root / "M1" / "transform")
        measurements.attach(self.data["rows"], self.data["maps"], {"M1/transform": data})
        self.assertEqual(self.data["rows"][1]["times"], {"64": 2.751})

    def test_both_badges_and_panel(self):
        report = self.collect(candidate="first")
        measurements.attach(self.data["rows"], self.data["maps"], {"M1/transform": report})
        cards = directory_cards(self.data)
        markup = circuit_pages.reserve_panel('<aside id="program"><h2>Program</h2></aside>')
        docs = {row["path"] + "index.html": markup for row in self.data["rows"]}
        section = algorithms.sections(json.dumps(self.data), docs)["M1"]
        panel = docs["catalogue/circuits/first/index.html"]
        for html in ("".join(cards), section, panel):
            self.assertEqual(html.count(">Fastest<"), 1)
            self.assertEqual(html.count(">Most accurate<"), 1)
        self.assertLess(panel.index("Fastest"), panel.index("<h2>Program"))
        self.assertNotIn("ot.algorithm.get", panel)
        self.assertNotIn("otk.apply", panel)
        self.data["rows"][0].update(python=True, native="I0")
        docs = {row["path"] + "index.html": markup for row in self.data["rows"]}
        algorithms.sections(json.dumps(self.data), docs)
        enabled = docs["catalogue/circuits/first/index.html"]
        self.assertIn("otk.apply", enabled)
        self.assertIn("kernels.git@" + "a" * 40, enabled)
        self.assertNotIn("undefined", panel)
        self.assertNotIn("Fastest", docs["catalogue/circuits/direct/index.html"])

    def test_accuracy_only_and_unknown_error(self):
        methods = self.stability["groups"][0]["methods"]
        methods["first"]["relative"]["count"] = 0
        self.assertEqual(leaders.save(self.root, self.collect(candidate="first")), dict(fastest="C0"))
        methods["second"]["relative"]["max"] = 0.01
        leaders.save(self.root, self.collect(candidate="second"))
        self.assertEqual(leaders.save(self.root, self.collect(candidate="direct")),
                         dict(fastest="C1", most_accurate="C2"))

    def test_incompatible_submission(self):
        leaders.save(self.root, self.collect(candidate="first"))
        folder = self.root / "M1" / "transform"
        original = (folder / "profile.json").read_bytes()
        self.stability["seed"] += 1
        with self.assertRaisesRegex(ValueError, "Incompatible"):
            leaders.save(self.root, self.collect(candidate="second"))
        self.assertFalse((folder / "C1.json").exists())
        self.assertEqual(original, (folder / "profile.json").read_bytes())

    def test_measured_standalone_algorithm(self):
        path = self.root / "kernels/transform/first/implementation.yml"
        manifest = json.loads(path.read_text())
        del manifest["circuit"]
        path.write_text(json.dumps(dict(manifest, input_dimensions=[3], output_dimension=2)))
        row = self.data["rows"][0]
        row.pop("ops")
        row.pop("products")
        row.update(id="A1", method="formula")
        report = self.collect(candidate="first")
        measurements.attach([row], self.data["maps"], {"M1/transform": report})
        card = next(c for c in directory_cards(self.data) if 'data-record="A1"' in c)
        self.assertIn("Fastest", card)
        self.assertIn("Most accurate", card)
        self.assertIn("2.75", card)
        self.assertNotIn("undefined", card)

    def test_regressing_winner_only_repairs_its_map(self):
        self.stability["groups"][0]["methods"]["second"]["relative"]["max"] = 0.04
        leaders.save(self.root, self.collect())
        self.timing["results"][2]["median_ns"] = 4.33
        with patch.object(Path, "glob", autospec=True, side_effect=Path.glob) as scan:
            winners = leaders.save(self.root, self.collect(candidate="second"))
            scan.assert_called_once_with(self.root / "M1" / "transform", "[CA]*.json")
        self.assertEqual(winners, dict(fastest="C0", most_accurate="C0"))
        self.stability["groups"][0]["methods"]["first"]["relative"]["count"] = 0
        self.timing["results"][0]["median_ns"] = 6.0
        self.assertEqual(leaders.save(self.root, self.collect(candidate="first")),
                         dict(fastest="C2", most_accurate="C2"))

    def test_incompatible_shards_switch_together(self):
        import sync_benchmarks as sync
        leaders.save(self.root, self.collect())
        self.timing["processor"] = "another machine"
        for k, name in enumerate(("direct", "first", "second")):
            changed = sync.apply(self.root, self.collect(candidate=name), 3, [21, 1, k])
            self.assertEqual(changed, k == 2)
            state = leaders.load(self.root / "M1" / "transform")
            self.assertEqual(state["processor"], "test" if k < 2 else "another machine")
            self.assertEqual(len(state["circuits"]), 3)
        self.assertFalse(sync.apply(self.root, self.collect(candidate="first"), 3, [19, 2, 0]))

    def unit_folder(self):
        """A second kernel folder of the same map: one circuit that assumes a restricted input domain."""
        folder = self.root / "kernels" / "unit-transform" / "short"
        folder.mkdir(parents=True)
        manifest = dict(map="M1", algorithm="A1", circuit="C3", id="I3", variants={"scalar": dict(kernel="K3")})
        (folder / "implementation.yml").write_text(json.dumps(manifest))
        timing = dict(self.timing, map="unit-transform", results=[
            dict(implementation="short", implementation_id="I3", kernel="K3", dtype="float32", backend="scalar",
                 layout="rows", batch=batch, median_ns=time) for batch, time in [(64, 1.9), (1, 3.0)]])
        group = dict(dtype="float32", cases=4, methods={"short": dict(relative={"count": 4, "max": 0.0})})
        stability = dict(self.stability, map="unit-transform", groups=[group], implementations={"short": dict(
            id="I3", backends=["scalar"], kernels={"scalar": "K3"}, fused_multiply_add={"scalar": False})})
        self.data["rows"].append(dict(id="C3", name="short", mapId="M1", algorithm="A1", path="catalogue/circuits/short/",
                                      inputs=[3], output=2, ops=7, products=3, depth=4, additions=4, scalings=0,
                                      divisions=0, domain="The input has norm one."))
        return measurements.collect(self.root, "a" * 40, timing, stability, dtype="float32", backend="scalar")

    def test_folders_of_one_map_keep_separate_leaders(self):
        leaders.save(self.root, self.collect())
        leaders.save(self.root, self.unit_folder())
        found = measurements.load([dict(id="M1", slug="transform")], self.root)
        self.assertEqual(sorted(found), ["M1/transform", "M1/unit-transform"])
        sources = {f"I{i}": f"kernels/transform/{name}" for i, name in enumerate(["first", "second", "direct"])}
        measurements.attach(self.data["rows"], self.data["maps"], found, dict(sources, I3="kernels/unit-transform/short"))
        benchmarks = self.data["maps"]["M1"]["benchmarks"]
        self.assertEqual(benchmarks["M1/unit-transform"]["leaders"], dict(fastest="C3", most_accurate="C3"))
        self.assertEqual(benchmarks["M1/unit-transform"]["domain"], "The input has norm one.")
        self.assertNotIn("domain", benchmarks["M1/transform"])
        cards = "".join(directory_cards(self.data))
        self.assertEqual(cards.count(">Fastest<"), 2)
        self.assertIn("restricted domain", cards)
        # a restricted folder without a direct circuit shows no speedup, even beside the map's direct circuit
        short = next(c for c in directory_cards(self.data) if 'data-record="C3"' in c)
        self.assertNotIn("vs. direct", short)

    def test_instances_keep_only_their_profiles(self):
        leaders.save(self.root, self.collect())
        leaders.save(self.root, self.unit_folder())
        measurements.attach(self.data["rows"], self.data["maps"], measurements.load([dict(id="M1")], self.root))
        self.data["maps"]["M1~unit"] = dict(self.data["maps"]["M1"], name="Transform, unit", slug="transform-unit")
        self.data["rows"][-1]["mapId"] = "M1~unit"
        measurements.keep_used_benchmarks(self.data["rows"], self.data["maps"])
        self.assertEqual(list(self.data["maps"]["M1"]["benchmarks"]), ["M1/transform"])
        self.assertEqual(list(self.data["maps"]["M1~unit"]["benchmarks"]), ["M1/unit-transform"])

    def test_profile_from_another_folder(self):
        report = self.collect()
        with self.assertRaisesRegex(ValueError, "catalogue mismatch"):
            measurements.attach(self.data["rows"], self.data["maps"], {"M1/transform": report},
                                {f"I{i}": "kernels/unit-transform/short" for i in range(3)})

    def test_whole_map_layout_is_rejected(self):
        (self.root / "M1").mkdir()
        (self.root / "M1" / "profile.json").write_text("{}")
        with self.assertRaisesRegex(ValueError, "kernel folder"):
            measurements.load([dict(id="M1")], self.root)
