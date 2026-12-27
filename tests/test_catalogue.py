"""Check the shared catalogue order, membership and links."""

import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import build


class Catalogue(unittest.TestCase):
    def test_additions_follow_renames_and_ignore_edits(self):
        with TemporaryDirectory() as directory:
            db = Path(directory)

            def git(*args, day=1):
                stamp = f"2026-01-{day:02d}T12:00:00Z"
                subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.org", *args],
                               cwd=db, check=True, capture_output=True,
                               env=dict(os.environ, GIT_AUTHOR_DATE=stamp, GIT_COMMITTER_DATE=stamp))

            self.assertEqual(build.page_additions(db, []), {})
            git("init")
            (db / "objects").mkdir()
            (db / "maps").mkdir()
            obj = db / "objects/old.yml"
            obj.write_text("id: O99\n")
            git("add", ".")
            git("commit", "-m", "Object")
            (db / "maps/new.yml").write_text("id: M1\n")
            git("add", ".")
            git("commit", "-m", "Map", day=2)
            obj.write_text("id: O99\nname: Changed\n")
            git("commit", "-am", "Edit", day=3)
            git("mv", "objects/old.yml", "objects/new.yml")
            git("commit", "-m", "Rename", day=4)
            objects, maps = (build.records(db, k, with_paths=True) for k in ("object", "map"))
            model = dict(added=build.page_additions(db, objects + maps))
            self.assertEqual(build.added_date(model, "O99"), "2026-01-01")
            self.assertEqual(build.added_date(model, "M1"), "2026-01-02")

    def test_counts_recent_and_search_match(self):
        settings = dict(categories=[dict(title="Small", tags=["s"]), dict(title="Large", tags=["l"]),
                                    dict(title="Other", tags=["other"])],
                        map_types={"multiply": "Products", "convolve": "Products", "add": "Additions"})

        def record(key, **fields):
            return dict(id=key, slug=key.lower(), name=key, status="nothing-known", preview=False, **fields)

        objects = [record("O1", tags=["s"], symbol=""), record("O2", tags=["l"], symbol=""),
                   record("O3", tags=["l"], symbol=""), record("O4", tags=[], symbol="")]
        maps = [record("M1", type="add", object="O2", format=""),
                record("M2", type="multiply", object="O3", format="", related=["O3", "O2"]),
                record("M3", type="convolve", object="O3", format="")]
        model = dict(objects=objects, maps=maps, families=[], references=[], results=[],
                     added={"M1": 9, "O2": 8, "M2": 7, "O1": 6, "O3": 5, "M3": 4, "O4": 3})
        with patch.object(build.figures, "category_icon", return_value=""):
            html = build.catalogue_page(model, settings, False)
        self.assertEqual(re.findall(r'class="family-title">([^<]+)', html),
                         ["Large", "Other", "Small", "Products", "Additions"])
        self.assertNotIn("Recent results", html)
        recent = html.split('class="recent-list">')[1].split("</ul>")[0]
        index = json.loads(build.search_index(model, settings).split(" = ", 1)[1].split(";\n", 1)[0])
        self.assertEqual([e["id"] for e in index[:5]], ["M1", "O2", "M2", "O1", "O3"])
        self.assertEqual(["catalogue/" + path for path in re.findall(r'href="([^"]+)"', recent)],
                         [e["href"] for e in index[:5]])
        self.assertEqual([e["id"] for e in index if e.get("type") == "products"], ["M2", "M3"])
        self.assertEqual([e["id"] for e in index if "other" in e.get("families", [])], ["O4"])
        self.assertEqual(index[1]["detail"], "2 maps")
        self.assertIn('class="see-more" href="search/"', html)
        self.assertIn(build.SLOGAN, html)
        self.assertIn(build.SLOGAN, build.home_page())
        footer = build.search_page(False).split("<footer")[1]
        self.assertEqual(re.findall(r'href="([^"]+)"', footer),
                         ["../../about/", "../../resources/", "https://github.com/orgs/opentanuki/repositories"])
