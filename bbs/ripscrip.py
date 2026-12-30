"""Draw the BBS pictures in RIPscrip, the 1990s format for terminals that draw with lines and shapes.

RIPscrip 1.54: carl.gorringe.org/pub/code/javascript/RIPtermJS/docs/RIPscrip154.txt
The screen is 640 by 350 pixels, with 80 by 25 characters of 8 by 14 pixels over it. Terminals without
RIPscrip never see these. Shades between the 16 colors are dots of a color on black. sixel.py turns the
same drawings into pictures for terminals with sixel.
"""
BLACK, BLUE, GREEN, CYAN, RED, _, BROWN, GRAY, DARK, SKY, LIME, WATER, PINK, _, YELLOW, WHITE = range(16)
DIGITS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
# Full screen, 8 by 14 text. Menus end with this window still set, so other parts of the BBS fit too.
START = "!|*|w0000270O12\n"
# Buttons don't work until the scene ends. The spec says to send this three times in case of line noise.
END = "!|#|#|#\n"
# Eight rows of eight pixels
HALF, MOST = (0x55, 0xAA) * 4, (0x77, 0xFF, 0xDD, 0xFF) * 2
# The big letters, as strokes on a grid 20 high
LETTERS = {"M": (16, [[(0, 20), (0, 0), (8, 12), (16, 0), (16, 20)]]),
           "a": (11, [[(1, 7), (8, 7), (11, 10), (11, 20)], [(11, 13), (3, 13), (0, 16), (3, 20), (11, 19)]]),
           "i": (0, [[(0, 7), (0, 20)], [(0, 1), (0, 1)]]),
           "n": (11, [[(0, 7), (0, 20)], [(0, 9), (4, 7), (8, 7), (11, 10), (11, 20)]]),
           "e": (11, [[(0, 13), (11, 13), (11, 10), (8, 7), (3, 7), (0, 10), (0, 17), (3, 20), (10, 20)]]),
           "L": (11, [[(0, 0), (0, 20), (11, 20)]]),
           "A": (14, [[(0, 20), (7, 0), (14, 20)], [(3, 13), (11, 13)]]),
           "N": (14, [[(0, 20), (0, 0), (14, 20), (14, 0)]])}


def dots(level):
    """A shade with this many of every 16 dots filled, spread evenly (ordered dithering)"""
    order = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))
    return tuple(sum(17 << (3 - x) for x in range(4) if row[x] < level) for row in order) * 2


