import json
from pathlib import Path
import tempfile
import unittest

from eepsite.build import build, ROOT


class EepsiteTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name) / "output"
        self.source = Path(tmp.name) / "list.json"

    def write(self, host):
        self.source.write_text(json.dumps([dict(host=host, name="<Title>", description="A & B")]))

    def test_private_output(self):
        self.write("example.i2p")
        build(self.out, self.source)
        page = (self.out / "directory.html").read_text()
        self.assertIn('href="http://example.i2p/"', page)
        self.assertIn('&lt;Title&gt;', page)
        self.assertIn('A &amp; B', page)
        self.assertNotIn("example.i2p", (self.out / "index.html").read_text())
        with self.assertRaises(FileExistsError):
            build(self.out)

    def test_reject_non_i2p_targets(self):
        for host in ("example.org", "site.i2p.example.org", "site.i2p/", "x@site.i2p", "a..i2p"):
            self.write(host)
            with self.assertRaises(ValueError):
                build(self.out, self.source)
            self.assertFalse(self.out.exists())

    def test_reject_repository_paths(self):
        with self.assertRaises(ValueError):
            build(ROOT / "website/static/test")
        with self.assertRaises(ValueError):
            build(self.out, ROOT / "private.json")

    def test_empty_preview(self):
        build(self.out)
        self.assertIn("no listings yet", (self.out / "directory.html").read_text())
        for page in self.out.glob("*.html"):
            self.assertNotIn("://", page.read_text())
