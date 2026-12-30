"""Exercise the selector join on a small local v1 publication."""

from base64 import b64encode
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from test_algorithms import algorithms, directory_cards
import python_calls


class PythonCalls(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.api = Path(tmp.name)
        self.sha = "a" * 64
        self.binding = dict(id="I1", algorithm="A1", circuit="C1")
        self.bindings = {"C1": [self.binding]}
        profile = dict(instance="M1", basis=[], input_dimensions=[2, 2], output_dimension=2,
                       domain=None, conditions={})
        common = dict(map="M1", selection_id="b" * 64, revision=1)
        platform = dict(os="linux", architecture="x86_64", abi_version=3)
        types = dict(data_types=["float64"], layouts=["row-major"])
        artifact = dict(**platform, **types, sha256=self.sha)
        kernel = dict(id="K1", architecture="generic", backend="scalar", requires=[],
                      fused_multiply_add=False, artifacts=[artifact])
        impl = dict(**self.binding, **profile, **types, parameters={}, batched=True, kernels=[kernel])
        ids = dict(algorithm="A1", circuit="C1", implementation="I1", kernel="K1")
        entry = dict(profile=dict(**profile, dtype="float64", layout="row-major",
                                  metric="relative-l2", normalization="l2"),
                     ranking=[dict(**ids, backend="scalar", samples=10, score=0.0)])
        export = dict(**ids, map="M1", dtype="float64", layout="row-major", requires=[], symbol="ot_product")
        expires = "2099-01-01T00:00:00Z"
        self.files = {
            "manifest.signed.json": dict(expires=expires, revocations=dict(artifacts=[], keys=[])),
            "maps/M1/kernels.json": dict(**common, implementations=[impl]),
            "maps/M1/leaders.signed.json": dict(**common, expires=expires, stability={"p": entry}),
            f"artifacts/{self.sha}.json": dict(**platform, sha256=self.sha, format="so", exports=[export]),
        }

    def write(self, files):
        for path, doc in files.items():
            target = self.api / path
            target.parent.mkdir(parents=True, exist_ok=True)
            if path != "maps/M1/kernels.json":
                doc = dict(payload=b64encode(json.dumps(doc).encode()).decode(), signature="fixture")
            target.write_text(json.dumps(doc))

    def test_only_the_ranked_circuit_and_its_algorithm(self):
        self.write(self.files)
        enabled = python_calls.eligible(self.api, ["M1"], self.bindings)
        self.assertEqual(enabled, {("M1", "A1", "C1"): {"I1"}, ("M1", "A1", "A1"): {"I1"}})
        self.assertFalse(python_calls.eligible(self.api, ["M1"], {}))
        self.assertFalse(python_calls.eligible(self.api, ["M2"], self.bindings))

    def test_missing_or_incompatible_publication(self):
        self.assertFalse(python_calls.eligible(self.api, ["M1"], self.bindings))
        for change in ("stale", "expired", "unranked", "ambiguous", "revoked", "other-circuit",
                       "unbuilt", "specialized", "float32", "wrong-export"):
            with self.subTest(change=change):
                files = deepcopy(self.files)
                board = files["maps/M1/leaders.signed.json"]
                impl = files["maps/M1/kernels.json"]["implementations"][0]
                if change == "stale":
                    board["selection_id"] = "c" * 64
                elif change == "expired":
                    board["expires"] = "2001-01-01T00:00:00Z"
                elif change == "unranked":
                    board.pop("stability")
                elif change == "ambiguous":
                    board["stability"]["q"] = board["stability"]["p"]
                elif change == "revoked":
                    files["manifest.signed.json"]["revocations"]["artifacts"].append(self.sha)
                elif change == "other-circuit":
                    board["stability"]["p"]["ranking"][0]["circuit"] = "C2"
                elif change == "unbuilt":
                    impl["kernels"][0]["artifacts"] = []
                elif change == "specialized":
                    impl["parameters"] = {"n": 3}
                elif change == "float32":
                    impl["kernels"][0]["artifacts"][0]["data_types"] = ["float32"]
                else:
                    files[f"artifacts/{self.sha}.json"]["exports"][0]["implementation"] = "I2"
                self.write(files)
                self.assertFalse(python_calls.eligible(self.api, ["M1"], self.bindings))

    def test_algorithm_cards(self):
        self.write(self.files)
        mapping = dict(id="M1", name="Product", slug="product", definition={},
                       inputs=[dict(dimension=2)] * 2, output=dict(dimension=2))
        method = dict(id="A1", name="Formula", slug="formula", map="M1", definition=dict(type="formula"))
        other = dict(method, id="A2", slug="other")
        bindings = [self.binding, dict(id="I2", algorithm="A2", language="Python", bindings=["Python"])]
        data = algorithms.index(self.api, {}, [mapping], [], [method, other], [], bindings, {}, self.api)
        for html in ("".join(directory_cards(data)), algorithms.sections(json.dumps(data))["M1"]):
            self.assertEqual(html.count("ot.algorithm.get"), 1)
            self.assertIn('<i>algorithm</i>=<em>"A1"</em>)(x, y)', html)
            self.assertNotIn("proposed", html.lower())
