"""Build the BBS copies of the website's guides and stories."""
from pathlib import Path
import re
import sys
import textwrap

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from gemini.build import render, source
from gopher.build import plain
from publications import stories

GUIDES = ("community", "reticulum", "i2p", "gopher-gemini")
NEWS = "What's new on the BBS"
WIDTH = 76
HERE = """
## This BBS

You'll find local message boards, door games and mail between members. Guests can read the boards. Members can write to me by pressing E and then F at the main menu.
"""


# Ctrl-A color codes for the letters in identity/lakehouse-pixels.txt: as text, and as a background.
# Bright colors can't be a background.
COLORS = {".": ("k", "0"), "G": ("g", "2"), "R": ("r", "1"), "W": ("w", "7"), "N": ("y", "3"),
          "B": ("b", "4"), "Y": ("h\x01y", ""), "C": ("h\x01c", "")}


def picture():
    """Draw the lake house in half blocks, which fit two square pixels in each character."""
    pixels = (ROOT / "identity/lakehouse-pixels.txt").read_text(encoding="ascii").splitlines()
    rows = []
    for upper, lower in zip(pixels[::2], pixels[1::2]):
        row, last = "", None
        for top, bottom in zip(upper, lower):
            if top == bottom:
                char, front, back = (" " if top == "." else "\u2588"), top, "."
            elif top == "." or (COLORS[top][1] and bottom != "."):
                char, front, back = "\u2584", bottom, top
            else:
                char, front, back = "\u2580", top, bottom
            if not COLORS[back][1]:
                raise ValueError(f"Two bright colors share a character: {top}{bottom}")
            if (front, back) != last:
                row += f"\x01n\x01{COLORS[back][1]}\x01{COLORS[front][0]}"
                last = front, back
            row += char
        rows.append(row + "\x01n")
    return rows


def visible(text):
    return len(re.sub("\x01.", "", text))


def beside(lines, art):
    """Set the art to the right of the opening lines, which page() keeps short."""
    out = list(lines)
    for n, row in enumerate(art):
        out[n] += " " * (WIDTH - visible(row) - visible(out[n])) + row
    return out


def page(title, body, stamp="", art=()):
    """Wrap prose, leave addresses and configuration alone, and color the headings."""
    narrow = WIDTH - max(map(visible, art), default=0) - 3
    out = [f"\x01n\x01h\x01g{plain(title)}\x01n"] + ([f"\x01c{stamp}\x01n"] if stamp else []) + [""]
    literal = False
    for line in plain(render(body)).splitlines():
        if line.startswith("```"):
            literal = not literal
        elif literal:
            out.append(f"\x01h\x01c{line}\x01n")
        elif line.startswith("=> "):
            name = line.split()[1].removesuffix(".gmi")
            out.append(f"\x01cSee {plain(source(name)[0])} in the list of pages.\x01n")
        elif line.startswith("#"):
            out.append(f"\x01h\x01w{line.lstrip('# ')}\x01n")
        else:
            number = line.split(" ", 1)[0]
            hang = len(number) + 1 if number == "*" or number.rstrip(".").isdigit() else 0
            out += textwrap.wrap(line, narrow if len(out) < len(art) else WIDTH, subsequent_indent=" " * hang, break_long_words=False,
                                 break_on_hyphens=False) or [""]
    return "\n".join(beside(out, art)).rstrip() + "\n"


def build(out):
    about = source("about")[1].split("## Maine in pictures")[0] + HERE
    groups = [("MaineLAN", [("About MaineLAN", page("About MaineLAN", about, art=picture())),
                            (NEWS, page(NEWS, (ROOT / "bbs/whatsnew.md").read_text(encoding="utf-8")))]),
              ("Community bulletin", [(title, page(title, body, stamp))
                                      for stamp, _, title, body in stories()[:3]]),
              ("Guides", [])]
    for name in GUIDES:
        title, body = source(name)
        if name == "community":  # The plans for this BBS, which the reader has already found.
            body = body.split("## A new bulletin board")[0]
        groups[2][1].append((title, page(title, body)))
    bar = "  Our story, news and guides"
    menu = [f"@CLEAR@\x01n\x014\x01h\x01w{bar:<78}\x01n"]
    number = 0
    out.mkdir(parents=True, exist_ok=True)
    for heading, entries in groups:
        menu += ["", f"\x01h\x01g  {heading}\x01n"]
        for title, text in entries:
            number += 1
            menu.append(f"\x01h\x01y  {number}\x01n  {plain(title)}")
            (out / f"{number}.msg").write_bytes(text.replace("\n", "\r\n").encode("cp437"))
    (out / "menu.msg").write_bytes(("\r\n".join(menu) + "\r\n\r\n").encode("ascii"))


if __name__ == "__main__":
    build(Path(sys.argv[1]))
