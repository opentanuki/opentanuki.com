"""Checks for the static Resources directory."""

from pathlib import Path
import sys
import unittest
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import resources


class Resources(unittest.TestCase):
    def test_cards(self):
        html = resources.resources_page()
        body = html.split('<main id="main">', 1)[1].split("</main>", 1)[0]
        cards = ET.fromstring(f"<main>{body}</main>").findall("ul/li/a")
        self.assertEqual([card.findtext("div/h2") for card in cards], [
            "Contributing", "Documentation", "Verification", "Source code", "Licensing and attribution"])
        self.assertEqual(len({card.get("href") for card in cards}), 5)
        self.assertEqual(len({ET.tostring(card.find("svg")) for card in cards}), 5)
        for card in cards:
            target = urlsplit(card.get("href"))
            self.assertEqual((target.scheme, target.netloc), ("https", "github.com"))
            self.assertTrue(target.path.startswith("/opentanuki/") or target.path == "/orgs/opentanuki/repositories")
            self.assertTrue(card.findtext("div/p"))
            self.assertEqual(card.find("svg").get("aria-hidden"), "true")
