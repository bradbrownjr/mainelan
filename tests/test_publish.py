from pathlib import Path
import io
import os
import tarfile
import tempfile
import unittest
from unittest.mock import patch

from ops import computer, directories as d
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

    def test_added_listings_join_the_others(self):
        menu = "Hi\n1Old\t/\told.example\t70\n\nBye\n1Home\t/\tgopher.mainelan.net\t70\n"
        text = d.add_gopher(menu, "New", "gopher://new.example:7070/0/notes.txt", "Notes")
        self.assertEqual(text.splitlines()[2], "0New - Notes\t/notes.txt\tnew.example\t7070")
        self.assertIn("1New - Notes\t/\tnew.example\t70", d.add_gopher(menu, "New", "new.example", "Notes"))
        d.check_gopher(text)
        text = d.add_gemini("# Hi\n=> gemini://old.example/ Old\n\nBye\n", "New", "new.example", "Notes")
        self.assertEqual(text.splitlines()[2], "=> gemini://new.example/ New - Notes")
        d.check_gemini(text)
        text = d.add_i2p(d.HEADER, "New", "http://new.i2p/", "Notes")
        self.assertEqual(d.eepsites(text)[0]["host"], "new.i2p")
        for call in (d.add_gopher, d.add_gemini):
            with self.assertRaises(ValueError):
                call("", "New", "https://new.example/", "Notes")

    def test_bbs_menu_picks_from_the_lists(self):
        shown = {"uploads": "old radio.zip  68467 bytes  from Pat  2026-12-30\n    from 5 bytes  from here\n    | x\n",
                 "members": "Pat of  Maine              joined 2026-12-30  last on never  calls 1    posts 0\n",
                 "posts": "retro       12  2026-12-30  Pat                  Hello\n",
                 "blocked": "192.0.2.10\tt=2026-12-30\n2001:db8::1\nface to face\n"}

        def ask(call, *answers):
            """Answer the prompts, and give back what was sent to sysop.sh."""
            sent = []
            with patch("builtins.print"), patch("builtins.input", side_effect=answers), \
                    patch.object(publish.subprocess, "run", lambda command, **_: publish.subprocess.CompletedProcess(command, 0, shown[command[1]], "")), \
                    patch.object(publish, "run", lambda *command: sent.append(command[1:])):
                call()
            return sent

        listed = ("uploads",)
        self.assertEqual(ask(publish.shared_files, "1", "2", "y", ""), [listed, ("approve", "old radio.zip"), listed])
        self.assertEqual(ask(publish.shared_files, "1", "3", "", ""), [listed, listed])
        self.assertEqual(ask(publish.delete_member, "1", "y", "y"), [("delete-member", "Pat of  Maine", "--posts")])
        self.assertEqual(ask(publish.delete_member, "1", "n", "n"), [])
        self.assertEqual(ask(publish.delete_post, "1", "y"), [("delete-post", "retro", "12")])
        self.assertEqual(ask(publish.unblock, "2"), [("unblock", "2001:db8::1")])
        self.assertEqual(ask(publish.unblock, "3"), [])
        self.assertEqual(ask(publish.sign_ups, "2"), [("signups", "off")])

    def test_computer_backup_restores_only_missing_files(self):
        with tempfile.TemporaryDirectory() as td, patch("builtins.print"):
            old, new = Path(td) / "old", Path(td) / "new"
            for name, text in {".config/mainelan/config": "MAINELAN_HOST=root@a\nMAINELAN_PROBE=outside\n",
                               ".config/mainelan/recovery.agekey": "AGE-SECRET-KEY-EXAMPLE",
                               ".ssh/id_ed25519": "private", "mainelan-ops/notes.md": "notes",
                               ".ssh/config": "Host other\n  User no\nHost outside\n  User me\n  IdentityFile ~/.ssh/x\n",
                               }.items():
                (old / name).parent.mkdir(parents=True, exist_ok=True)
                (old / name).write_text(text)
            data = computer.collect(old)
            for secret in (b"AGE-SECRET", b"private"):
                with tarfile.open(fileobj=io.BytesIO(data)) as tar:
                    self.assertFalse(any(secret in tar.extractfile(m).read() for m in tar))
            (new / "mainelan-ops").mkdir(parents=True)
            (new / "mainelan-ops/notes.md").write_text("newer")
            computer.unpack(data, new)
            self.assertEqual((new / "mainelan-ops/notes.md").read_text(), "newer")
            self.assertIn("MAINELAN_HOST", (new / ".config/mainelan/config").read_text())
            self.assertEqual(os.stat(new / ".config/mainelan").st_mode & 0o77, 0)
            self.assertEqual((new / ".config/mainelan/ssh-hosts").read_text(), "Host outside\n  User me\n")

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
