from pathlib import Path
import json
import sys
import tempfile
import unittest
from unittest.mock import patch

from eepsite import build as eep
from gemini import build as gem
from gopher import build as gopher
from identity.ansi import banner
from ops import release as r
from publications import stories

with patch.object(sys, "path", [str(gem.ROOT / "ops"), *sys.path]):
    from ops import check_release as c


class PublishingTests(unittest.TestCase):
    def test_screen_and_shared_story(self):
        self.assertEqual(banner(), (gem.ROOT / "identity/welcome.ans").read_bytes())
        self.assertTrue(banner().endswith(b"\x1b[0m"))
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            gem.build(base / "gemini")
            gopher.build(base / "gopher")
            eep.build(base / "eepsite")
            gateway = json.loads((base / "gopher.json").read_text())["gateway"]
            self.assertNotIn("art", gateway)  # So the gateway shows its own map of Maine.
            today = gateway["holidays"]
            self.assertEqual(today["calendar"]["2027-3-15"], ["statehood"])
            self.assertEqual(today["days"]["statehood"][0], "Statehood Day")
            self.assertFalse({n for names in today["calendar"].values() for n in names} - set(today["days"]))
            maine, banner_art, lakehouse = ((gem.ROOT / f"identity/{name}.txt").read_text().rstrip()
                                            for name in ("maine", "banner", "lakehouse"))
            menu = [line.split("\t")[0][1:] for line in (base / "gopher/gophermap").read_text().splitlines()]
            self.assertIn(maine, "\n".join(menu))
            self.assertIn(banner_art, (base / "gemini/index.gmi").read_text())
            for file in ["gemini/about.gmi", "gopher/about.txt"]:
                self.assertIn(lakehouse, (base / file).read_text())
            for stamp, slug, title, _ in stories():
                self.assertEqual(gateway["articles"][slug]["date"], stamp)
                for file in ["eepsite/bulletins.html", "gemini/bulletins.gmi", "gopher/bulletins.txt"]:
                    self.assertIn(title, (base / file).read_text())

    def test_all_states(self):
        text = " ".join(k + " check pending" for k in ["Web", "Gateway", "Gopher", "Gemini", "BBS"])
        data = ["2026-12-22 12:30 UTC", "ok", "failed", "ok", "unknown", "ok"]
        self.assertEqual(r.render(text, data, html=False), "Reached No response Reached Unknown Reached")
        self.assertTrue(r.render(text, data[:3], html=False).endswith("Unknown Unknown Unknown"))
        # Results saved before the BBS check was added, and pages built before the I2P check was removed.
        self.assertTrue(r.render(text, data[:5], html=False).endswith("Reached Unknown Unknown"))
        self.assertEqual(r.render("I2P check pending", data, html=False), "Unknown")

    def test_restore_editions_preserves_directory(self):
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            old, target = base / ("1" * 40), base / ("2" * 40)
            for folder in (old / "public", target / "public", base / "eepsite", base / "directory"):
                folder.mkdir(parents=True)
            live = base / "live"
            live.symlink_to(old / "public")
            (base / "latest.json").write_text('["2026-12-22 12:00 UTC","ok","ok"]')
            listing = base / "eepsite/directory.html"
            listing.write_text("private")
            with patch.multiple(r, RELEASES=base, LIVE=live, I2P=base, GOPHER=base,
                                GEMINI=base, RNS_DATA=base):
                files = dict.fromkeys(r.edition_paths(), "new")
                files["mirror"] = json.dumps({"items": {"0/status.txt": "status"}})
                (base / "index.gmi").write_text("old")
                (base / "directory.gmi").write_text("never copy")
                self.assertNotIn("never copy", str(r.local_navigation(files)))
                with patch.object(r, "activate", side_effect=ValueError):
                    with self.assertRaises(ValueError):
                        r.activate_all(target, files)
                self.assertEqual((base / "index.gmi").read_text(), "old")
                self.assertFalse((base / "bulletins.txt").exists())
                self.assertEqual(listing.read_text(), "private")
                # Fail, release, undo and release again with one commit.
                saved = base / "edition-rollback" / (target.name + ".json")
                self.assertFalse(saved.exists())

                def activate(site):
                    live.unlink()
                    live.symlink_to(site)

                with patch.object(r, "activate", side_effect=activate):
                    for _ in range(2):
                        r.activate_all(target, files)
                        self.assertEqual((base / "bulletins.txt").read_text(), "new")
                        self.assertTrue(saved.exists())
                        r.undo_all(target.name)
                        self.assertEqual((base / "index.gmi").read_text(), "old")
                        self.assertFalse(saved.exists())

    def test_served_text_comparison(self):
        self.assertTrue(c.matches("gopher/about.txt", "a\nb\n", b"a\r\nb\r\n.\r\n"))
        self.assertFalse(c.matches("gopher/about.txt", "a\nb\n", b"a\r\n"))
        self.assertTrue(c.matches("gopher/gophermap", "Hi\n0A\t/a\th\t70\n",
                                  b"iHi\t\tnull.host\t1\r\n0A\t/a\th\t70\r\n1More\t/d\th\t70\r\n.\r\n"))
        self.assertTrue(c.matches("gemini/index.gmi", "# M\n", b"# M\n=> directory.gmi More\n"))
        self.assertFalse(c.matches("gemini/index.gmi", "# M\n", b"51 Not found"))
