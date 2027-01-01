"""Exercise the reference artifact contract without GitHub or database access."""
from io import BytesIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import leaders
import sync_benchmarks as sync


class Import(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.run = dict(head_repository={"full_name": sync.REPO}, event="push", head_branch="main",
                        head_sha="a"*40, path=".github/workflows/benchmarks.yml", status="completed",
                        run_number=19, run_attempt=1, id=199)
        both = dict(commit=self.run["head_sha"], map="product", scalar_agreement=True, seed=1)
        m = dict(id="I1", algorithm="A1", circuit="C1", map="M1", variants={"avx2": {"kernel": "K1"}},
                 input_dimensions=[4, 4], output_dimension=4)
        t = dict(**both, blocks=12, min_ms=10, processor="test", platform="test", output_sha256="abc",
                 results=[dict(implementation="direct", implementation_id="I1", kernel="K1", batch=4096,
                               median_ns=1.4, layout="rows", dtype="float64", backend="avx2")])
        s = dict(**both, digest="xyz", samples=512, implementations={"direct": dict(id="I1", backends=["avx2"],
                 kernels={"avx2": "K1"}, fused_multiply_add={"avx2": False})},
                 groups=[dict(dtype="float64", cases=4, methods={"direct": dict(relative=dict(count=4, max=0.4))})])
        self.data = dict(target=sync.TARGET, head=both["commit"], format=1, shard=0, population=1,
                         manifests={"direct": m}, timing=t, stability=s)
        self.downloads = 0
        self.extra = {}

    def request(self, path):
        if path.startswith("workflows/"):
            return json.dumps({"workflow_runs": [self.run]})
        if path.startswith("runs/"):
            return json.dumps({"artifacts": [dict(name="measure-results-linux-x86_64-0", id=4,
                                                  expired=False, size_in_bytes=300),
                                              dict(name="kernels-linux-x86_64-0-stability")]})
        self.assertEqual(path, "artifacts/4/zip")
        self.downloads += 1
        buf = BytesIO()
        with ZipFile(buf, "w") as z:
            z.writestr("website-0-product.json", json.dumps(self.data))
            for name, doc in self.extra.items():
                z.writestr(f"website-0-{name}.json", json.dumps(doc))
            z.writestr("../../bad.json", "invalid")
        return buf.getvalue()

    def test_publish_retry_and_replay(self):
        with patch.object(Path, "glob", side_effect=AssertionError("unexpected scan")):
            self.assertEqual(sync.sync(self.folder, self.request), ["M1/product"])
            self.assertEqual(sync.sync(self.folder, self.request), [])
            self.assertEqual(self.downloads, 1)
            self.run["run_attempt"] += 1
            self.data["timing"]["results"][0]["median_ns"] = 1.1
            self.assertEqual(sync.sync(self.folder, self.request), ["M1/product"])
        profile = leaders.load(self.folder / "M1" / "product")
        self.assertEqual(profile["leaders"], {"fastest":"C1", "most_accurate":"C1"})
        self.assertEqual(profile["circuits"]["C1"]["median_ns"], 1.1)

    def test_skip_pr_and_unfinished(self):
        for event, status in [("push", "in_progress"), ("pull_request", "completed")]:
            self.run.update(event=event, status=status)
            self.assertEqual(sync.sync(self.folder, self.request), [])
        self.assertEqual(self.downloads, 0)

    def test_bad_revision_and_smoke_do_not_advance_cursor(self):
        for field, value in [("commit", "b"*40), ("blocks", 2), ("scalar_agreement", False)]:
            with patch.dict(self.data["timing"], {field:value}), self.assertRaises(ValueError):
                sync.sync(self.folder, self.request)
            self.assertFalse((self.folder / "cursor.json").exists())
            self.assertFalse((self.folder / "M1").exists())

    def test_two_folders_of_one_map(self):
        """An instance or a restricted domain of a map is a second kernel folder with the same map ID."""
        doc = json.loads(json.dumps(self.data))
        doc["timing"]["map"] = doc["stability"]["map"] = "unit-product"
        m = doc["manifests"]["direct"]
        m.update(id="I2", circuit="C2", variants={"avx2": {"kernel": "K2"}})
        doc["timing"]["results"][0].update(implementation_id="I2", kernel="K2", median_ns=0.9)
        doc["stability"]["implementations"]["direct"].update(id="I2", kernels={"avx2": "K2"})
        self.extra["unit-product"] = doc
        self.assertEqual(sync.sync(self.folder, self.request), ["M1/product", "M1/unit-product"])
        self.assertEqual(leaders.load(self.folder / "M1" / "product")["leaders"]["fastest"], "C1")
        self.assertEqual(leaders.load(self.folder / "M1" / "unit-product")["leaders"]["fastest"], "C2")