def mega(*values):
    """Two base-36 digits for each number"""
    values = [int(v) for v in values]
    if min(values) < 0:
        raise ValueError(f"RIPscrip has no negative numbers: {values}")
    return "".join(DIGITS[v // 36] + DIGITS[v % 36] for v in values)


class Picture:
    """Drawing commands, in order. Everything is kept inside the box given by left, top, right and bottom."""

    def __init__(self, left=0, top=0, right=639, bottom=349):
        self.commands = []
        self.left, self.top, self.right, self.bottom = left, top, right, bottom

    def add(self, command):
        self.commands.append("|" + command)

    def keep(self, points):
        return [v for x, y in points
                for v in (min(max(x, self.left), self.right), min(max(y, self.top), self.bottom))]

    def fill(self, color, shade=None):
        if shade:
            self.add("s" + mega(*shade, color))
        else:
            self.add("S" + mega(1, color))

    def shape(self, color, *points, edge=BLACK, shade=None):
        self.fill(color, shade)
        self.add("c" + mega(color if edge is None else edge))
        self.add("p" + mega(len(points), *self.keep(points)))

    def box(self, color, x0, y0, x1, y1, shade=None):
        self.fill(color, shade)
        self.add("B" + mega(*self.keep([(x0, y0), (x1, y1)])))

    def oval(self, color, x, y, across, down, edge=BLACK, shade=None):
        self.fill(color, shade)
        self.add("c" + mega(color if edge is None else edge))
        self.add("o" + mega(x, y, across, down))

    def lines(self, color, *ends, thick=1):
        self.add("c" + mega(color))
        self.add(f"=000000{mega(thick)}")
        for x0, y0, x1, y1 in ends:
            self.add("L" + mega(*self.keep([(x0, y0), (x1, y1)])))
        self.add("=00000001")

    def path(self, color, *points, thick=1):
        self.lines(color, *(a + b for a, b in zip(points, points[1:])), thick=thick)

    def stars(self, *places):
        self.lines(WHITE, *((x, y, x + 1, y) for x, y in places))

    def ripples(self, *places, color=SKY):
        self.lines(color, *((x, y, x + wide, y) for x, y, wide in places))

    def pine(self, x, foot, tall, far=False):
        """Ragged boughs, lit on the left. Far ones are one dark shape."""
        points = [(x, foot - tall)]
        for n in range(1, 6):
            y, half = foot - tall + n * tall * 9 // 50, tall * (n + 1) // 24
            points += [(x + half, y + tall // 30), (x + half // 2, y - tall // 60)]
        right = points[1:-1]
        points = points[:1] + right + [(2 * x - a, b) for a, b in reversed(right)]
        if far:
            self.shape(GREEN, *points, shade=HALF)
            return
        self.box(BROWN, x - tall // 45 - 1, foot - tall // 8, x + tall // 45 + 1, foot)
        self.shape(GREEN, *points)
        lit = [(x, foot - tall)] + [(x, foot - tall // 9)] + [(2 * x - a, b) for a, b in reversed(right)]
        self.shape(GREEN, *lit, edge=None)
        self.shape(GREEN, points[0], *right, (x, foot - tall // 9), shade=HALF)
        self.lines(LIME, *((x - tall * (n + 1) // 30, foot - tall + n * tall * 9 // 50,
                            x - tall * (n + 1) // 60, foot - tall + n * tall * 9 // 50 - tall // 40) for n in range(2, 6)))

    def house(self, x, foot, wide):
        """A log house with a stone chimney and lit windows"""
        half, wall = wide // 2, wide * 2 // 5
        chimney = x + half // 2
        self.shape(GRAY, (chimney, foot - wall), (chimney, foot - wall * 2 - 4), (chimney + wide // 8, foot - wall * 2 - 4),
                   (chimney + wide // 8, foot - wall))
        self.shape(RED, (x - half, foot), (x - half, foot - wall), (x, foot - wall * 2 + 4), (x + half, foot - wall),
                   (x + half, foot))
        self.lines(BLACK, *((x - half, y, x + half, y) for y in range(foot - wall + 5, foot, 5)))
        self.shape(DARK, (x - half - 8, foot - wall + 4), (x, foot - wall * 2 - 4), (x + half + 8, foot - wall + 4),
                   (x + half + 3, foot - wall + 9), (x, foot - wall * 2 + 5), (x - half - 3, foot - wall + 9))
        for left in (x - half * 3 // 5, x + half // 5):
            right, top, low = left + half * 2 // 5, foot - wall * 4 // 5, foot - wall // 4
            self.shape(YELLOW, (left, top), (right, top), (right, low), (left, low))
            self.lines(BLACK, ((left + right) // 2, top, (left + right) // 2, low), (left, foot - wall // 2, right, foot - wall // 2))

    def moon(self, x, y, across):
        self.oval(YELLOW, x, y, across, across * 3 // 4, edge=WHITE)
        for dx, dy, size in ((-8, -5, 5), (7, 2, 4), (-3, 8, 3)):
            self.oval(BROWN, x + dx * across // 25, y + dy * across // 25, size * across // 25, size * across // 35,
                      edge=BROWN, shade=HALF)

    def glow(self, x, top, bottom, wide):
        """The moon's path on the water"""
        spread = (6, 9, 5, 8, 4, 7, 3, 6, 9, 4)
        self.lines(YELLOW, *((x - wide * spread[n % 10] // 10, y, x + wide * spread[n % 7] // 10, y)
                             for n, y in enumerate(range(top, bottom, 5))), thick=3)

    def words(self, color, x, y, text):
        self.add("Y00000100")
        self.add("c" + mega(color))
        self.add("m" + mega(x, y))
        self.add("T" + text)

    def name(self, x, y, text="MaineLAN", scale=2.2, gap=17, weight=5):
        """Thick white letters with a dark edge"""
        strokes = []
        for letter in text:
            wide, paths = LETTERS[letter]
            strokes += [[(round(x + a * scale), round(y + b * scale * 0.9)) for a, b in path] for path in paths]
            x += wide * scale + gap
        for color, thick in ((BLUE, weight + 3), (WHITE, weight)):
            self.fill(color)
            self.add("c" + mega(color))
            for path in strokes:
                for (a, b), (c, d) in zip(path, path[1:]):
                    length = max(1, ((c - a) ** 2 + (d - b) ** 2) ** 0.5)
                    dx, dy = (d - b) / length * thick, (c - a) / length * thick * 0.75
                    if (a, b) != (c, d):
                        self.add("p" + mega(4, round(a + dx), round(b - dy), round(c + dx), round(d - dy),
                                            round(c - dx), round(d + dy), round(a - dx), round(b + dy)))
                for a, b in path:
                    self.add("o" + mega(a, b, thick, thick * 3 // 4))

    def frame(self):
        """A pine-board frame just outside the picture"""
        x0, y0, x1, y1, w = self.left, self.top, self.right, self.bottom, 9
        self.left, self.top, self.right, self.bottom = 0, 0, 639, 349
        for board in (((x0 - w, y0 - w), (x1 + w, y0 - w), (x1, y0), (x0, y0)), ((x0 - w, y1 + w), (x1 + w, y1 + w), (x1, y1), (x0, y1)),
                      ((x0 - w, y0 - w), (x0, y0), (x0, y1), (x0 - w, y1 + w)), ((x1 + w, y0 - w), (x1, y0), (x1, y1), (x1 + w, y1 + w))):
            self.shape(BROWN, *board)
        self.lines(YELLOW, (x0 - w + 1, y0 - w + 1, x1 + w - 1, y0 - w + 1), (x0 - w + 1, y0 - w + 1, x0 - w + 1, y1 + w - 1))
        self.lines(BLACK, *((a, y, a + 38, y) for n, y in enumerate((y0 - 6, y0 - 3, y1 + 4, y1 + 7))
                            for a in range(x0 + 6 + n * 9, x1 - 40, 57)))
        self.lines(BLACK, *((x, b, x, b + 26) for n, x in enumerate((x0 - 6, x0 - 3, x1 + 3, x1 + 6))
                            for b in range(y0 + 6 + n * 7, y1 - 28, 41)))

    def buttons(self, items, x=10, y=34, wide=300, step=28):
        """One button for each key. Clicking it sends the key."""
        self.add("Y00000100")
        # Flags: inverts when clicked, plain, raised edge, sends a key, label on the left
        self.add("1B" + mega(0, 0, 2) + "01DU" + mega(2, BLACK, DARK, WHITE, DARK, GRAY, 0, 8, RED, GRAY) + "000000")
        for key, words in items:
            self.add("1U" + mega(x, y, x + wide, y + 19, ord(key)) + "00" + f"<>{key}  {words}<>{key}")
            y += step

    def text(self):
        lines, line = [], "!"
        for command in self.commands:
            if len(line) + len(command) > 76 and line != "!":
                lines.append(line)
                line = "!"
            line += command
        return "\n".join(lines + [line]) + "\n"


def night(p, top, bottom):
    """A sky that lightens toward the hills"""
    for n in range(1, 11):
        p.box(BLUE, p.left, top + (bottom - top) * n // 11, p.right, top + (bottom - top) * (n + 1) // 11, shade=dots(n))


def login():
    p = Picture(bottom=265)
    night(p, 0, 170)
    p.stars((30, 90), (130, 20), (505, 20), (606, 38), (480, 84), (150, 74), (570, 14), (225, 8), (420, 10), (20, 14), (340, 90))
    p.moon(78, 42, 30)
    p.shape(BLUE, (0, 182), (0, 146), (70, 132), (130, 116), (190, 130), (250, 104), (330, 134), (390, 114), (450, 126),
            (540, 148), (639, 140), (639, 182), shade=MOST)
    p.path(SKY, (130, 116), (190, 130), (250, 104), (330, 134), (390, 114), (450, 126))
    p.shape(GREEN, (0, 184), (0, 166), (60, 160), (150, 168), (300, 170), (420, 164), (470, 172), (639, 160), (639, 184),
            shade=HALF)
    for n, x in enumerate(range(110, 470, 13)):
        p.pine(x, 184, 20 + n * 7 % 13, far=True)
    p.box(BLUE, 0, 184, 639, 265)
    p.box(BLUE, 0, 184, 639, 194, shade=HALF)
    p.glow(78, 196, 262, 20)
    p.shape(GRAY, (0, 200), (0, 180), (40, 176), (104, 184), (128, 192), (70, 200))
    p.shape(GRAY, (430, 192), (470, 178), (560, 172), (639, 172), (639, 210), (520, 204))
    p.shape(DARK, (430, 192), (520, 204), (639, 210), (639, 196), (540, 194))
    p.shape(GREEN, (446, 184), (500, 170), (639, 162), (639, 184), (560, 188))
    p.pine(582, 176, 136)
    for x, foot, tall in ((622, 180, 104), (492, 176, 84), (464, 182, 60), (18, 182, 124), (56, 184, 90), (92, 186, 58)):
        p.pine(x, foot, tall)
    p.house(540, 184, 72)
    p.shape(BROWN, (402, 194), (480, 188), (486, 192), (408, 199))
    p.lines(BROWN, (410, 199, 410, 212), (440, 196, 440, 209), (470, 193, 470, 206), thick=3)
    p.lines(BLACK, *((x, 194 - (x - 402) // 13, x + 6, 198 - (x - 402) // 13) for x in range(414, 480, 12)))
    p.lines(YELLOW, *((x - w, y, x + w, y) for x in (526, 554) for y, w in ((214, 7), (219, 4), (225, 8), (231, 5), (238, 3))))
    p.ripples((130, 204, 46), (210, 214, 60), (320, 206, 50), (350, 224, 40), (150, 236, 38), (260, 246, 66), (420, 240, 48),
              (590, 222, 40), (480, 256, 60), (2, 226, 34), (120, 258, 44), (350, 258, 36), (580, 248, 50))
    p.name(166, 26)
    p.words(WATER, 188, 82, "Built in Maine, open to everyone.")
    return p


def main():
    p = Picture(bottom=83)
    night(p, 0, 58)
    p.stars((30, 30), (140, 12), (505, 10), (612, 24), (466, 34), (150, 40), (560, 6), (20, 8))
    p.moon(84, 20, 17)
    p.shape(BLUE, (0, 60), (0, 46), (80, 36), (150, 46), (230, 30), (320, 46), (410, 32), (480, 44), (560, 36), (639, 44), (639, 60),
            shade=MOST)
    p.shape(GREEN, (0, 62), (0, 54), (200, 57), (420, 56), (639, 52), (639, 62), shade=HALF)
    for n, x in enumerate(range(130, 500, 12)):
        p.pine(x, 62, 14 + n * 7 % 9, far=True)
    p.box(BLUE, 0, 62, 639, 83)
    p.glow(84, 65, 82, 12)
    p.shape(GRAY, (470, 65), (500, 60), (639, 58), (639, 74), (540, 70))
    p.shape(GREEN, (482, 63), (520, 57), (639, 54), (639, 64), (560, 66))
    for x, foot, tall in ((16, 64, 52), (40, 65, 38), (118, 64, 26), (528, 62, 44), (504, 63, 28), (622, 62, 50), (606, 63, 36)):
        p.pine(x, foot, tall)
    p.house(568, 64, 40)
    p.shape(RED, (356, 66), (368, 71), (424, 71), (436, 66), (430, 76), (418, 79), (374, 79), (362, 76))
    p.ripples((130, 68, 40), (210, 74, 60), (300, 70, 40), (170, 80, 50), (450, 78, 60), (280, 81, 50), (580, 80, 40), (4, 74, 30))
    p.name(214, 12, scale=1.35, gap=11, weight=3)
    return p


def games():
    p = Picture(bottom=111)
    night(p, 0, 84)
    p.stars((60, 70), (170, 8), (250, 66), (320, 10), (400, 60), (612, 16), (584, 40), (120, 84), (350, 78), (20, 6))
    p.shape(YELLOW, (482, 26), (0, 4), (0, 62), (482, 32), edge=None, shade=HALF)
    p.shape(YELLOW, (482, 27), (0, 18), (0, 48), (482, 31), edge=None)
    p.box(BLUE, 0, 84, 639, 111)
    p.shape(GRAY, (392, 111), (404, 98), (432, 90), (456, 80), (520, 76), (639, 82), (639, 111))
    p.shape(DARK, (392, 111), (404, 98), (450, 94), (540, 97), (590, 92), (639, 97), (639, 111))
    p.path(BLACK, (456, 80), (470, 95), (464, 111))
    p.path(BLACK, (540, 78), (532, 97), (544, 111))
    p.path(BLACK, (610, 80), (600, 94), (612, 111))
    p.shape(WHITE, (474, 80), (481, 38), (503, 38), (510, 80))
    p.shape(GRAY, (498, 38), (503, 38), (510, 80), (501, 80))
    p.shape(RED, (478, 56), (480, 47), (504, 47), (506, 56))
    p.shape(RED, (475, 74), (477, 65), (507, 65), (509, 74))
    p.shape(DARK, (476, 35), (508, 35), (508, 39), (476, 39))
    p.shape(YELLOW, (482, 20), (502, 20), (502, 35), (482, 35))
    p.lines(BLACK, (489, 20, 489, 35), (496, 20, 496, 35))
    p.shape(RED, (478, 20), (492, 8), (506, 20))
    p.lines(GRAY, (492, 4, 492, 9), thick=3)
    p.pine(612, 84, 66)
    p.pine(634, 86, 48)
    p.house(560, 84, 44)
    for x, y, wide in ((366, 108, 36), (384, 100, 26)):
        p.path(WHITE, (x, y), (x + wide // 4, y - 4), (x + wide // 2, y), (x + wide * 3 // 4, y - 4), (x + wide, y), thick=3)
    p.ripples((20, 92, 50), (110, 98, 60), (220, 90, 44), (290, 104, 50), (40, 106, 40), (180, 108, 50), (330, 94, 30))
    return p


def harbor():
    """Over the games written here: a lobster boat heading out, and a log truck on the shore road"""
    p = Picture(bottom=111)
    night(p, 0, 64)
    p.stars((40, 12), (130, 26), (238, 8), (300, 24), (372, 10), (452, 20), (520, 6), (606, 14))
    p.oval(YELLOW, 214, 72, 26, 20, edge=YELLOW)
    p.shape(BLUE, (0, 74), (0, 56), (70, 48), (150, 60), (260, 64), (360, 58), (639, 50), (639, 74), shade=MOST)
    for n, x in enumerate(range(6, 150, 12)):
        p.pine(x, 74, 15 + n * 7 % 11, far=True)
    p.box(BLUE, 0, 74, 639, 111)
    p.glow(214, 77, 110, 22)
    # The shore, with a road along it
    p.shape(GREEN, (352, 76), (400, 66), (470, 62), (639, 60), (639, 84), (400, 84))
    for x, foot, tall in ((408, 70, 40), (432, 69, 54), (624, 66, 58), (604, 67, 42)):
        p.pine(x, foot, tall)
    p.shape(GRAY, (340, 100), (356, 82), (420, 76), (639, 74), (639, 111), (350, 111))
    p.shape(DARK, (340, 100), (350, 111), (639, 111), (639, 96), (520, 92), (400, 94))
    p.path(BLACK, (450, 93), (440, 102), (452, 111))
    p.path(BLACK, (560, 93), (572, 103), (566, 111))
    p.box(BLACK, 424, 78, 639, 82)
    # The log truck: logs, stakes, cab and wheels
    for y, first in ((70, 0), (63, 0), (56, 6)):
        p.shape(BROWN, (446 + first, y - 6), (552 - first, y - 6), (552 - first, y), (446 + first, y))
        p.oval(YELLOW, 446 + first, y - 3, 4, 3, edge=BROWN)
    p.lines(GRAY, *((x, 48, x, 72) for x in (460, 498, 538)), thick=3)
    p.box(GRAY, 442, 71, 566, 74)
    p.shape(RED, (558, 74), (558, 46), (578, 46), (584, 58), (600, 60), (602, 74))
    p.shape(WATER, (564, 57), (564, 50), (575, 50), (579, 57))
    p.box(YELLOW, 600, 64, 603, 68)
    for x in (456, 474, 526, 544, 588):
        p.oval(BLACK, x, 76, 8, 6, edge=DARK)
        p.oval(GRAY, x, 76, 3, 2, edge=GRAY)
    # The lobster boat, bow to the right
    p.shape(WHITE, (54, 82), (150, 82), (196, 74), (184, 98), (62, 98))
    p.shape(RED, (59, 94), (186, 94), (184, 99), (62, 99))
    p.path(BLUE, (54, 85), (150, 85), (193, 78))
    p.shape(WHITE, (108, 82), (108, 58), (142, 58), (150, 82))
    p.shape(GRAY, (102, 58), (104, 54), (146, 54), (148, 58))
    p.shape(YELLOW, (114, 74), (114, 63), (124, 63), (124, 74))
    p.shape(YELLOW, (129, 74), (129, 63), (139, 63), (143, 74))
    p.lines(GRAY, (118, 54, 118, 48), (136, 54, 136, 34), thick=3)
    p.oval(WHITE, 118, 45, 9, 4)
    for x, y in ((62, 81), (82, 81), (70, 71)):
        p.shape(YELLOW, (x, y), (x, y - 9), (x + 18, y - 9), (x + 18, y))
        p.lines(BROWN, (x + 6, y - 9, x + 6, y), (x + 12, y - 9, x + 12, y), (x, y - 5, x + 18, y - 5))
    for x, wide in ((40, 40), (24, 26), (196, 26)):
        p.path(WHITE, (x, 100), (x + wide // 4, 97), (x + wide // 2, 100), (x + wide * 3 // 4, 97), (x + wide, 100), thick=3)
    # Buoys
    for x, y, color in ((272, 96, RED), (314, 88, YELLOW)):
        p.lines(WHITE, (x, y - 14, x, y - 6), thick=3)
        p.shape(color, (x - 5, y - 6), (x + 5, y - 6), (x + 5, y + 3), (x, y + 7), (x - 5, y + 3))
    p.ripples((4, 90, 34), (90, 106, 60), (262, 104, 30), (300, 98, 34), (232, 86, 30), (6, 106, 40), (284, 80, 40), (170, 108, 30))
    return p


def mail():
    p = Picture(342, 34, 624, 284)
    night(p, 34, 214)
    p.stars((350, 130), (372, 60), (460, 44), (612, 56), (606, 150), (400, 42), (520, 48), (356, 178))
    p.moon(384, 78, 20)
    p.shape(BLUE, (342, 230), (342, 196), (390, 180), (440, 200), (500, 176), (570, 198), (624, 184), (624, 230), shade=MOST)
    p.shape(GREEN, (342, 284), (342, 226), (430, 216), (530, 220), (624, 212), (624, 284), shade=HALF)
    p.shape(GREEN, (342, 284), (342, 262), (430, 254), (540, 258), (624, 250), (624, 284))
    p.shape(BROWN, (490, 176), (512, 176), (512, 270), (490, 270))
    p.shape(BROWN, (504, 176), (512, 176), (512, 270), (504, 270), shade=HALF)
    p.lines(BLACK, (496, 180, 496, 236), (499, 206, 499, 266))
    p.shape(GRAY, (428, 172), (428, 110), (438, 88), (456, 78), (578, 78), (596, 88), (606, 110), (606, 172))
    p.shape(WHITE, (456, 80), (578, 80), (590, 86), (470, 86), edge=None)
    p.shape(DARK, (484, 171), (484, 150), (605, 150), (605, 171), edge=None, shade=HALF)
    p.shape(GRAY, (428, 172), (428, 110), (434, 92), (448, 80), (464, 80), (478, 92), (484, 110), (484, 172))
    p.shape(BLACK, (434, 168), (434, 112), (440, 96), (451, 86), (462, 86), (473, 96), (478, 112), (478, 168))
    p.shape(GRAY, (428, 172), (484, 172), (468, 198), (408, 198))
    p.path(WHITE, (430, 174), (481, 174), (466, 196))
    p.shape(YELLOW, (404, 170), (404, 124), (474, 116), (474, 162))
    p.shape(WHITE, (398, 174), (398, 126), (470, 126), (470, 174))
    p.path(DARK, (398, 174), (424, 148), (434, 156), (444, 148), (470, 174))
    p.path(BLACK, (398, 126), (434, 156), (470, 126))
    p.shape(RED, (456, 130), (466, 130), (466, 140), (456, 140))
    p.shape(RED, (534, 146), (534, 56), (572, 56), (572, 80), (541, 80), (541, 146))
    p.lines(PINK, (536, 58, 570, 58), (536, 58, 536, 144))
    p.oval(YELLOW, 538, 144, 7, 5)
    p.words(WHITE, 512, 157, "MAINELAN")
    p.lines(LIME, *((x, 270 - x % 5, x + lean, 270 - x % 5 - tall) for x, lean, tall in
                    zip(range(346, 622, 9), (-4, 3, 5, -3, 2) * 7, (12, 20, 9, 16, 23, 11, 18) * 5)))
    for x, y in ((364, 262), (404, 272), (566, 264), (598, 274), (458, 276)):
        p.lines(LIME, (x, y, x, y + 12))
        p.oval(WHITE, x, y, 5, 4)
        p.oval(YELLOW, x, y, 2, 1, edge=YELLOW)
    p.frame()
    return p


def chat():
    p = Picture(342, 34, 624, 284)
    night(p, 34, 200)
    p.stars((350, 130), (380, 50), (460, 44), (612, 56), (594, 90), (420, 80), (560, 44), (360, 88))
    for n, x in enumerate(range(350, 624, 15)):
        p.pine(x, 216, 34 + n * 11 % 23, far=True)
    p.box(BLUE, 342, 204, 624, 226)
    p.ripples((360, 212, 40), (430, 218, 30), (548, 210, 44), (580, 220, 30))
    p.pine(356, 236, 150)
    p.pine(612, 236, 164)
    p.shape(GREEN, (342, 284), (342, 230), (420, 224), (540, 224), (624, 230), (624, 284), shade=HALF)
    p.oval(BROWN, 483, 262, 96, 20, edge=BROWN, shade=HALF)
    for side in (-1, 1):
        def at(*points):
            return [(483 + side * x, y) for x, y in points]
        p.shape(RED, *at((100, 230), (112, 272), (122, 272), (112, 228)))
        for n in range(4):
            x = 126 - n * 9
            p.shape(RED, *at((x, 164 - (n in (1, 2)) * 5), (x - 9, 164 - (n in (1, 2)) * 5), (x - 27, 236), (x - 18, 238)))
        p.shape(RED, *at((102, 230), (56, 222), (52, 229), (100, 242)))
        p.lines(BLACK, tuple(v for point in at((74, 226), (72, 233)) for v in point), tuple(v for point in at((88, 229), (86, 237)) for v in point))
        p.shape(RED, *at((66, 206), (57, 206), (55, 274), (64, 274)))
        p.shape(RED, *at((116, 206), (52, 200), (50, 206), (114, 213)))
        p.path(PINK, *at((114, 207), (53, 201)))
    for x, y in ((432, 268), (452, 275), (474, 279), (497, 279), (518, 275), (536, 268)):
        p.oval(GRAY, x, y, 11, 6)
        p.lines(WHITE, (x - 5, y - 3, x + 3, y - 4))
    p.shape(BROWN, (440, 268), (436, 258), (516, 238), (524, 248))
    p.shape(BROWN, (526, 268), (530, 258), (450, 238), (442, 248))
    p.oval(YELLOW, 438, 263, 6, 5)
    p.oval(YELLOW, 528, 263, 6, 5)
    p.shape(RED, (448, 254), (436, 226), (446, 190), (456, 206), (460, 160), (474, 184), (486, 112), (500, 174), (510, 160),
            (514, 204), (526, 188), (530, 226), (518, 254))
    p.shape(PINK, (454, 254), (446, 226), (456, 210), (466, 218), (470, 178), (482, 192), (488, 146), (500, 198), (508, 188),
            (516, 224), (511, 254), edge=None)
    p.shape(YELLOW, (460, 254), (455, 230), (468, 226), (474, 200), (483, 212), (489, 178), (498, 216), (508, 218), (505, 254), edge=None)
    p.shape(WHITE, (472, 254), (470, 238), (480, 232), (484, 216), (492, 232), (498, 240), (492, 254), edge=None)
    p.lines(YELLOW, *((x, y, x + 1, y) for x, y in ((474, 96), (496, 82), (462, 70), (508, 108), (450, 112), (486, 60), (520, 132))))
    p.frame()
    return p


def logoff():
    p = Picture(bottom=251)
    night(p, 0, 112)
    p.stars((60, 20), (170, 34), (330, 14), (420, 26), (540, 18), (610, 40), (230, 50), (480, 44))
    p.moon(262, 40, 24)
    p.shape(BLUE, (0, 116), (0, 80), (80, 62), (160, 78), (240, 48), (330, 84), (420, 58), (520, 84), (600, 60), (639, 70),
            (639, 116), shade=MOST)
    p.shape(GREEN, (0, 118), (0, 100), (120, 104), (320, 106), (520, 102), (639, 98), (639, 118), shade=HALF)
    for n, x in enumerate(range(100, 550, 12)):
        p.pine(x, 118, 18 + n * 7 % 14, far=True)
    for x, tall in ((74, 62), (16, 96), (46, 76), (560, 58), (622, 100), (592, 78)):
        p.pine(x, 120, tall)
    p.box(BLUE, 0, 118, 639, 251)
    p.box(BLUE, 0, 118, 639, 126, shade=HALF)
    p.glow(262, 130, 190, 14)
    p.shape(RED, (48, 132), (74, 146), (216, 146), (242, 132), (236, 160), (212, 174), (80, 174), (56, 160))
    p.shape(RED, (55, 158), (237, 158), (212, 174), (80, 174), shade=HALF)
    p.path(YELLOW, (50, 134), (74, 147), (216, 147), (240, 134))
    p.shape(BROWN, (104, 146), (114, 146), (114, 151), (104, 151))
    p.shape(BROWN, (176, 146), (186, 146), (186, 151), (176, 151))
    p.shape(BROWN, (150, 150), (186, 122), (189, 125), (153, 153))
    p.oval(BROWN, 191, 119, 8, 5)
    # The loon
    p.shape(BLACK, (356, 224), (344, 206), (350, 190), (378, 178), (430, 170), (500, 174), (556, 188), (596, 208), (560, 224), (440, 232),
            edge=SKY)
    p.shape(WHITE, (354, 222), (342, 204), (350, 186), (374, 176), (388, 190), (384, 208), (408, 228), (370, 228))
    p.lines(BLACK, *((x, 182 + (x - 352) // 6, x + 14, 176 + (x - 352) // 4) for x in range(352, 378, 5)))
    p.shape(BLACK, (350, 186), (352, 160), (342, 146), (348, 126), (366, 114), (390, 116), (404, 130), (402, 150), (392, 164), (394, 186),
            (374, 180), edge=GREEN)
    p.shape(GREEN, (352, 128), (366, 118), (388, 120), (376, 126), (362, 134), edge=None, shade=HALF)
    p.shape(DARK, (346, 130), (292, 146), (346, 147), edge=GRAY)
    p.lines(BLACK, (300, 144, 346, 139))
    p.shape(WHITE, (354, 162), (391, 164), (393, 178), (352, 176))
    p.lines(BLACK, *((x, 163, x, 178) for x in range(358, 392, 5)))
    p.oval(RED, 366, 132, 5, 4, edge=PINK)
    p.oval(BLACK, 366, 132, 2, 1)
    for n, y in enumerate((180, 186, 192, 198, 204, 210)):
        p.lines(WHITE, *((x, y, x + 3, y) for x in range(404 + n % 2 * 6, 516 + n * 9, 12)), thick=3)
    p.shape(WHITE, (420, 226), (560, 219), (548, 225), (440, 231), edge=None)
    p.ripples((250, 136, 40), (300, 160, 34), (440, 140, 60), (560, 150, 50), (40, 190, 60), (150, 200, 70), (250, 226, 60),
              (330, 238, 260), (360, 246, 180), (600, 220, 36), (30, 232, 50), (90, 180, 110), (200, 246, 60), (560, 172, 50))
    return p


PICTURES = {"login": login, "main": main, "games": games, "harbor": harbor, "mail": mail, "chat": chat, "logoff": logoff}
MAIN = [("N", "New messages"), ("J", "Jump to another board"), ("R", "Read this board"), ("P", "Post a message"),
        ("F", "Find text in messages"), ("G", "Our story, news and guides"), ("I", "About this BBS"),
        ("T", "Files to download")]
MAIN_RIGHT = [("E", "Mail"), ("C", "Chat"), ("W", "Who's online"), ("U", "Members"), ("X", "Apps & Games"), ("D", "Your settings"),
              ("O", "Log off")]
MAIL = [("R", "Read your mail"), ("U", "Read unread mail only"), ("S", "Write to a member"), ("F", "Write to the sysop"),
        ("K", "Review mail you've sent"), ("Q", "Back to the main menu")]
FILES = [("L", "List the files"), ("E", "Read more about a file"), ("D", "Download a file"), ("N", "See what's new"),
         ("F", "Find words in descriptions"), ("Q", "Back to the main menu")]
CHAT = [("J", "Join the group chat"), ("R", "IRC, with people outside too"), ("P", "Chat with one caller"),
        ("C", "Page the sysop"), ("I", "Message someone on another BBS"), ("F", "Look up someone on another BBS"),
        ("D", "Let others page you: @PAGER@"), ("Q", "Back to the main menu")]


def screen(name, row, text="", *buttons):
    """A whole screen: the picture, its buttons, then the text starting on this row"""
    picture = PICTURES[name]()
    for items, places in buttons:
        picture.buttons(items, **places)
    return START + picture.text() + END + f"@GOTOXY:1,{row}@" + text + "@RESETPAUSE@"


def screens(login_text, status, logoff_text, sections_text, ours_text):
    """{file name: contents}, for the text folder in mods/. The texts come from the other screens."""
    def title(words, right=""):
        return "@GOTOXY:1,1@{n}{4}{h}{w}" + f"  {words:<{75 - len(right)}}" + "{c}" + right + "  {n}@GOTOXY:1,23@"

    places = {"y": 106, "step": 25, "wide": 300}
    return {
        "answer.rip": "@RESETPAUSE@\n" + screen("login", 20, login_text),
        "menu/main.rip": screen("main", 7, status + "@GOTOXY:1,23@", (MAIN, {"x": 10, **places}), (MAIN_RIGHT, {"x": 328, **places})),
        "menu/e-mail.rip": screen("mail", 1, title("Mail", "Between members of this BBS"), (MAIL, {})),
        "menu/chat.rip": screen("chat", 1, title("Chat"), (CHAT, {})),
        "menu/transfer.rip": screen("games", 9, "{n}{4}{h}{w}" + f"  {'Files':<57}" + "{c}Free to download  {n}@GOTOXY:45,11@Big files are faster from a"
                                    "@GOTOXY:45,12@web browser: bbs.mainelan.net,@GOTOXY:45,13@under Files.@GOTOXY:1,23@",
                                    (FILES, {"y": 134, "step": 28})),
        "menu/logoff.rip": screen("logoff", 19, logoff_text),
        "menu/xtrn_head.rip": screen("games", 9),
        "menu/xtrn_sec_head.rip": screen("games", 9, sections_text),
        "menu/xtrnmainelan_head.rip": screen("harbor", 9, ours_text),
    }
