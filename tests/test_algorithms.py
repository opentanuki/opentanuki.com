"""Check both consumers of the same index, including a catalogue without measurements."""

import json
from pathlib import Path
import re
import subprocess
import sys
import unittest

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
        expected = {c["id"] for c, _ in circuits} | ({a["id"] for a in methods} - {c["algorithm"] for c, _ in circuits})
        self.assertCountEqual([r["id"] for r in data["rows"]], expected)
        articles = algorithms.sections(json.dumps(data))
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
        for key, report in snapshots.items():
            if report["direct"]:
                self.assertIn('data-record="' + report["direct"] + '"', articles[key].split("</article>")[0])
