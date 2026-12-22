import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from gopher.build import HOST, build
from ops import release


class GopherTests(unittest.TestCase):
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
                self.assertEqual((label[0], host, port), ("0", HOST, "70"))
                self.assertIn(line, items["1"])
                targets.add(path)
                text = (site / path[1:]).read_text("ascii")
                self.assertEqual(text, items["0" + path])
                self.assertLessEqual(max(map(len, text.splitlines())), 70)
                self.assertNotIn("=> ", text)
            self.assertEqual(len(targets), 6)
            self.assertIn("  target_port = 4242", items["0/reticulum.txt"])
            self.assertIn(".b32.i2p/", items["0/i2p.txt"])
            with patch.multiple(release, I2P=root, GOPHER=site, RNS_DATA=root):
                release.refresh_gopher(["2026-12-01 01:02 UTC", "ok", "unknown"])
            live = json.loads((root / "gopher.json").read_text())["items"]
            self.assertEqual(live["0/status.txt"], (site / "status.txt").read_text())
            self.assertIn("01:02 UTC", live["0/status.txt"])
            self.assertNotIn("<span", live["0/status.txt"])
            self.assertIn("Awaiting first check", template.read_text())
