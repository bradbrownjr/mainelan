"""Add the pictures in art/ to the screens in screens/, for color terminals at least 80 columns wide.

Each letter in an art file is one square pixel, and two fit in a character. configure.py installs the
results as NAME.c80.msg. Synchronet shows NAME.msg to narrower terminals, NAME.mon to ones without color
and NAME.asc to ones limited to ASCII (wiki.synchro.net/custom:menu_files).
"""
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Small letters are the eight dark colors and capitals are the bright ones. n is brown and Y is yellow.
FRONT = {"b": "b", "g": "g", "c": "c", "r": "r", "m": "m", "n": "y", "w": "w", "k": "h}{k",
         "B": "h}{b", "G": "h}{g", "C": "h}{c", "R": "h}{r", "M": "h}{m", "Y": "h}{y", "W": "h}{w"}
# Only the dark colors can be a background.
BACK = {".": "0", "r": "1", "g": "2", "n": "3", "b": "4", "m": "5", "c": "6", "w": "7"}
DARKER = {"k": ".", "B": "b", "G": "g", "C": "c", "R": "r", "M": "m", "Y": "n", "W": "w"}


def rows(name, caption=(-1, 0, "")):
    """Draw an art file in half blocks, using the color codes the screen files use.

    The caption is a row, a column and the text to write there, in bright cyan.
    """
    pixels = (HERE / "art" / f"{name}.txt").read_text(encoding="ascii").splitlines()
    out = []
    for number, (upper, lower) in enumerate(zip(pixels[::2], pixels[1::2], strict=True)):
        row, last = "", None
        for column, (top, bottom) in enumerate(zip(upper, lower, strict=True)):
            letter = column - caption[1]
            if number == caption[0] and 0 <= letter < len(caption[2]):
                char, front, back = caption[2][letter], "C", "."
            elif top == bottom:
                char, front, back = (" " if top == "." else "█"), top, "."
            elif bottom in BACK and top != ".":
                char, front, back = "▀", top, bottom
            elif top in BACK:
                char, front, back = "▄", bottom, top
            else:  # Two bright colors can't share a character.
                char, front, back = "▀", top, DARKER[bottom]
            if (front, back) != last:
                row += "{n}" + (f"{{{BACK[back]}}}" if back != "." else "") + (
                    f"{{{FRONT[front]}}}" if front != "." else "")
                last = front, back
            row += char
        out.append(row + "{n}")
    return out


def above(art, text):
    return "\n".join(art) + "\n" + text


def beside(text, art, column, first):
    """Put the picture to the right of a menu. @POS@ lines it up, whatever the menu text fills in."""
    lines = text.rstrip("\n").split("\n")
    lines += [""] * (first + len(art) - len(lines))
    for n, row in enumerate(art, first):
        lines[n] += f"@POS:{column}@{row}"
    return "\n".join(lines) + "\n"


def build(screens=HERE / "screens"):
    """{file name without its ending: screen text}"""
    def text(name):
        return (screens / f"{name}.txt").read_text(encoding="utf-8")

    def opening(name, code):
        """The screen without the codes that clear it, which have to come before the picture."""
        start = text(name)
        assert start.startswith(code), name
        return start[len(code):]

    login = "{n}Type {h}{w}New{n} to join or {h}{w}Guest{n} to look around.\n{n}@RESETPAUSE@"
    # The banner has the name in it, and the line below it becomes a blue bar.
    status = "{n}{4}{h}{w}  @ALIAS-L28@  {c}Unread mail: {w}@MAILU-L6@  {c}Time on: {w}@TUSED-L17@{n}"
    main = "@BARATTR:WH4@" + status + "\n" + opening("menu/main", "@POFF@@CLEAR@").split("\n", 2)[2]
    return {
        "answer": "@RESETPAUSE@@CLEAR@" + above(rows("login", (7, 22, "Built in Maine, open to everyone.")), login),
        "menu/main": "@POFF@@CLEAR@" + above(rows("main"), main),
        "menu/e-mail": beside(text("menu/e-mail"), rows("mail"), 41, 2),
        "menu/chat": beside(text("menu/chat"), rows("chat"), 43, 3),
        "menu/logoff": "@CLEAR@" + above(rows("logoff"), text("menu/logoff")),
        "menu/xtrn_head": above(rows("games"), text("menu/xtrn_head")),  # Over the games in each section
        "menu/xtrn_sec_head": above(rows("games"), text("menu/xtrn_sec_head")),  # Over the sections
    }
