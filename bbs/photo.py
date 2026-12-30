#!/usr/bin/env python3
"""Turn a photo into the two pictures a day in holidays.toml needs: python3 bbs/photo.py PHOTO NAME [option=value ...]

It writes art/holidays/blocks/NAME.txt and art/holidays/rip/NAME.txt. It needs Pillow, which the BBS doesn't have.
Options: box=left,top,right,bottom crops (0 to 1), gray=1 for black and white photos, gamma=1.5 to brighten,
color=1.9 for stronger or weaker color, pad=white to fit the whole photo in with that color around it.
"""
import sys
from pathlib import Path

from PIL import Image, ImageEnhance, ImageFilter, ImageOps

ART = Path(__file__).resolve().parent / "art" / "holidays"
COLORS = {".": (0, 0, 0), "b": (0, 0, 170), "g": (0, 170, 0), "c": (0, 170, 170), "r": (170, 0, 0), "m": (170, 0, 170),
          "n": (170, 85, 0), "w": (170, 170, 170), "k": (85, 85, 85), "B": (85, 85, 255), "G": (85, 255, 85), "C": (85, 255, 255),
          "R": (255, 85, 85), "M": (255, 85, 255), "Y": (255, 255, 85), "W": (255, 255, 255)}
DARK = ".brgnmcw"  # Only these can be a background, as in art.py.
SPREAD = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))


def split(color):
    """Brightness, then how blue and how red. Matching these keeps greens and blues from turning gray."""
    bright = 0.3 * color[0] + 0.59 * color[1] + 0.11 * color[2]
    return bright, (color[2] - bright) * 0.56, (color[0] - bright) * 0.71


def letters(photo, wide, tall, spread, blocks, box="0,0,1,1", gray=False, gamma=1, color=1.9, pad=None):
    left, top, right, bottom = (float(v) for v in box.split(","))
    photo = photo.crop((int(left * photo.width), int(top * photo.height), int(right * photo.width), int(bottom * photo.height)))
    photo = ImageOps.autocontrast(photo, cutoff=1).point(lambda v: round(255 * (v / 255) ** (1 / float(gamma))))
    size = (352, 352)
    photo = (ImageOps.pad(photo, size, Image.LANCZOS, color=pad) if pad else
             ImageOps.fit(photo, size, Image.LANCZOS, centering=(0.5, 0.35)))
    photo = ImageEnhance.Contrast(ImageEnhance.Color(photo).enhance(0 if gray else float(color))).enhance(1.15)
    photo = photo.resize((wide, tall), Image.BOX).filter(ImageFilter.UnsharpMask(1, 90, 0))
    choices = {k: split(v) for k, v in COLORS.items() if not gray or k in ".kwW"}

    def miss(pixel, letter):
        a, b = pixel, choices[letter]
        return (a[0] - b[0]) ** 2 + 2.6 * ((a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2)

    pixels = [[split([v + (SPREAD[y % 4][x % 4] / 15 - 0.5) * spread for v in photo.getpixel((x, y))]) for x in range(wide)]
              for y in range(tall)]
    grid = [[min(choices, key=lambda k: miss(p, k)) for p in row] for row in pixels]
    if blocks:  # Two bright colors can't share a character, so use the closest pair that can.
        dark = [k for k in choices if k in DARK]
        for y in range(0, tall, 2):
            for x in range(wide):
                a, b, p, q = grid[y][x], grid[y + 1][x], pixels[y][x], pixels[y + 1][x]
                if a != b and a not in DARK and b not in DARK:
                    pairs = [(a, k) for k in dark] + [(k, b) for k in dark] + [(a, a), (b, b)]
                    grid[y][x], grid[y + 1][x] = min(pairs, key=lambda pair: miss(p, pair[0]) + miss(q, pair[1]))
    return "".join("".join(row) + "\n" for row in grid)


if __name__ == "__main__":
    source, name, *options = sys.argv[1:]
    options = dict(option.split("=", 1) for option in options)
    picture = Image.open(source).convert("RGB")
    (ART / "blocks" / f"{name}.txt").write_text(letters(picture, 44, 44, 26, True, **options))
    (ART / "rip" / f"{name}.txt").write_text(letters(picture, 88, 77, 20, False, **options))
