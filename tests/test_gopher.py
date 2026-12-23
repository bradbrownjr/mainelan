import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from gopher.build import HOST, build, document
from ops import release


class GopherTests(unittest.TestCase):
    def test_client_wraps_paragraphs(self):
        paragraph = "One paragraph for any screen width. " * 5
        self.assertEqual(document(paragraph), paragraph.rstrip() + "\n")

    def test_menu_and_mirror(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            site = root / "gopher-template"
            build(site)
            template = root / "gopher-template.json"
            items = json.loads(template.read_text())["items"]
            targets = set()
            for line in (site / "gophermap").read_text("ascii").splitlines():
                if "\t" not in line:
                    continue
                label, path, host, port = line.split("\t")
                if label.startswith("i"):
                    self.assertEqual((path, host, port), ("", "null.host", "1"))
                    continue
                self.assertEqual((label[0], host, port), ("0", HOST, "70"))
                self.assertIn(line, items["1"])
                targets.add(path)
                text = (site / path[1:]).read_text("ascii")
                self.assertEqual(text, items["0" + path])
                self.assertNotIn("=> ", text)
            self.assertEqual(len(targets), 7)
            self.assertIn("more than 15 minutes old", items["0/status.txt"])
            self.assertIn("From MaineLAN we load our Gopher menu", items["0/status.txt"])
            self.assertIn("The Dog House", items["0/about.txt"])
            self.assertIn("I2P was our first decentralized network.", items["0/about.txt"])
            self.assertIn("  target_port = 4242", items["0/reticulum.txt"])
            self.assertIn(".b32.i2p/", items["0/i2p.txt"])
            with patch.multiple(release, I2P=root, GOPHER=site, RNS_DATA=root):
                release.refresh_gopher(["2026-12-01 01:02 UTC", "ok", "unknown"])
            live = json.loads((root / "gopher.json").read_text())["items"]
            self.assertEqual(live["0/status.txt"], (site / "status.txt").read_text())
            self.assertIn("01:02 UTC", live["0/status.txt"])
            self.assertNotIn("<span", live["0/status.txt"])
            self.assertIn("Awaiting first check", template.read_text())
