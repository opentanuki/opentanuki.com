"""The project pages ship as plain HTML, including citations and formulas."""

from pathlib import Path
import re
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import home
from check_links import Document
from layout import SITE_CSS


class ProjectPages(unittest.TestCase):
    def test_about(self):
        html = home.about_page()
        self.assertIn('href="../manifesto/"', html)
        self.assertIn('href="https://algebraity.com"', html)
        self.assertIn('href="https://github.com/orgs/opentanuki/repositories"', html)
        self.assertGreater(html.count("<details>"), 1)
        self.assertEqual(html.count("<details>"), html.count("<summary>"))

    def test_manifesto(self):
        html = subprocess.check_output(["node", str(ROOT / "tools/manifesto.cjs")], encoding="utf-8")
        document = Document(html)
        self.assertIn("Cayley–Dickson", html)
        self.assertIn("community—and the world", html)
        self.assertNotIn("Cayley--Dickson", html)
        self.assertNotIn("$", html)
        self.assertIn('display="block"', html)
        self.assertIn('<a href="https://github.com/opentanuki/opentanuki"><code>opentanuki</code></a>', html)
        for link in document.links:
            if link.startswith("#"):
                self.assertIn(link[1:], document.anchors)
        self.assertEqual(len(re.findall(r'id="ref-\d+"', html)), 25)

    def test_not_found_from_nested_paths(self):
        for base in ("/", "https://opentanuki.github.io/opentanuki.com/"):
            html = home.not_found_page(base)
            self.assertIn(f'action="{base}catalogue/search/"', html)
            self.assertIn(f'href="{base}{SITE_CSS}"', html)
            self.assertIn(f'href="{base}catalogue/"', html)
            self.assertIn(f'src="{base}assets/opentanuki.png"', html)
