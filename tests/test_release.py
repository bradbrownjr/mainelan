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
