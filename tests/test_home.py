"""Landing page regressions without the catalogue or the Python extension."""
from html import unescape
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import home
from check_links import Document


class Home(unittest.TestCase):
    def test_links_and_assets(self):
        doc = Document(home.home_page())
        for name in ("catalogue/", "algorithms/", "about/", "catalogue/maps/quaternion-multiplication/",
                     "catalogue/circuits/quaternion-multiplication-8-products/"):
            self.assertIn(name, doc.links)
        for path in doc.links:
            if path.startswith("assets/"):
                self.assertTrue((ROOT / path).is_file(), path)

    def test_coordinate_formulas(self):
        html = home.home_page()
        self.assertEqual(html.count('name="coordinate"'), 4)
        self.assertEqual(html.count('class="multiply"'), 16)
        self.assertEqual(re.findall(r'class="coordinate-formula">([^<]+)', html), [
            "z₀ = x₀y₀ − x₁y₁ − x₂y₂ − x₃y₃",
            "z₁ = x₀y₁ + x₁y₀ + x₂y₃ − x₃y₂",
            "z₂ = x₀y₂ − x₁y₃ + x₂y₀ + x₃y₁",
            "z₃ = x₀y₃ + x₁y₂ − x₂y₁ + x₃y₀",
        ])

    def test_copyable_example(self):
        markup = home.home_page().split("<code>")[1].split("</code>")[0]
        code = unescape(re.sub("<[^>]+>", "", markup))
        compile(code, "<home>", "exec")
        self.assertIn('map="quaternion-multiplication"', code)
        self.assertIn("multiply(i, j)", code)
