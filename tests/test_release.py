import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

from ops import release as r


class ReleaseTests(unittest.TestCase):
    def test_render(self):
        text = "Awaiting first check Web check pending Gateway check pending"
        rendered = r.render(text, ["2026-01-01 12:30 UTC", "ok", "unknown"])
        self.assertIn("Reached", rendered)
        self.assertIn("Unknown", rendered)
        self.assertNotIn("pending", rendered)
        with self.assertRaises(KeyError):
            r.render(text, ["2026-01-01 12:30 UTC", "<script>", "failed"])

    def test_restore(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            live = root / "live"
            old, new = root / "old", root / "new"
            old.mkdir()
            new.mkdir()
            live.symlink_to(old)
            with patch.multiple(r, ROOT=root, LIVE=live, RELEASES=root):
                with self.assertRaises(FileNotFoundError):
                    r.activate(new)
                self.assertEqual(live.resolve(), old)
                with patch.object(r, "validate"), patch.object(r, "verify") as verify:
                    verify.side_effect = ValueError
                    with self.assertRaises(ValueError):
                        r.activate(new)
                    self.assertEqual(live.resolve(), old)
                    verify.side_effect = None
                    r.activate(new)
                    self.assertEqual(live.resolve(), new)
                    r.activate(old)
                    self.assertEqual(live.resolve(), old)

    def test_private_status_uses_same_snapshot(self):
        with tempfile.TemporaryDirectory() as d, patch.object(r, "I2P", Path(d)):
            snapshot = ["2026-01-01 12:30 UTC", "ok", "failed"]
            r.refresh_eepsite(snapshot)
            self.assertFalse((r.I2P / "eepsite").exists())
            (r.I2P / "eepsite").mkdir()
            (r.I2P / "status-template").write_text("Awaiting first check Web check pending Gateway check pending")
            r.refresh_eepsite(snapshot)
            page = (r.I2P / "eepsite/status.html").read_text()
            self.assertIn(snapshot[0], page)
            self.assertIn("No response", page)
            self.assertIn("Reached", page)

    def test_gemini_status_is_plain_text(self):
        with tempfile.TemporaryDirectory() as d, patch.multiple(r, I2P=Path(d), GEMINI=Path(d)):
            snapshot = ["2026-01-01 12:30 UTC", "ok", "unknown"]
            template = Path(__file__).resolve().parents[1] / "gemini/status.gmi"
            (r.I2P / "gemini-status-template").write_text(template.read_text())
            r.refresh_gemini(snapshot)
            page = (r.GEMINI / "status.gmi").read_text()
            self.assertIn(snapshot[0], page)
            self.assertIn("Reached", page)
            self.assertIn("— Unknown", page)
            self.assertNotIn("<span", page)

    def test_failed_release_can_be_retried(self):
        revision = "a" * 40

        def fake(cmd, **kwargs):
            if cmd[0] == "docker":
                out = Path(next(c for c in cmd if c.endswith(":/out")).removesuffix(":/out"))
                for name in (r.STATUS, *r.BULLETINS):
                    (out / name).parent.mkdir(exist_ok=True)
                    (out / name).write_text("<x/>")

        with tempfile.TemporaryDirectory() as d, patch.object(r, "RELEASES", Path(d)), \
                patch.object(r, "validate"), patch.object(r.subprocess, "run", fake), \
                patch.object(r, "activate", side_effect=[ValueError("mismatch"), None]) as activate:
            with self.assertRaises(ValueError):
                r.build("publish", revision)
            r.build("publish", revision)
            self.assertEqual(activate.call_args.args, (Path(d) / revision / "public",))

    def test_older_release_can_be_restored(self):
        # Releases from before the bulletin must still pass validation.
        self.assertFalse(set(r.PAGES) & set(r.BULLETINS))
