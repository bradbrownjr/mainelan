"""Build the BBS copies of the website's guides and stories."""
from pathlib import Path
import sys
import textwrap

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from gemini.build import render, source
from gopher.build import plain
from publications import stories

GUIDES = ("community", "reticulum", "i2p", "gopher-gemini")
WIDTH = 76
HERE = """
## This BBS

You'll find local message boards, door games and mail between members. Guests can read the boards. Members can write to me by pressing E and then F at the main menu.
"""


def page(title, body, stamp=""):
    """Wrap prose, leave addresses and configuration alone, and color the headings."""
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
            out += textwrap.wrap(line, WIDTH, subsequent_indent=" " * hang, break_long_words=False,
                                 break_on_hyphens=False) or [""]
    return "\n".join(out).rstrip() + "\n"


def build(out):
    about = source("about")[1].split("## Maine in pictures")[0] + HERE
    groups = [("MaineLAN", [("About MaineLAN", page("About MaineLAN", about))]),
              ("Community bulletin", [(title, page(title, body, stamp))
                                      for stamp, _, title, body in stories()[:4]]),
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
            (out / f"{number}.msg").write_bytes(text.replace("\n", "\r\n").encode("ascii"))
    (out / "menu.msg").write_bytes(("\r\n".join(menu) + "\r\n\r\n").encode("ascii"))


if __name__ == "__main__":
    build(Path(sys.argv[1]))
