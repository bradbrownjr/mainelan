"""Clear out old BBS backups in the folder given. Leaves every other file alone.

Keeps the newest 14, and the newest from each of the last 14 days that have one, so a day of
updates with many backups doesn't push out the older days.
"""
from pathlib import Path
import re
import sys

KEEP = 14
NAME = re.compile(r"bbs-(\d{8})T\d{6}Z\.tar\.gz\.age")


def old(names, keep=KEEP):
    found = sorted((n for n in names if NAME.fullmatch(n)), reverse=True)
    days = {}
    for name in found:
        days.setdefault(NAME.fullmatch(name)[1], name)
    kept = {*found[:keep], *list(days.values())[:keep]}
    return [n for n in found if n not in kept]


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    for name in old(p.name for p in folder.iterdir() if p.is_file()):
        (folder / name).unlink()
        print("Deleted", name)
