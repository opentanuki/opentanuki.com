"""Checks for the quaternion article, its comparison baseline and circuit links."""

import json
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
DATABASE = ROOT.parent / "database"
sys.path.insert(0, str(ROOT / "tools"))
import quaternion_cards as cards


class QuaternionCards(unittest.TestCase):
    def test_order_pins_direct_and_uses_unrounded_times(self):
        sample = {"circuits": {
            "A": {"slug": "slower", "median_ns": 2.754},
            "B": {"slug": "direct", "median_ns": 4},
            "C": {"slug": "faster", "median_ns": 2.751},
        }}
        self.assertEqual(cards.ordered(sample), ["B", "C", "A"])

    def test_snapshot(self):
        data = json.loads(cards.SNAPSHOT.read_text())
        self.assertEqual(data["profile"], cards.PROFILE)
        rows = data["circuits"]
        self.assertEqual(rows[cards.ordered(data)[0]]["slug"], "direct")
        for row in rows.values():
            self.assertGreater(row["median_ns"], 0)
            self.assertGreaterEqual(row["max_relative"], 0)

    @unittest.skipUnless((DATABASE / "tools/circuits.py").exists(), "requires sibling database checkout")
    def test_article_and_program_links(self):
        data = json.loads(cards.SNAPSHOT.read_text())
        documents = {}
        html = cards.section(DATABASE, documents, [], data)
        self.assertIn('>Algorithms and circuits</h2><article', html)
        self.assertNotIn("<select", html)
        rows = data["circuits"]
        keys = cards.ordered(data)
        blocks = html.split('<article class="qc-card ')[1:]
        self.assertEqual(len(blocks), len(keys))
        baseline = rows[keys[0]]["median_ns"]
        for key, block in zip(keys, blocks):
            row = rows[key]
            slug = f'{cards.MAP}-{row["slug"]}'
            self.assertIn(f'catalogue/circuits/{slug}/index.html', documents)
            self.assertIn(f'href="../../circuits/{slug}/"', block)
            self.assertIn(f'{baseline / row["median_ns"]:.2f}×', block)
            self.assertIn(f'z = ot.algorithm.get(circuit="{key}")(x, y)', re.sub("<[^>]*>", "", block))
            self.assertIn("Max error", block)
