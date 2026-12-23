from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ops import directories as d
import publish
from publications import stories


class PublishMenuTests(unittest.TestCase):
    def test_eepsite_list(self):
        rows = d.eepsites(d.HEADER + "\nA site | example.i2p | Notes & photos\n")
        self.assertEqual(rows, [{"name": "A site", "host": "example.i2p", "description": "Notes & photos"}])
        self.assertEqual(d.eepsites(d.HEADER), [])
        for bad in ("A site | example.i2p", "A | http://example.i2p/ | B", "A | example.org | B"):
            with self.assertRaises(ValueError):
                d.eepsites(bad)

    def test_gopher_and_gemini_links(self):
        d.check_gopher("Hello\n\n1Example\t/\tgopher.example.org\t70\n")
        d.check_gemini("# Hi\n=> gemini://example.org/ Example\n=> index.gmi Home\n")
        for bad in ("1Example  | / | gopher.example.org | 70", "1Example\t/\tgopher.example.org", "caf\u00e9"):
            with self.assertRaises(ValueError):
                d.check_gopher(bad)
        for bad in ("=> https://example.org Example", "=> gemini://example.org/", "gemini://example.org/"):
            with self.assertRaises(ValueError):
                d.check_gemini(bad)

    def test_new_story_can_be_published(self):
        with tempfile.TemporaryDirectory() as td, patch.object(publish, "ROOT", Path(td)), \
                patch.object(publish, "CONTENT", Path(td)), patch("builtins.print"):
            folder = Path(td) / "bulletins"
            folder.mkdir()
            write = lambda path: path.write_text(path.read_text().replace("Write the story here.", "Hello."))
            with patch("builtins.input", side_effect=['It\u2019s "here": a test', "One: line"]), \
                    patch.object(publish, "editor", write):
                publish.new_story()
            (_, slug, title, body), = stories(folder)
            self.assertEqual((slug, title), ("its-here-a-test", 'It\u2019s "here": a test'))
            self.assertIn("Hello.", body)
            with patch("builtins.input", side_effect=["Unwritten", "Nothing"]), \
                    patch.object(publish, "editor", lambda path: None):
                publish.new_story()
            self.assertEqual(len(list(folder.iterdir())), 1)

    def test_settings_come_from_the_private_file(self):
        with tempfile.TemporaryDirectory() as td, patch.object(publish, "CONFIG", Path(td) / "config"):
            with self.assertRaises(publish.Stop):
                publish.settings()
            example = (publish.ROOT / "ops/config.example").read_text()
            publish.CONFIG.write_text(example)
            self.assertEqual(publish.settings()["MAINELAN_HOST"], "root@unraid.example")


if __name__ == "__main__":
    unittest.main()
