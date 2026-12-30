#!/usr/bin/env python3
"""Work out the holiday calendar and lay out the screen for each day in holidays.toml.

configure.py installs the screens, and mods/holiday.js shows the ones for today. Print the calendar for a year
with: python3 bbs/holidays.py 2027
gopher/build.py sends the names and dates to the gateway's home page.
Days are the holiday itself, not the day off work. A week or month shows on its first day. If something else is
that day, it moves to the next free one.
"""
import calendar
import json
import re
import sys
import textwrap
import tomllib
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
ART = HERE / "art" / "holidays"
MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split()
WEEKDAYS = "mon tue wed thu fri sat sun".split()
ONE = timedelta(1)
WIDE, TEXT = 47, 33  # The column the text starts in, and how wide it is


def load():
    return tomllib.loads((HERE / "holidays.toml").read_text(encoding="utf-8"))


def month(name):
    return MONTHS.index(name) + 1


def easter(year):
    """The anonymous Gregorian method: en.wikipedia.org/wiki/Date_of_Easter"""
    a, b, c = year % 19, year // 100, year % 100
    d, e, f = b // 4, b % 4, (b + 8) // 25
    h = (19 * a + b - d - (b - f + 1) // 3 + 15) % 30
    k = (32 + 2 * e + 2 * (c // 4) - h - c % 4) % 7
    m = (a + 11 * h + 22 * k) // 451
    n = h + k - 7 * m + 114
    return date(year, n // 31, n % 31 + 1)


def orthodox_easter(year):
    """Meeus's Julian method. The Julian calendar is 13 days behind until 2100."""
    d = (19 * (year % 19) + 15) % 30
    e = (2 * (year % 4) + 4 * (year % 7) - d + 34) % 7
    return date(year, (d + e + 114) // 31, (d + e + 114) % 31 + 1) + timedelta(13)


def rosh_hashanah(year):
    """Hebrew calendar arithmetic: en.wikipedia.org/wiki/Hebrew_calendar. Checked against hebcal.com for 2026 to 2046."""
    def days(hebrew):
        months = (235 * hebrew - 234) // 19
        parts = 12084 + 13753 * months
        count = months * 29 + parts // 25920
        return count + 1 if 3 * (count + 1) % 7 < 3 else count

    before, start, after = (days(year + 3761 + n) for n in (-1, 0, 1))
    late = 2 if after - start == 356 else 1 if start - before == 382 else 0
    return date.fromordinal(start + late - 1373427)


def hebrew(name, year):
    """The first full day. These holidays begin at sundown the evening before."""
    rosh = rosh_hashanah(year)
    if name == "rosh":
        return rosh
    if name == "passover":
        return rosh - ONE * 163
    long_fall = (rosh_hashanah(year + 1) - rosh).days % 10 == 5  # The second month has 30 days in some years.
    return rosh + ONE * (84 if long_fall else 83)


def nth(year, words):
    """3rd mon jan, or last sat jun"""
    which, weekday, name = words
    number, wanted = month(name), WEEKDAYS.index(weekday)
    days = [date(year, number, d) for d in range(1, calendar.monthrange(year, number)[1] + 1)]
    days = [d for d in days if d.weekday() == wanted]
    return days[-1] if which == "last" else days[int(which[0]) - 1]


def span(first, days):
    return [first + ONE * n for n in range(days)]


def dates(rule, year):
    """The days a rule covers. One day has one, and a week or month has all of them. Weeks start on Sunday."""
    if isinstance(rule, list):  # Dates from a published calendar
        return [[d] for d in rule if d.year == year]
    found = []
    for part in rule.split(", "):
        words = part.split()
        if words[0] == "easter":
            found.append([easter(year) + ONE * int(words[1] if len(words) > 1 else 0)])
        elif words[0] in ("rosh", "passover", "hanukkah"):
            found.append([hebrew(words[0], year) + ONE * int(words[1] if len(words) > 1 else 0)])
        elif words[0] == "orthodox":
            found.append([orthodox_easter(year)])
        elif words[0] == "month":
            found.append(span(date(year, month(words[1]), 1), calendar.monthrange(year, month(words[1]))[1]))
        elif words[:2] == ["week", "of"]:
            day = date(year, month(words[2]), int(words[3]))
            found.append(span(day - ONE * ((day.weekday() + 1) % 7), 7))
        elif words[0] == "week":  # The nth full week, or the last one
            number = month(words[2])
            weeks = [span(date(year, number, d), 7) for d in range(1, calendar.monthrange(year, number)[1] - 5)]
            weeks = [w for w in weeks if w[0].weekday() == 6]
            found.append(weeks[-1] if words[1] == "last" else weeks[int(words[1]) - 1])
        elif words[0] == "days":
            first, last = int(words[2]), int(words[3])
            found.append(span(date(year, month(words[1]), first), last - first + 1))
        elif words[0] in ("before", "after"):  # before 2 last mon may: two days before that Monday
            day = dates(" ".join(words[2:]), year)[0][0]
            found.append([day + ONE * int(words[1]) * (1 if words[0] == "after" else -1)])
        elif words[0] in MONTHS:
            found.append([date(year, month(words[0]), int(words[1]))])
        else:
            found.append([nth(year, words)])
    return found


def schedule(days, year):
    """{date: [names]}. Shorter events get their place first, then weeks, then months."""
    events = [(len(run), name, run) for name, day in days.items() for run in dates(day["when"], year)
              if run[0].year >= day.get("since", 0)]
    out = {}
    for length, name, run in sorted(events, key=lambda event: event[0]):
        free = [d for d in run if d not in out]
        out.setdefault(run[0] if length == 1 or not free else free[0], []).append(name)
    return dict(sorted(out.items()))


def ascii_marks(text):
    """The BBS character set has no curly quotes or long dashes."""
    for fancy, plain in {"\u2013": "-", "\u2014": "-", "\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"'}.items():
        text = text.replace(fancy, plain)
    return text


def words(day, width):
    """[(color code, line)]: the name, what it's about, the quote and where the picture came from"""
    def wrap(color, text):
        # A year is four characters, and its code is longer.
        text = re.sub(r"@JS:(\w+)@", lambda m: {"year": "YYYY", "next": "NNNN", "age": "AAAAAAA"}[m[1]], ascii_marks(text))
        lines = textwrap.wrap(text, width)
        return [(color, re.sub("YYYY|NNNN|AAAAAAA", lambda m: {"Y": "@JS:year@", "N": "@JS:next@", "A": "@JS:age@"}[m[0][0]], line))
                for line in lines]

    out = wrap("{h}{w}", day["title"]) + wrap("{h}{c}", day["brief"])
    if "quote" in day:
        quote = day["quote"].strip()
        lead = "" if quote[0].isupper() or quote[0] == "[" else "... "
        tail = "" if quote[-1] in '."' else " ..."
        inner = ascii_marks(quote).replace('"', "'")
        said, by = f'"{lead}{inner}{tail}"', f"- Wikipedia, {day['article']} (CC BY-SA 4.0)"
        if day.get("wide"):
            out += wrap("{n}", f"{said} {by}")
        else:
            out += [("", "")] + wrap("{n}", said) + wrap("{n}{c}", by)
    if "source" in day:
        credit = f"after {day['artist']}, " if "artist" in day else ""
        out += [("", "")] + wrap("{n}{c}", f"Picture: {day['shows'] + ', ' if 'shows' in day else ''}{credit}{day['license']}, Wikimedia Commons")
    return out


def pixels(folder, name):
    return (ART / folder / f"{name}.txt").read_text(encoding="ascii").splitlines()


def bars(rows, size=4):
    """RIPscrip bars for a picture, grouped by color. Each letter is a square of dots."""
    from ripscrip import mega
    todo = {}
    for y, row in enumerate(rows):
        for run in re.finditer(r"(.)\1*", row):
            todo.setdefault(run[1], {})[y, run.start(), run.end()] = True
    out = []
    for letter, runs in todo.items():
        if letter == ".":
            continue
        out.append("S" + mega(1, ".bgcrmnwkBGCRMYW".index(letter)))
        for y, left, right in sorted(runs):
            if not runs.pop((y, left, right), None):
                continue
            low = y + 1
            while runs.pop((low, left, right), None):  # The same run on the next row joins this bar.
                low += 1
            out.append("B" + mega(left * size, y * size, right * size - 1, low * size - 1))
    return out


def build(days=None):
    """{file name: screen text}. NAME.msg has block art, NAME.rip has RIPscrip and NAME.asc has only the words."""
    import art
    import ripscrip
    out = {}
    for name, day in (days or load()).items():
        plain = [color + line for color, line in words(day, 78)]
        out[f"{name}.asc"] = "\n".join(plain) + "{n}\n"
        if day.get("wide"):  # A picture across the whole screen, with the words under it
            lines = [color + " " * ((79 - len(line)) // 2) + line for color, line in words({**day, "title": ""}, 77)]
            out[f"{name}.msg"] = "\n".join(art.rows(f"holidays/wide/{name}") + lines) + "{n}\n"
            continue
        side = words(day, TEXT)
        picture = art.rows(f"holidays/blocks/{name}")
        height = max(len(picture), len(side))
        side += [("", "")] * (height - len(side))
        picture += [""] * (height - len(picture))
        out[f"{name}.msg"] = "\n".join(p + (f"@POS:{WIDE}@{color}{line}" if line else "") for p, (color, line) in zip(picture, side)) + "{n}\n"
        scene = ripscrip.Picture()
        for command in bars(pixels("rip", name)):
            scene.add(command)
        text = "".join(f"@GOTOXY:{WIDE},{row}@{color}{line}" for row, (color, line) in enumerate(side, 1) if line)
        out[f"{name}.rip"] = ripscrip.START + scene.text() + ripscrip.END + text + f"{{n}}@GOTOXY:1,{height + 1}@"
    return out


def calendar_json(days=None, years=range(2026, 2047)):
    """{"2027-1-1": ["newyear"]}, for holiday.js"""
    days = days or load()
    return json.dumps({f"{d.year}-{d.month}-{d.day}": names for year in years for d, names in schedule(days, year).items()})


def names(days=None, years=range(2026, 2047)):
    """The name, short description and dates of each day, for the gateway's home page. The BBS's anniversary stays here."""
    days = {name: day for name, day in (days or load()).items() if name != "anniversary"}
    about = {name: [ascii_marks(day["title"]), re.sub(r"@JS:(\w+)@", r"{\1}", ascii_marks(day["brief"]))] for name, day in days.items()}
    return {"timezone": "America/New_York", "days": about, "calendar": json.loads(calendar_json(days, years))}


if __name__ == "__main__":
    known = load()
    for when, today in schedule(known, int(sys.argv[1])).items():
        print(when.strftime("%a %b %d"), "; ".join(known[name]["title"] for name in today))
