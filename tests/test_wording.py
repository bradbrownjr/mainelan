from pathlib import Path
import re
import tempfile
import unittest

from eepsite import build as eep
from gemini import build as gem
from gopher import build as gopher

ROOT = Path(__file__).resolve().parents[1]
# Copied from ectlogger scripts/check-docs.py. See PROVENANCE.md.
NEVER_WORDS = re.compile(
    r"\b(genuinely|honestly|truly|delve[sd]?|delving|tapestry|testament|seamless(ly)?|"
    r"effortless(ly)?|it['’]?s worth noting|it['’]?s important to note|rest assured|load-bearing)\b",
    re.IGNORECASE,
)
EMAIL = re.compile(r"mailto:|[\w.+-]+@[\w-]+\.[a-z]{2,}", re.IGNORECASE)


class WordingTests(unittest.TestCase):
    def test_public_text(self):
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            eep.build(base / "eepsite")
            gem.build(base / "gemini")
            gopher.build(base / "gopher")
            files = [ROOT / "README.md", ROOT / "bbs/whatsnew.md", ROOT / "bbs/holidays.toml", *(ROOT / "website/content").rglob("*.md"),
                     *(ROOT / "website/layouts").rglob("*.html"),
                     *(p for p in base.rglob("*") if p.suffix in (".html", ".gmi", ".txt", ".json"))]
            for path in files:
                text = path.read_text(encoding="utf-8")
                if path.suffix == ".toml":  # Leave out the photos' file names.
                    text = re.sub(r"(?m)^source = .*", "", text)
                for pattern in (NEVER_WORDS, EMAIL):
                    found = pattern.search(text)
                    self.assertIsNone(found, f"{path}: {found and found.group(0)}")
