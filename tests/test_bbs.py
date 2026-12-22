"""Check that the BBS screens fit any 80-column terminal."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCREENS = sorted((ROOT / "bbs" / "screens").rglob("*.txt"))


def plain(text):
    """Drop color codes and the @ codes that print nothing."""
    return re.sub(r"\{[a-z]\}|@(CLEAR|PAUSE|POFF|PON|RESETPAUSE)@", "", text)


class Screens(unittest.TestCase):
    def test_screens_are_ascii_and_fit(self):
        self.assertTrue(SCREENS)
        for path in SCREENS:
            lines = plain(path.read_text(encoding="ascii")).splitlines()
            self.assertLessEqual(len(lines), 22, path.name)
            for line in lines:
                self.assertLess(len(line), 80, f"{path.name}: {line}")

    def test_welcome_art_matches_the_shared_mark(self):
        mark = (ROOT / "identity" / "mark.txt").read_text().rstrip()
        self.assertIn(mark, plain((ROOT / "bbs" / "screens" / "answer.txt").read_text()))


if __name__ == "__main__":
    unittest.main()
