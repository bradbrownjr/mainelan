"""Check that the BBS screens and pages fit any 80-column terminal."""
from pathlib import Path
import re
import tempfile
import unittest

from bbs import art
from bbs.configure import adventures, by_name, join, split
from bbs.pages import build
from publications import stories

ROOT = Path(__file__).resolve().parents[1]
SCREENS = sorted((ROOT / "bbs" / "screens").rglob("*.txt"))


def plain(text):
    """Drop color codes and the @ codes that print nothing, and pad the ones with a set width."""
    text = re.sub(r"\{[a-z0-9]\}|\x01.|@(CLEAR|PAUSE|POFF|PON|RESETPAUSE|BAR(ATTR)?(:\w+)?)@", "", text)
    text = re.sub(r"@[A-Z]+-L(\d+)@", lambda m: "x" * int(m[1]), text)
    return "\n".join(map(columns, text.split("\n")))


def columns(line):
    """Move the rest of the line to column n at each @POS:n@."""
    start, *rest = re.split(r"@POS:(\d+)@", line)
    for column, more in zip(map(int, rest[::2]), rest[1::2]):
        assert len(start) < column, line
        start = start.ljust(column - 1) + more
    return start


class Adventures(unittest.TestCase):
    INI = "[sec:MAIN]\ncode=MAIN\n[sec:GAMES]\ncode=GAMES\n[sec:OPERATOR]\ncode=OPERATOR\n[prog:GAMES:NETHACK]\nname=NetHack\n"

    def menu(self, *files, ini=INI):
        with tempfile.TemporaryDirectory() as folder:
            for file in files:
                (Path(folder) / file).touch()
            return join(adventures(split(ini), Path(folder)))

    def test_each_story_is_listed_once(self):
        once = self.menu("zork1.z3", "my_story.z5", "LICENSE", "bad name.z3")
        self.assertEqual(once, self.menu("zork1.z3", "my_story.z5", ini=once))
        self.assertIn("name=Zork I: The Great Underground Empire", once)
        self.assertIn("name=My Story", once)
        self.assertIn("code=TEXT:ZORK1", once)  # Synchronet's installer needs the section here.
        self.assertIn("cmd=bash play.sh %f my_story.z5", once)
        self.assertNotIn("bad", once)
        self.assertLess(once.index("[sec:GAMES]"), once.index("[sec:TEXT]"))
        self.assertLess(once.index("[sec:TEXT]"), once.index("[sec:OPERATOR]"))

    def test_games_are_listed_by_name(self):
        text = ("[sec:B]\nname=B\n[sec:A]\nname=A\n[prog:B:1]\nname=Zork\n[prog:A:2]\n\tname=beta\n"
                "[prog:B:3]\nname=LORD II\n[event:X]\n[prog:A:4]\nname=Alpha\n[prog:B:5]\nname=Legend\n")
        heads = [h for h, _ in by_name(split(text)) if h]
        self.assertEqual(heads, ["[sec:B]", "[sec:A]", "[prog:B:5]", "[prog:A:4]", "[prog:B:3]", "[event:X]",
                                 "[prog:A:2]", "[prog:B:1]"])

    def test_no_stories_means_no_section(self):
        self.assertNotIn("TEXT", self.menu(ini=self.menu("zork1.z3")))

    def test_clashing_names_stop_the_setup(self):
        with self.assertRaises(SystemExit):
            self.menu("longstory_one.z3", "longstory_two.z3")


class Screens(unittest.TestCase):
    def test_screens_fit(self):
        self.assertTrue(SCREENS)
        for path in SCREENS:
            text = path.read_text(encoding="utf-8")
            text.encode("cp437")
            lines = plain(text).splitlines()
            self.assertLessEqual(len(lines), 22, path.name)
            for line in lines:
                self.assertLess(len(line), 80, f"{path.name}: {line}")

    def test_screens_with_pictures_fit(self):
        shown = art.build()
        for name, text in shown.items():
            self.assertTrue((ROOT / f"bbs/screens/{name}.txt").exists(), f"{name} needs a plain version")
            text.encode("cp437")
            lines = plain(text).splitlines()
            self.assertLessEqual(len(lines), 22, name)
            for line in lines:
                self.assertLess(len(line), 80, f"{name}: {line}")
            # The picture version offers the same choices as the plain one.
            keys = re.findall(r"@BAR:(\w)@", text)
            self.assertEqual(keys, re.findall(r"@BAR:(\w)@", (ROOT / f"bbs/screens/{name}.txt").read_text(encoding="utf-8")))
        for name in ("answer", "menu/main", "menu/e-mail", "menu/chat", "menu/logoff", "menu/xtrn_head"):
            self.assertIn("▀", shown[name])

    def test_main_menu_boxes_line_up(self):
        for text in ((ROOT / "bbs/screens/menu/main.txt").read_text(encoding="utf-8"), art.build()["menu/main"]):
            lines = plain(text).splitlines()
            self.assertEqual({len(line) for line in lines if line[:1] in "┌│└" and line}, {78})

    def test_shared_map_and_drawings(self):
        def shared(name):
            return (ROOT / f"identity/{name}.txt").read_text().splitlines()
        about = plain((ROOT / "bbs/screens/menu/maininfo.txt").read_text()).splitlines()[2:]
        self.assertEqual([line[45:].rstrip() for line in about], shared("maine"))
        login = plain((ROOT / "bbs/screens/answer.txt").read_text()).splitlines()[1:]
        for row, line in zip(shared("lakehouse"), login):
            self.assertEqual(line[:25].rstrip(), row)
        for row in shared("banner")[5:10]:
            self.assertTrue(any(line.endswith(row[27:].rstrip()) for line in login), row)

    def test_pages_carry_every_story_and_guide(self):
        with tempfile.TemporaryDirectory() as td:
            build(Path(td))
            menu = plain((Path(td) / "menu.msg").read_text(encoding="ascii"))
            pages = [plain(p.read_text(encoding="cp437")) for p in Path(td).glob("[0-9]*.msg")]
        self.assertLessEqual(len(menu.splitlines()), 22)
        self.assertLess(len(pages), 10)  # One keypress picks a page.
        for name in ("About MaineLAN", "Community & BBS", "Reticulum & NomadNet",
                     "I2P & eepsites", "Gopher & Gemini", stories()[0][2]):
            self.assertIn(name, menu)
        self.assertEqual(sum("\u2588" in text for text in pages), 1)  # The lake house, on About.
        everything = "\n".join(pages)
        for part in ("The Dog House", "El Burro Diablo", "KC1JMH", "b32.i2p", "gateway.mainelan.net"):
            self.assertIn(part, everything)
        for line in everything.splitlines():
            self.assertLess(len(line), 80, line)


if __name__ == "__main__":
    unittest.main()
