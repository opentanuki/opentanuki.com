"""Landing page regressions without the catalogue or the Python extension."""
from hashlib import sha256
from html import unescape
from pathlib import Path
import re
import sys
import unittest
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import home
from check_links import Document


class Home(unittest.TestCase):
    def test_links_and_assets(self):
        doc = Document(home.home_page())
        for name in ("catalogue/", "algorithms/", "about/", "catalogue/maps/quaternion-multiplication/",
                     "graphs/split-octonion-rank-char2/#node-rank-19"):
            self.assertIn(name, doc.links)
        for path in doc.links:
            if path.startswith("assets/"):
                self.assertTrue((ROOT / urlsplit(path).path).is_file(), path)
        for path in ("assets/site.css", "assets/home/home.css"):
            version = sha256((ROOT / path).read_bytes()).hexdigest()[:12]
            self.assertIn(f"{path}?v={version}", doc.links)

    def test_proof_example(self):
        html = home.home_page()
        self.assertIn("Follow the proofs", html)
        self.assertIn("over 10,000 results on 400+ objects and nearly 1,500 maps", html)
        graph = "graphs/split-octonion-rank-char2/#node-"
        for node in ("rank-19", "no-eighteen", "algebraic-closure-reduction",
                     "six-wise-independent", "rank-le-19"):
            self.assertIn(graph + node, Document(html).links)

    def test_home_sections(self):
        html = home.home_page()
        self.assertEqual(re.findall(r'<h2[^>]*>(.*?)</h2>', html), [
            "Follow the proofs", "Explore new results", "Trace the circuits", "Put it to work",
            "Contribute your result", "Open is our first name"])
        for link in ("catalogue/circuits/quaternion-multiplication-8-products/", "assets/home/flower.webp",
                     "manifesto/", "https://algebraity.moe/contact"):
            self.assertIn(link, Document(html).links)

    def test_feature_links_and_illustrations(self):
        html = home.home_page()
        self.assertEqual(re.findall(r'class="home-link" href="([^"]+)">([^<]+) <span', html)[:3], [
            ("catalogue/", "Explore the database"),
            ("results/", "Browse all results"),
            ("algorithms/", "Examine the circuits"),
        ])
        results = html.split('id="results-title">')[1].split("</section>")[0]
        self.assertEqual(results.count("<li>"), 4)
        self.assertEqual(results.count("<svg "), 4)
        self.assertEqual(re.findall(r'href="results/([^"]+)/" aria-label="[^"]+"', results), [
            "periodic-table", "tensor-nonadditivity", "matrix-multiplication-3x3-tensor-rank",
            "cayley-dickson-multiplication",
        ])
        self.assertIn('<hr class="home-divider">', html.split('id="python-title">')[1].split('id="contribute-title">')[0])
        open_section = html.split('id="open-title">')[1]
        self.assertIn('src="assets/opentanuki.png"', open_section)
        self.assertNotIn('home-portrait', open_section)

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
