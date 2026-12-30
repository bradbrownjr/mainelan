"""Check that the BBS screens and pages fit any 80-column terminal."""
from datetime import date, timedelta
from pathlib import Path
import re
import tempfile
import unittest

import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "bbs"))

import art
import holidays
import simple_gifts
import ripscrip
from bbs.configure import FILES, MUDS, OURS, adventures, by_name, file_ini, join, members_only, muds, ours, preview, split
from bbs.pages import build
from publications import stories

ROOT = Path(__file__).resolve().parents[1]
SCREENS = sorted((ROOT / "bbs" / "screens").rglob("*.txt"))


def plain(text):
    """Drop color codes and the @ codes that print nothing, and pad the ones with a set width."""
    text = re.sub(r"\{[a-z0-9]\}|\x01.|@(CLEAR|PAUSE|POFF|PON|RESETPAUSE|BAR(ATTR)?(:\w+)?)@", "", text)
    text = re.sub(r"@[A-Z]+-L(\d+)@", lambda m: "x" * int(m[1]), text)
    return "\n".join(map(columns, text.split("\n")))


def versions(text):
    """The screen for terminals with sixel, then the one with block art"""
    text = re.sub(r"@EXEC:[^@]*@|@HOME@", "", text)
    text = re.sub(r"@GOTOXY:1,(\d+)@", lambda m: "\n" * (int(m[1]) - 1), text)
    start, sixel, blocks, end = re.fullmatch(r"(.*)@IF:SIXEL@(.*)@ELSE@(.*)@ENDIF@(.*)", text, re.S).groups()
    return start + sixel + end, start + blocks + end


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

    def test_muds_have_their_own_section(self):
        once = join(muds(split(self.INI)))
        self.assertEqual(once, join(muds(split(once))))
        self.assertLess(once.index("[sec:OPERATOR]"), once.index("[sec:MUDS]"))
        self.assertLess(once.index("[sec:MUDS]"), once.index("[prog:"))
        self.assertEqual(once.count("[prog:MUDS:"), len(MUDS))
        self.assertTrue(all(re.fullmatch("[A-Z0-9]{1,8}", code) for code in MUDS))
        # The firewall has to let the BBS reach each one, and nothing more.
        rules = (ROOT / "bbs/secure.sh").read_text()
        opened = re.search(r"dport \{ ([0-9, ]+) \} accept", rules.split("The MUDs in configure.py")[1])[1]
        self.assertEqual(set(opened.split(", ")), {address.split(":")[1] for _, address in MUDS.values()})

    def test_games_written_here_have_their_own_section(self):
        installed = self.INI + "[prog:GAMES:TELLIN]\n\tcode=GAMES:TELLIN\n\tname=Hahd Tellin\n\tcmd=bash play.sh\n"
        installed += "[prog:GAMES:THEYA]\n\tcode=GAMES:THEYA\n\tname=Can't Get Theya\n\tcmd=bash play.sh\n"
        once = join(ours(split(installed)))
        self.assertEqual(once, join(ours(split(once))))
        self.assertNotIn("GAMES:TELLIN", once)
        self.assertNotIn("GAMES:THEYA", once)
        self.assertLessEqual(max(map(len, OURS.values())), 40)  # Synchronet cuts off the rest.
        self.assertIn("[prog:MAINELAN:THEYA]\n\tcode=MAINELAN:THEYA\n\tname=Can't Get Theya - Maine transport tycoon", once)
        self.assertIn("[prog:MAINELAN:TELLIN]\n\tcode=MAINELAN:TELLIN\n\tname=Hahd Tellin - Run a lobster boat\n\tcmd=bash play.sh", once)
        self.assertIn("[prog:GAMES:NETHACK]", once)
        self.assertLess(once.index("[sec:GAMES]"), once.index("[sec:MAINELAN]"))
        self.assertLess(once.index("[sec:MAINELAN]"), once.index("[sec:OPERATOR]"))
        self.assertNotIn("MAINELAN", join(ours(split(self.INI))))

    def test_file_categories(self):
        stock = "min_dspace=1G\n[lib:Main]\n\tdescription=x\n[dir:Main:BBS]\n\tname=x\n\tsettings=0x8cd\n[dir:Main:SYSOP]\n\tname=Sysop\n"
        once = join(file_ini(split(stock)))
        self.assertEqual(once, join(file_ini(split(once))))
        self.assertEqual(re.findall(r"\[dir:Main:(\w+)", once), [*FILES, "WAITING"])
        *open_to_all, waiting = once.split("[dir:")[1:]
        for part in open_to_all:
            self.assertRegex(part, r"(?m)^\tars=$")
            self.assertIn("upload_ars=SYSOP", part)
        self.assertIn("\tars=SYSOP\n", waiting)  # Nobody else sees what is waiting.
        self.assertIn("download_ars=SYSOP", waiting)
        self.assertIn("upload_ars=NOT GUEST", waiting)
        self.assertNotIn("name=UPLOADS", once.upper())
        self.assertIn("settings=0x40839", once)

    def test_guests_cannot_start_anything(self):
        rules = {"A": "", "B": "\texecution_ars=\n", "C": "\texecution_ars=ANSI OR SYSOP\n", "D": "execution_ars=ANSI AND NOT GUEST\n"}
        once = join(members_only(split("".join(f"[prog:GAMES:{code}]\n{rule}" for code, rule in rules.items()))))
        self.assertEqual(once, join(members_only(split(once))))
        self.assertEqual(re.findall("execution_ars=(.*)", once), ["NOT GUEST", "NOT GUEST", "(ANSI OR SYSOP) AND NOT GUEST", "ANSI AND NOT GUEST"])

    def test_browser_preview_is_the_block_art(self):
        lines = re.sub(r"\x1b\[\d+m", "", preview()).split("\r\n")
        self.assertIn("▀", preview())
        self.assertNotRegex(preview(), "[@{}]")
        self.assertLess(max(map(len, lines)), 80)
        self.assertLessEqual(len(lines), 25)

    def test_simple_gifts_is_up_to_date(self):
        self.assertTrue(all(sum(int(n or 1) for _, n in re.findall(r"([A-Ga-g])(\d?)", bar)) == 8
                            for bar in re.split(r"[|\n]+", simple_gifts.TUNE)))
        saved = ROOT / "bbs/games/stradio/downeast"
        self.assertEqual((saved / "simple_gifts.mid").read_bytes(), simple_gifts.song())
        for track in (saved / "station.txt").read_text().split("\n\n")[1].split():
            self.assertTrue((saved / track).is_file())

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
        shown = {name.removesuffix(".c80.msg"): text for name, text in art.build().items() if name.endswith(".msg")}
        self.assertEqual(len(shown), 9)
        for name, both in shown.items():
            source = ROOT / f"bbs/screens/{name}.txt"
            self.assertTrue(source.exists(), f"{name} needs a plain version")
            picture = re.search(r"@EXEC:picture\\x20(\w+),\d+,\d+@", both)[1]
            self.assertTrue((ROOT / f"bbs/art/sixel/{picture}.six").read_bytes().endswith(b"\x1b\\"), name)
            for text in versions(both):
                text.encode("cp437")
                lines = plain(text).splitlines()
                self.assertLessEqual(len(lines), 22, name)
                for line in lines:
                    self.assertLess(len(line), 80, f"{name}: {line}")
                # The picture versions offer the same choices as the plain one.
                self.assertEqual(re.findall(r"@BAR:(\w)@", text), re.findall(r"@BAR:(\w)@", source.read_text(encoding="utf-8")))
            self.assertIn("▀", both)

    def test_holiday_screens(self):
        days = holidays.load()
        for name, text in holidays.build(days).items():
            text.encode("cp437")
            text = re.sub(r"@JS:(year|next)@", "2027", text).replace("@JS:age@", "10 years")
            if name.endswith(".rip"):
                rows = [int(row) for row in re.findall(r"@GOTOXY:\d+,(\d+)@", text)]
                self.assertLessEqual(max(rows), 23, name)
                for line in text.splitlines():
                    self.assertFalse("!|" in line[1:], f"{name}: a command has to start its line")
                continue
            lines = plain(text).splitlines()
            self.assertLessEqual(len(lines), 22, name)  # The prompt goes under it
            for line in lines:
                self.assertLess(len(line), 80, f"{name}: {line}")
        for name, day in days.items():
            if day.get("wide"):
                continue
            self.assertTrue(day["quote"] and day["article"], name)
            self.assertRegex(day["license"], r"^(public domain|free use|CC0|CC BY(-SA)? \d\.\d.*)$", name)
            self.assertTrue(day["source"] and ("artist" in day or not day["license"].startswith("CC BY")), f"{name}: name the artist")
            for folder, size in (("blocks", (44, 44)), ("rip", (77, 88))):
                rows = holidays.pixels(folder, name)
                self.assertEqual((len(rows), {len(row) for row in rows}), (size[0], {size[1]}), name)

    def test_holiday_dates(self):
        days = holidays.load()
        year = {name: day for day, names in holidays.schedule(days, 2027).items() for name in names}
        for name, when in {"mlk": (1, 18), "patriots": (4, 19), "memorial": (5, 31), "labor": (9, 6), "indigenous": (10, 11),
                           "thanksgiving": (11, 25),  # courts.maine.gov/courts/schedules/holidays.html
                           "easter": (3, 28), "orthodox": (5, 2), "ashwednesday": (2, 10), "goodfriday": (3, 26), "maple": (3, 28),
                           "alewife": (5, 29), "reunion": (8, 9), "rbhall": (6, 26), "birthday": (4, 26),
                           "hanukkah": (12, 24), "passover": (4, 21)}.items():
            self.assertEqual((year[name].month, year[name].day), when, name)
        # Dark Sky Week begins on Mother's Day in 2027, and Arbor Week on Eid al-Adha, so they move.
        self.assertEqual((year["mothers"].day, year["arbor"].day), (9, 17))
        self.assertIn("darksky", holidays.schedule(days, 2027)[date(2027, 5, 10)])
        self.assertNotIn("anniversary", [n for names in holidays.schedule(days, 2026).values() for n in names])
        for number in range(2026, 2047):  # Every rule works every year, and no week or month shares a day it can avoid.
            shown = {n for names in holidays.schedule(days, number).values() for n in names}
            dated = {n for n, day in days.items() if isinstance(day["when"], list) or day.get("since", 0) > number}
            self.assertEqual(set(days) - dated - shown, set(), number)

    def test_hebrew_dates(self):
        for year, rosh, passover, hanukkah in ((2026, "09-12", "04-02", "12-05"), (2029, "09-10", "03-31", "12-02"),
                                               (2031, "09-18", "04-08", "12-10")):  # hebcal.com
            for name, when in (("rosh", rosh), ("passover", passover), ("hanukkah", hanukkah)):
                self.assertEqual(str(holidays.hebrew(name, year)), f"{year}-{when}")

    def test_holiday_calendars_are_current(self):
        """Some religious days come from published calendars. Add more years to holidays.toml when this fails."""
        for name, day in holidays.load().items():
            if isinstance(day["when"], list):
                self.assertGreater(max(day["when"]), date.today() + timedelta(365), name)

    def test_ripscrip_screens(self):
        shown = {name: text for name, text in art.build().items() if name.endswith(".rip")}
        self.assertEqual(len(shown), 9)
        for name, text in shown.items():
            text.encode("cp437")
            for line in text.splitlines():
                self.assertFalse("!|" in line[1:], f"{name}: a command has to start its line")
                if line.startswith("!|"):
                    self.assertTrue(line.isascii() and len(line) < 100, f"{name}: {line}")
            self.assertIn("\n!|#|#|#\n", text, f"{name}: buttons need this to work")
            source = (ROOT / f"bbs/screens/{name.removesuffix('.rip')}.txt").read_text(encoding="utf-8")
            keys = re.findall(r"@BAR:(\w)@", source)
            self.assertEqual(sorted(re.findall(r"<>(\w)(?=[|\n])", text)), sorted(keys), name)

    def test_drawings_stay_on_the_screen(self):
        for name, draw in ripscrip.PICTURES.items():
            for command in draw().commands:
                if command[1] not in "BLpo":
                    continue
                values = [int(pair, 36) for pair in re.findall("..", command[2:])]
                points = {"B": values, "L": values, "p": values[1:], "o": values[:2]}[command[1]]
                self.assertTrue(all(x < 640 for x in points[::2]) and all(y < 350 for y in points[1::2]), f"{name}: {command}")

    def test_main_menu_boxes_line_up(self):
        for text in ((ROOT / "bbs/screens/menu/main.txt").read_text(encoding="utf-8"), *versions(art.build()["menu/main.c80.msg"])):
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
        for name in ("About MaineLAN", "What's new on the BBS", "From The Dog House to MaineLAN", "Community & BBS", "Reticulum & NomadNet",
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
