from pathlib import Path
import tempfile
import unittest

from gemini.build import build, render


class GeminiTests(unittest.TestCase):
    def test_capsule(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "capsule"
            build(out)
            files = {p.name: p.read_text() for p in out.glob("*.gmi")}
            self.assertEqual(set(files), {"index.gmi", "bulletins.gmi", "reticulum.gmi", "i2p.gmi",
                                          "community.gmi", "gopher-gemini.gmi", "about.gmi", "status.gmi"})
            for name, page in files.items():
                self.assertTrue(page.startswith("# "))
                self.assertEqual(page.count("```") % 2, 0)
                if name != "index.gmi":
                    self.assertIn("=> " + name + " ", files["index.gmi"])
                    self.assertIn("=> index.gmi ", page)
                for line in page.splitlines():
                    if line.startswith("=> "):
                        url = line.split()[1]
                        self.assertEqual(Path(url).name, url)
                        self.assertTrue((out / url).is_file(), url)
            self.assertNotIn("https://", files["about.gmi"])
            self.assertIn("=> status.gmi", files["index.gmi"])
            self.assertIn("=> naples.jpg", files["about.gmi"])
            self.assertIn("=> bridgton.jpg", files["about.gmi"])
            self.assertIn("[[MaineLAN Gateway]]\n  type = TCPClientInterface", files["reticulum.gmi"])
            self.assertIn("1. Choose", files["i2p.gmi"])
            self.assertIn(".b32.i2p/", files["i2p.gmi"])
            self.assertNotIn("=> http://", files["i2p.gmi"])
            with self.assertRaises(FileExistsError):
                build(out)

    def test_reject_unreviewed_markup(self):
        for source in ("[link](/directory/)", "[link](http://example.i2p/)",
                       "![image](test.jpg)", "=> unexpected.gmi", "<script>x</script>"):
            with self.subTest(source=source), self.assertRaises(ValueError):
                render(source)
