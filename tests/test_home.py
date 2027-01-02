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
                     "graphs/quaternion-multiplication/#node-tensor-rank-real"):
            self.assertIn(name, doc.links)
        for path in doc.links:
            if path.startswith("assets/"):
                self.assertTrue((ROOT / path).is_file(), path)

    def test_proof_example(self):
        html = home.home_page()
        self.assertIn("Explore the mathematics", html)
        self.assertIn("over 10,000 results on 400+ objects and nearly 1,500 maps", html)
        graph = "graphs/quaternion-multiplication/"
        for path in ("#node-tensor-rank-real", "#node-tensor-rank-ordered",
                     "statements.html#decl-QuaternionComplexity.HasDecomposition.eight_le",
                     "statements.html#decl-QuaternionComplexity.hasDecomposition_eight"):
            self.assertIn(graph + path, Document(html).links)

    def test_copyable_example(self):
        markup = home.home_page().split("<code>")[1].split("</code>")[0]
        code = unescape(re.sub("<[^>]+>", "", markup))
        compile(code, "<home>", "exec")
        self.assertIn('map="quaternion-multiplication"', code)
        self.assertIn("multiply(i, j)", code)
