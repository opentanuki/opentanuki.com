"""Check both consumers of the same index, including a catalogue without measurements."""

import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
DATABASE = ROOT.parent / "database"
sys.path.insert(0, str(ROOT / "tools"))
import algorithms
import build
import measurements


def directory_cards(data, batch=None):
    script = """
        const {data, batch} = JSON.parse(require('node:fs').readFileSync(0, 'utf8'));
        const {card, byMap} = require('./assets/algorithm-cards.js').create(data, batch);
        process.stdout.write(JSON.stringify(data.rows.sort(byMap).map(row => card(row, '../'))));
    """
    return json.loads(subprocess.check_output(["node", "-e", script], cwd=ROOT, text=True,
                                              input=json.dumps(dict(data=data, batch=batch))))


class Directory(unittest.TestCase):
    def test_release_draws_active_circuits_without_measurements(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "circuit_graph.py").touch()
            (root / "circuits").mkdir()
            (root / "circuits/active.yml").write_text("id: C1\n")
            (root / "circuits/old.yml").write_text("id: C2\nlifecycle: {status: deprecated}\n")
            with patch.object(build, "ROOT", root), patch.object(measurements, "load", return_value={}), \
                    patch.object(build.circuit_pages, "build", return_value={}) as draw, \
                    patch.object(algorithms, "publish"), patch.object(build.results, "publish"):
                build.write_record_pages(root, {}, root, {}, root, [], [], [], {}, set(),
                                         release=True, circuit_tool=root)
            draw.assert_called_once()
            self.assertEqual(draw.call_args.args[-1], ["C1"])

    def test_display_equations_with_intervening_prose(self):
        math = algorithms.pages.MathML()
        text = "Set $$X=AD.$$ For quaternions $a,b,c$ use the lists $$L=(a_3,a_2).$$ $$M=(b_1,b_0).$$"
        record = dict(nonvanishing=dict(description="The denominator must be nonzero."))
        html = algorithms.definition_html(dict(id="A1", definition=dict(description=text)), record, math)
        self.assertEqual([(f["tex"], f["display"]) for f in math.formulas],
                         [("X=AD.", True), ("a,b,c", False), ("L=(a_3,a_2).", True), ("M=(b_1,b_0).", True)])
        self.assertIn("<p>For quaternions ", html)
        self.assertIn("The denominator must be nonzero.", html)
        self.assertEqual(html.count('class="display"'), 3)

    def test_standalone(self):
        mapping = dict(id="M1", name="Product", slug="product", definition={},
                       inputs=[dict(dimension=2), dict(dimension=3)], output=dict(dimension=5))
        algorithm = dict(id="A1", name="Formula <example>", slug="formula", map="M1",
                         definition=dict(type="formula", description="Multiply the inputs."))
        documents = {}
        data = algorithms.index(DATABASE, documents, [mapping], [], [algorithm], [], [], {})
        row, = data["rows"]
        self.assertNotIn("ops", row)
        self.assertNotIn("times", row)
        self.assertIn("Multiply the inputs.", documents[row["path"] + "index.html"])
        card, = directory_cards(data)
        self.assertIn("Formula &lt;example&gt;", card)
        self.assertIn("(…, 2) × (…, 3)", card)
        self.assertIn("(…, 5)", card)
        self.assertIn("Algorithm A1", card)
        self.assertIn('href="../catalogue/maps/product/"', card)
        self.assertEqual(card.count('href="../catalogue/maps/product/#definitions"'), 2)
        self.assertIn(card.replace("../catalogue/", "../../../catalogue/"), algorithms.sections(json.dumps(data))["M1"])

        # An instance has its own circuit cards, while its definitions live on the family page.
        data["maps"]["M1"]["definitionSlug"] = "general-product"
        card, = directory_cards(data)
        self.assertEqual(card.count('href="../catalogue/maps/general-product/#definitions"'), 2)
        self.assertIn('href="../catalogue/maps/product/"', card)

    def test_no_empty_sections(self):
        self.assertEqual(algorithms.sections(json.dumps(dict(maps={}, rows=[], forms={}))), {})

    @unittest.skipUnless((DATABASE / "tools/circuits.py").exists(), "requires sibling database checkout")
    def test_database_cards(self):
        def records(kind):
            return build.records(DATABASE, kind, with_paths=kind == "circuit")

        maps, circuits, methods = records("map"), records("circuit"), records("algorithm")
        snapshots = measurements.load(maps)
        docs = {}
        data = algorithms.index(DATABASE, docs, maps, records("object"), methods, circuits,
                                records("implementation"), snapshots)
        by_map, by_algorithm = {m["id"]: m for m in maps}, {a["id"]: a for a in methods}
        # a member map is one whose relationship binds the free parameters of a family map to fixed values
        members = {}
        for mapping in maps:
            for rel in mapping.get("relationships") or []:
                family = by_map.get(rel.get("map"))
                if family:
                    free = algorithms.family_parameters(family)
                    values = {k: v for k, v in (rel.get("bindings") or {}).items() if k in free}
                    if values and all(isinstance(v, (int, str)) for v in values.values()):
                        members[family["id"], json.dumps(values, sort_keys=True)] = mapping["id"]

        def member(record, algorithm):
            """The member map whose own page shows this circuit or algorithm, or None."""
            family = by_map[algorithm["map"]]
            free = algorithms.family_parameters(family)
            fixed = {**algorithms.fixed_values(algorithm), **algorithms.fixed_values(record)}
            values = {k: algorithms.plain(v) for k, v in fixed.items() if k in free and v is not None}
            return members.get((family["id"], json.dumps(values, sort_keys=True))) if values else None

        # every circuit gets a card, and so does every algorithm without a circuit and every general algorithm
        # of a family map, which fixes none of the family's parameters
        covered = {c["algorithm"] for c, _ in circuits}
        candidates = [(c, by_algorithm[c["algorithm"]]) for c, _ in circuits]
        for method in methods:
            free = algorithms.family_parameters(by_map[method["map"]])
            general = bool(free) and not any(k in free for k in algorithms.fixed_values(method))
            if method["id"] not in covered or general:
                candidates.append((method, method))
        # a card for a member with a map of its own is dropped, and the family links to that member's page instead
        hidden = {r["id"]: (a["map"], member(r, a)) for r, a in candidates if member(r, a)}
        expected = [r["id"] for r, _ in candidates if r["id"] not in hidden]
        self.assertCountEqual([r["id"] for r in data["rows"]], expected)
        listed = {k: {slug for _, slug in entries} for k, entries in data["instances"]["listed"].items()}
        for family, member_id in hidden.values():
            self.assertIn(by_map[member_id]["slug"], listed.get(family, set()))
        articles = algorithms.sections(json.dumps(data), docs)
        for circuit, _ in circuits:
            path = f"catalogue/circuits/{circuit['slug']}/index.html"
            self.assertEqual(docs[path].count('id="performance"'), 1, path)
        rendered = directory_cards(data)
        by_id = {re.search('data-record="([^"]+)"', card)[1]: card for card in rendered}
        for row in data["rows"]:
            self.assertIn(row["path"] + "index.html", docs)
            mapping = data["maps"][row["mapId"]]
            if mapping["objectSlug"]:
                self.assertIn(f'href="../catalogue/objects/{mapping["objectSlug"]}/"', by_id[row["id"]])
            html = articles[row["mapId"]]
            self.assertNotIn("<select", html)
            self.assertIn(by_id[row["id"]].replace("../catalogue/", "../../../catalogue/"), html)
        # a profile's direct circuit leads the page its row moved to, the map's own or an instance's, unless the
        # circuit belongs to a member with a page of its own; a page can hold profiles of several kernel folders
        rows = {r["id"]: r for r in data["rows"]}
        for key, report in snapshots.items():
            if not report["direct"]:
                continue
            row = rows.get(report["direct"])
            if row is None:
                self.assertIn(report["direct"], hidden)
                continue
            self.assertIn(key, data["maps"][row["mapId"]]["benchmarks"])
            directs = {snapshots[p]["direct"] for p in data["maps"][row["mapId"]]["benchmarks"]}
            self.assertIn(re.search('data-record="([^"]+)"', articles[row["mapId"]])[1], directs)
