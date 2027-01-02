"""The Pages homepage path runs without a database, dependency checkout or build cache."""

from datetime import datetime, timezone
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import pages_plan
import home


class Pages(unittest.TestCase):
    def test_home_overlay(self):
        with TemporaryDirectory() as tmp:
            out = Path(tmp) / "public"
            (out / "catalogue").mkdir(parents=True)
            (out / "assets").mkdir()
            (out / "index.html").write_text("old homepage")
            files = [out / "catalogue/index.html", out / "assets/search-index.js",
                     out / "assets/algorithms-index.js", out / "assets/circuit.js"]
            for path in files:
                path.write_bytes(b"previous release")
            stamps = [p.stat().st_mtime_ns for p in files]
            subprocess.run([sys.executable, "-S", ROOT / "tools/home.py", out], cwd=tmp, check=True)
            self.assertIn('href="catalogue/"', (out / "index.html").read_text())
            self.assertIn('name="description"', (out / "index.html").read_text())
            self.assertTrue((out / "assets/site.css").is_file())
            self.assertIn('href="../manifesto/"', (out / "about/index.html").read_text())
            self.assertIn("Page not found", (out / "404.html").read_text())
            self.assertEqual([p.stat().st_mtime_ns for p in files], stamps)
            for path in files:
                self.assertEqual(path.read_bytes(), b"previous release")

    def test_custom_domain_error_page(self):
        with patch.dict("os.environ", {"GITHUB_ACTIONS": "true"}, clear=True):
            page = home.landing_pages()["404.html"]
            self.assertIn('href="/assets/site.css?v=', page)
            self.assertNotIn("opentanuki.github.io", page)

    def test_inputs(self):
        with TemporaryDirectory() as tmp:
            repo = Path(tmp)
            subprocess.run(["git", "init", "-q", tmp], check=True)
            original = subprocess.check_output
            def stage(path, text):
                f = repo / path
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_text(text)
                subprocess.run(["git", "add", path], cwd=tmp, check=True)
                with patch.object(pages_plan.subprocess, "check_output",
                                  side_effect=lambda cmd: original(cmd, cwd=tmp)):
                    return pages_plan.catalogue_key()
            key = stage("tools/build.py", "base")
            self.assertEqual(stage("tools/home.py", "v1"), key)
            self.assertEqual(stage("tools/home.py", "v2"), key)
            self.assertEqual(stage("assets/home/image.svg", "image"), key)
            self.assertEqual(stage("assets/site.css", "styles"), key)
            self.assertNotEqual(stage("manifesto.md", "essay"), key)
            shared = stage("tools/layout.py", "shared")
            self.assertNotEqual(shared, key)
            self.assertNotEqual(stage("content/maps/test.yml", "record"), shared)

    def test_reuse_refresh_and_recovery(self):
        def refs():
            return {"database": "rev1"}
        def unavailable():
            self.fail("Homepage push attempted a dependency lookup")
        plan = pages_plan.plan
        first = plan("push", "key", None, "a", refs)
        self.assertEqual(first["mode"], "build")
        prior = dict(name=first["artifact"], workflow_run=dict(id=123, head_sha="a"),
                     created_at=datetime.now(timezone.utc).isoformat())
        self.assertEqual(plan("push", "key", prior, "b", unavailable),
                         dict(mode="home", artifact=first["artifact"], run=123))
        self.assertEqual(plan("schedule", "key", prior, "a", refs)["mode"], "skip")
        self.assertEqual(plan("schedule", "key", prior, "a", lambda: {"database": "rev2"})["mode"], "build")
        self.assertEqual(plan("push", "changed", prior, "b", refs)["mode"], "build")
        self.assertEqual(plan("workflow_dispatch", "key", prior, "a", refs)["mode"], "build")

    def test_only_successful_pages_archives_are_reused(self):
        def artifact(run_id, branch="main"):
            return dict(expired=False, name="pages-abc-def",
                        workflow_run=dict(id=run_id, head_branch=branch, head_repository_id=42))
        def api(path):
            if path.startswith("artifacts?"):
                return {"artifacts": [artifact(5, "other"), artifact(4), artifact(3), artifact(2)]}
            return dict(path=".github/workflows/" + ("tests.yml" if path == "runs/4" else "pages.yml"),
                        conclusion="failure" if path == "runs/3" else "success", event="push")
        with patch.dict("os.environ", GITHUB_REPOSITORY_ID="42"), patch.object(pages_plan, "api", api):
            self.assertEqual(pages_plan.previous(), artifact(2))
