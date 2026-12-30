#!/usr/bin/env python3
"""Turn the drawings in ripscrip.py into the sixel pictures in art/sixel, with smooth edges and softer colors.

Run it by hand after changing a drawing: python3 bbs/sixel.py. It needs Pillow, which the BBS doesn't have.
The format is at vt100.net/docs/vt3xx-gp/chapter14.html.
"""
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import ripscrip

ART = Path(__file__).resolve().parent / "art"
# The part of the 640 by 350 drawing to use: left, top, right, bottom. The menu text goes around it.
PARTS = {"login": (0, 0, 640, 266), "main": (0, 0, 640, 84), **{name: (0, 0, 640, 112) for name in ("games", "pier", "library", "swap")}, "harbor": (0, 0, 640, 112),
         "mail": (328, 14, 640, 294),
         "chat": (328, 14, 640, 294), "logoff": (0, 0, 640, 252)}
# Black, blue, green, cyan, red, purple, brown and gray, then the bright ones
COLORS = ((0, 0, 0), (26, 52, 128), (30, 122, 62), (0, 140, 150), (176, 38, 34), (150, 40, 130), (138, 88, 44), (176, 180, 186),
          (92, 98, 108), (86, 132, 214), (98, 196, 104), (120, 214, 232), (240, 112, 72), (230, 110, 210), (255, 220, 92),
          (255, 255, 255))
FINE = 4  # Draw this many times larger, then shrink, for smooth edges
TALL = 16 / 14  # RIP characters are 14 dots tall and these are 16


def draw(commands):
    """Follow the RIPscrip commands that ripscrip.py uses."""
    image = Image.new("RGB", (640 * FINE, round(350 * TALL * FINE)))
    pen = ImageDraw.Draw(image)
    color, fill, thick, spot = (0, 0, 0), (0, 0, 0), 1, (0, 0)

    def place(x, y):
        return (x + 0.5) * FINE, (y + 0.5) * TALL * FINE

    for command in commands:
        kind, rest = command[1], command[2:]
        if kind == "T":
            font = ImageFont.load_default(13 * FINE)
            x, y = place(*spot)  # RIPscrip's letters are 8 wide, so center these narrower ones in the same space.
            pen.text((x + (len(rest) * 8 * FINE - pen.textlength(rest, font)) / 2, y), rest, fill=color, font=font, anchor="lt")
            continue
        values = [int(pair, 36) for pair in re.findall("..", rest)]
        points = [place(*pair) for pair in zip(values[::2], values[1::2])]
        if kind == "c":
            color = COLORS[values[0]]
        elif kind == "S":
            fill = COLORS[values[1]]
        elif kind == "s":  # Dots of a color on black become a darker color.
            share = sum(row.bit_count() for row in values[:8]) / 64
            fill = tuple(round(v * share ** 0.8) for v in COLORS[values[8]])
        elif kind == "=":
            thick = values[-1]
        elif kind == "m":
            spot = values
        elif kind == "B":
            pen.rectangle([(values[0] * FINE, values[1] * TALL * FINE), ((values[2] + 1) * FINE, (values[3] + 1) * TALL * FINE)],
                          fill=fill)
        elif kind == "L":
            pen.line(points, fill=color, width=thick * FINE)
        elif kind == "p":
            corners = [place(*pair) for pair in zip(values[1::2], values[2::2])]
            pen.polygon(corners, fill=fill)
            if color != fill:
                pen.line([*corners, corners[0]], fill=color, width=FINE, joint="curve")
        elif kind == "o":
            (x, y), across, down = points[0], values[2] * FINE, values[3] * TALL * FINE
            pen.ellipse((x - across, y - down, x + across, y + down), fill=fill, outline=color, width=FINE)
        elif kind != "Y":
            raise ValueError(command)
    return image


def picture(name):
    left, top, right, bottom = PARTS[name]
    image = draw(ripscrip.PICTURES[name]().commands)
    image = image.crop((left * FINE, round(top * TALL * FINE), right * FINE, round(bottom * TALL * FINE)))
    return image.resize((right - left, round((bottom - top) * TALL)), Image.LANCZOS)


def chart(image, colors):
    """The commonest colors, leaving out near copies, so small bright things keep theirs"""
    chosen = []
    for _, color in sorted(image.getcolors(1 << 24), reverse=True):
        if all(sum(abs(a - b) for a, b in zip(color, other)) > 24 for other in chosen):
            chosen.append(color)
        if len(chosen) == colors:
            break
    palette = Image.new("P", (1, 1))
    palette.putpalette([v for color in chosen for v in color] + list(chosen[0]) * (256 - len(chosen)))
    return palette


def sixel(image, colors=64):
    image = image.quantize(palette=chart(image, colors), dither=Image.Dither.NONE)
    palette, (width, height), data = image.getpalette(), image.size, image.load()
    out = [f'\x1bP0;1q"1;1;{width};{height}']
    for n in sorted({c for _, c in image.getcolors()}):
        out.append("#{};2;{};{};{}".format(n, *(round(v * 100 / 255) for v in palette[n * 3:n * 3 + 3])))
    for top in range(0, height, 6):
        band = {}
        for x in range(width):
            for bit in range(min(6, height - top)):
                band.setdefault(data[x, top + bit], [0] * width)[x] |= 1 << bit
        lines = []
        for n, cells in band.items():
            line, x = f"#{n}", 0
            while x < width:
                run = 1
                while x + run < width and cells[x + run] == cells[x]:
                    run += 1
                char = chr(63 + cells[x])
                if x + run < width or cells[x]:  # Nothing to draw at the end of the row
                    line += f"!{run}{char}" if run > 3 else char * run
                x += run
            lines.append(line)
        out.append("$".join(lines) + ("-" if top + 6 < height else ""))
    return "".join(out) + "\x1b\\"


if __name__ == "__main__":
    (ART / "sixel").mkdir(exist_ok=True)
    for name in PARTS:
        data = sixel(picture(name))
        (ART / "sixel" / f"{name}.six").write_bytes(data.encode("ascii"))
        print(name, len(data))
