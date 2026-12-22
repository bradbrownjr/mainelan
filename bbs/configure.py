#!/usr/bin/env python3
"""Apply MaineLAN's settings to a fresh Synchronet v3.21e install.

Run as the sbbs user with the BBS stopped: python3 configure.py /sbbs
Option names: wiki.synchro.net/config:sbbs.ini and the stock ctrl/*.ini files.
"""
from pathlib import Path
import re
import secrets
import shutil
import sys

BOARDS = [
    ("NOTICES", "Notices", "SYSOP"),
    ("GENERAL", "General", ""),
    ("INTRO", "Introductions", ""),
    ("RADIO", "Radio & Mesh", ""),
    ("RETRO", "Retro Computing", ""),
    ("MAINE", "Maine", ""),
]
# WS is the browser terminal. JSON is the local-only store TradeWars 2 uses.
# Everything else in services.ini stays off.
SERVICES = {"WS", "JSON"}
# Scheduled jobs that keep this board tidy. The rest contact other systems.
EVENTS = {"MSGMAINT", "DELFILES", "CHKSPACE"}


def split(text):
    """[(header line or "", [lines])]"""
    out = [("", [])]
    for line in text.splitlines():
        if line.startswith("["):
            out.append((line, []))
        else:
            out[-1][1].append(line)
    return out


def join(parts):
    return "\n".join(line for head, body in parts for line in ([head] if head else []) + body) + "\n"


def name(head):
    return head[1:].split("]", 1)[0] if head else ""


def put(parts, section, **values):
    body = next(b for h, b in parts if name(h) == section)
    for key, value in values.items():
        rx = re.compile(rf"^\s*{re.escape(key)}\s*=", re.IGNORECASE)
        spot = next((n for n, line in enumerate(body) if rx.match(line)), None)
        line = ("\t" if section else "") + f"{key}={value}"
        if spot is None:
            body.insert(0, line)
        else:
            body[spot] = line


def get(parts, section, key):
    body = next(b for h, b in parts if name(h) == section)
    return next(line.split("=", 1)[1].strip() for line in body if line.strip().startswith(key + "="))


def edit(path, change):
    backup = path.with_suffix(path.suffix + ".stock")
    if not backup.exists():
        shutil.copy2(path, backup)
    parts = split(path.read_text(encoding="latin-1"))
    parts = change(parts) or parts
    path.write_text(join(parts), encoding="latin-1")


def main_ini(parts):
    if get(parts, "", "password") == "SYSPASS":
        put(parts, "", password=secrets.token_hex(8).upper())
    put(parts, "", name="MaineLAN", qwk_id="MAINELAN", location="Maine", operator="Brad",
        min_password_length="8", autodel="0", new_install="false")
    # Ask new callers for a handle, a location and whether they have color.
    # No birth date, real name, phone, address or email (UQ_* in sbbsdefs.h).
    put(parts, "newuser", questions="0x170003")


def sbbs_ini(parts):
    put(parts, "BBS", Options="XTRN_MINIMIZED | ALLOW_SSH | NO_TELNET", SSHPort="2222",
        Pet40Port="0", Pet80Port="0", UseDOSemu="true", DOSemuPath="/usr/libexec/dosemu2/dosemu2.bin")
    put(parts, "Mail", AutoStart="false")
    put(parts, "FTP", AutoStart="false")
    put(parts, "Web", Options="NO_CGI | NO_HOST_LOOKUP")


def services_ini(parts):
    for head, _ in parts:
        if name(head):
            put(parts, name(head), Enabled="true" if name(head) in SERVICES else "false")


def msgs_ini(parts):
    model = next(b for h, b in parts if name(h) == "sub:Local:GENERAL")
    kept = [(h, b) for h, b in parts if not name(h).startswith(("sub:", "grp:", "qhub"))]
    group = next((h, b) for h, b in parts if name(h) == "grp:Local")
    put(parts, "grp:Local", description="MaineLAN")
    put(kept, "qwk", default_tagline="MaineLAN")
    subs = []
    for number, (code, short, post) in enumerate(BOARDS):
        row = [(f"[sub:Local:{code}]", list(model))]
        put(row, f"sub:Local:{code}", name=short, description=short,
            qwk_name=short[:10], post_ars=post, ptridx=number)
        subs += row
    return kept + [group] + subs


def xtrn_ini(parts):
    return [(h, b) for h, b in parts
            if not name(h).startswith("event:") or name(h)[6:] in EVENTS]


def main(base):
    ctrl = Path(base) / "ctrl"
    for file, change in (("main.ini", main_ini), ("sbbs.ini", sbbs_ini), ("services.ini", services_ini),
                         ("msgs.ini", msgs_ini), ("xtrn.ini", xtrn_ini)):
        edit(ctrl / file, change)
        print("Configured", file)


if __name__ == "__main__":
    main(sys.argv[1])
