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
    def test_family_icons_follow_the_object_and_its_maps(self):
        settings = build.read_yaml(build.ROOT / "site.yml")

        def record(key, **fields):
            return dict(id=key, slug=key.lower(), name=key, status="nothing-known", preview=False, **fields)

        # Groups is larger, and the generic tag comes first on O1. The specific category still wins.
        objects = [record("O1", structure="group", tags=["group", "simple-group"]),
                   record("O2", structure="group", tags=["group"]),
                   record("O3", structure="algebra", tags=["group-algebra"])]
        maps = [record("M1", object="O1", type="multiplication"),
                record("M2", object="O3", type="convolution"),
                record("M3", object="O2", type="multiplication")]
        family = record("F1", tags=["group", "simple-group"], classes=0, listed=False)
        model = dict(objects=objects, maps=maps, families=[family], references=[], results=[],
                     algebra_owner={"O3": "O1"})
        source = build.search_index(model, settings)
        entries = json.loads(source.split(" = ", 1)[1].split(";\n", 1)[0])
        icons = {e["id"]: e["icon"] for e in entries}
        for key in ("O1", "O3", "M1", "M2", "F1"):
            self.assertEqual(icons[key], "finite-simple-groups")
        for key in ("O2", "M3"):
            self.assertEqual(icons[key], "groups")
        self.assertNotIn("<svg", source)
        html = build.search_page(False, settings)
        self.assertEqual(html.count('id="family-finite-simple-groups"'), 1)
        self.assertIn(build.figures.category_icon(settings["categories"][0]), html)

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
        self.assertIn("Browse the objects and maps indexed in the Open TANUKI database and learn about "
                      "their computational complexity.", html.split("</form>")[0])
        self.assertIn(build.SLOGAN, build.home_page().split("</main>")[0])
        footer = build.search_page(False, settings).split("<footer")[1]
        self.assertIn(build.SLOGAN, footer)
        self.assertIn("Content CC BY 4.0 · code MIT", footer)
        self.assertEqual(re.findall(r'href="([^"]+)"', footer),
                         ["../../catalogue/", "../../resources/", "../../about/",
                          "https://github.com/orgs/opentanuki/repositories"])
