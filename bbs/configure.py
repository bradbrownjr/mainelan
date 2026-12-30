#!/usr/bin/env python3
"""Apply MaineLAN's settings to Synchronet, after install.sh or upgrade.sh.

Run as the sbbs user with the BBS stopped: python3 configure.py /sbbs
With --screens it installs only the screens, pages and web files, and the BBS can stay up.
With --games it only sets up the lists of games and files. The BBS reads those when it starts.
Option names: wiki.synchro.net/config:sbbs.ini and the stock ctrl/*.ini files.
"""
from pathlib import Path
import re
import secrets
import shutil
import subprocess
import sys

BOARDS = [
    ("GENERAL", "General", ""),
    ("INTRO", "Introductions", ""),
    ("RADIO", "Radio & Mesh", ""),
    ("RETRO", "Retro Computing", ""),
    ("MAINE", "Maine", ""),
    # Last, so new callers start on a board where they can post.
    ("NOTICES", "Notices", "SYSOP"),
]
# What callers can download, by folder in data/dirs. Only the sysop adds files. ops/bbs_files.py keeps BBS current.
FILES = {"BBS": "BBS Software", "MEMBERS": "From Members"}
# WS is the browser terminal. JSON is the local-only store TradeWars 2 uses.
# Other boards use ActiveUser-UDP to see who is here before sending an instant message. The other -UDP
# versions stay off, since strangers can use them to flood people. Mail and BINKP need mail records and
# a network to join.
SERVICES = {"WS", "JSON", "Gopher", "NNTP", "NNTPS", "ActiveUser", "ActiveUser-UDP", "QOTD", "Finger", "MSP", "IRC", "Hotline", "Hotline-TRANS"}
# Scheduled jobs. GETIMLST fetches the list of boards that take instant messages, once a day.
# SQDAILY asks Space Quest 2112 to restock its planets before the day's first game.
EVENTS = {"MSGMAINT", "DELFILES", "CHKSPACE", "GETIMLST", "SQDAILY"}
# Callers who can be on at once, on the web terminal and SSH together. Past that, SSH hangs up.
LINES = 24
STORIES = {"zork1": "Zork I: The Great Underground Empire", "zork2": "Zork II: The Wizard of Frobozz",
           "zork3": "Zork III: The Dungeon Master"}

# Games written for MaineLAN, in their own section. A name can be 40 characters.
OURS = {"TELLIN": "Hahd Tellin - Run a lobster boat", "THEYA": "Can't Get Theya - Maine transport tycoon"}

# Text worlds elsewhere that callers can play from here, by Telnet. bbs/secure.sh opens these ports.
MUDS = {
    "3KDOMS": ("3Kingdoms", "3k.org:3000"),
    "AARDWOLF": ("Aardwolf", "aardmud.org:4000"),
    "ACHAEA": ("Achaea", "achaea.com:23"),
    "ALTERAEO": ("Alter Aeon", "alteraeon.com:3000"),
    "ARCTIC": ("ArcticMUD (Dragonlance)", "mud.arctic.org:2700"),
    "AVATAR": ("AVATAR", "avatar.outland.org:3000"),
    "BATMUD": ("BatMUD", "batmud.bat.org:23"),
    "DISCWRLD": ("Discworld (Terry Pratchett)", "discworld.starturtle.net:4242"),
    "GENESIS": ("Genesis (the first LPMud)", "genesismud.org:3011"),
    "LEGEND": ("LegendMUD", "legendmud.org:9999"),
    "MUME": ("MUME (Middle-earth)", "mume.org:4242"),
    "DESPAIR": ("Realms of Despair", "realmsofdespair.com:4000"),
}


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


def put_text(parts, section, **values):
    """Set options whose text has escape codes, which Synchronet reads only after a colon."""
    body = next(b for h, b in parts if name(h) == section)
    for key, value in values.items():
        body[:] = [line for line in body if not re.match(rf"\s*{key}\s*[:=]", line, re.IGNORECASE)]
        body.insert(0, f"\t{key}: " + color(value).replace("\x01", "\\x01"))


def get(parts, section, key, *default):
    body = next(b for h, b in parts if name(h) == section)
    return next((line.split("=", 1)[1].strip() for line in body if line.strip().startswith(key + "=")), *default)


def edit(path, change):
    backup = path.with_suffix(path.suffix + ".stock")
    if not backup.exists():
        shutil.copy2(path, backup)
    parts = split(path.read_text(encoding="latin-1"))
    parts = change(parts) or parts
    path.write_text(join(parts), encoding="latin-1")


def main_ini(parts):
    body = next(b for h, b in parts if name(h) == "node_dir")
    body[:] = [f"\t{n}=../node{n}/" for n in range(1, LINES + 1)] + [""]
    if get(parts, "", "password") == "SYSPASS":
        put(parts, "", password=secrets.token_hex(8).upper())
    put(parts, "", name="MaineLAN", qwk_id="MAINELAN", location="Maine", operator="Roen",
        min_password_length="8", autodel="0", new_install="false",
        max_getkey_inactivity="1h")
    # Ask new callers for a name or alias and a location, and keep their capitals.
    # No birth date, real name, phone, address or email (UQ_* in sbbsdefs.h).
    # Restriction M: no mail to outside systems.
    put(parts, "newuser", questions="0xf0003", restrictions="0x1000",
        settings="0x08026a10")  # detect the terminal, accept either backspace, no file scan
    # The stock setting writes a member's password to the system log when someone mistypes it.
    settings = int(get(parts, "", "settings"), 16)
    put(parts, "", settings=hex(settings & ~0x1000))


def proxies():
    """Who may say where a visitor comes from: the VM itself, for the browser terminal, and the HTTPS
    proxy, which runs on the VM's gateway."""
    route = subprocess.run(["ip", "route", "show", "default"], capture_output=True, text=True, check=True).stdout
    return "127.0.0.1," + route.split(" via ")[1].split()[0]


def sbbs_ini(parts):
    # SSH_ANYAUTH brings every caller to the BBS's own login prompt, which checks passwords and
    # offers New and Guest. Without it guests can't connect, and a mistyped name logs the password.
    put(parts, "BBS", LastNode=LINES)
    # Ten wrong passwords block an address for an hour. It's listed in text/ip.can meanwhile.
    put(parts, "Global", LoginAttemptFilterThreshold="10", LoginAttemptFilterDuration="1h")
    put(parts, "BBS", Options="XTRN_MINIMIZED | ALLOW_SSH | SSH_ANYAUTH | HAPROXY_PROTO", SSHPort="2222",
        # Browser terminal callers then have their own address here too. SSH callers connect directly.
        TrustedProxies=proxies(),
        # Three callers from one address can wait at the login prompt, for two minutes each.
        MaxConcurrentConnections="3", MaxLoginInactivity="2m",
        MaxSessionInactivity="65m",  # Longer than max_getkey_inactivity, which warns callers first.
        # Telnet is for the browser terminal and old computers at home. The firewall doesn't forward it.
        TelnetInterface="0.0.0.0", RLoginInterface="127.0.0.1",
        Pet40Port="0", Pet80Port="0", UseDOSemu="true", DOSemuPath="/usr/libexec/dosemu2/dosemu2.bin")
    put(parts, "Mail", AutoStart="false")
    put(parts, "FTP", AutoStart="true", PasvPortLow="30000", PasvPortHigh="30019", MaxConcurrentConnections="3")
    # The proxy in front says who each visitor is, so wrong passwords count against that visitor only.
    put(parts, "Web", Options="NO_CGI | NO_HOST_LOOKUP | HAPROXY_PROTO",
        TrustedProxies=proxies(), MaxConcurrentConnections="30")  # A browser opens many at once through the proxy.


def services_ini(parts):
    for head, _ in parts:
        if name(head):
            put(parts, name(head), Enabled="true" if name(head) in SERVICES else "false")
    put(parts, "Gopher", Port="7070")  # MaineLAN's Gopher pages already have port 70 outside.


def msgs_ini(parts):
    model = next(b for h, b in parts if name(h) == "sub:Local:GENERAL")
    kept = [(h, b) for h, b in parts if not name(h).startswith(("sub:", "grp:", "qhub"))]
    group = next((h, b) for h, b in parts if name(h) == "grp:Local")
    put(parts, "grp:Local", description="MaineLAN")
    put(kept, "qwk", default_tagline="MaineLAN")
    put(kept, "Internet", addr="bbs.mainelan.net")
    subs = []
    for number, (code, short, post) in enumerate(BOARDS):
        row = [(f"[sub:Local:{code}]", list(model))]
        put(row, f"sub:Local:{code}", name=short, description=short,
            qwk_name=short[:10], post_ars=post, ptridx=number)
        subs += row
    return kept + [group] + subs


def file_ini(parts):
    """Anyone can download, and it costs nothing. What members share waits in a folder only the sysop can open.

    mods/share.js puts files there and sysop.sh moves them to From Members. The folder can't be named UPLOADS, which
    Synchronet treats differently.
    """
    model = next(b for h, b in parts if name(h) == "dir:Main:BBS")
    kept = [(h, b) for h, b in parts if not name(h).startswith("dir:")]
    put(kept, "lib:Main", description="Files")
    for code, title in {**FILES, "WAITING": "Waiting for the sysop"}.items():
        held = code == "WAITING"
        row = [(f"[dir:Main:{code}]", list(model))]
        # DIR_* in sbbsdefs.h: check that the file is there, refuse duplicates, free in credits and time, read
        # descriptions inside archives, and don't tell the uploader about each download.
        put(row, f"dir:Main:{code}", name=title, description=title, path=f"{code.lower()}/", settings="0x40839",
            ars="SYSOP" if held else "", download_ars="SYSOP" if held else "", upload_ars="NOT GUEST" if held else "SYSOP",
            max_files="50" if held else "500")
        kept += row
    return kept


def adventures(parts, folder):
    """Give every story file in folder an entry in its own Text Adventures section."""
    parts = [(h, b) for h, b in parts if not name(h).startswith(("sec:TEXT", "prog:TEXT:"))]
    files = sorted(f.name for f in folder.glob("*.z[1-8]") if re.fullmatch(r"[A-Za-z0-9_-]+", f.stem))
    if not files:
        return parts
    spot = 1 + max(n for n, (h, _) in enumerate(parts) if name(h) == "sec:GAMES")
    parts.insert(spot, ("[sec:TEXT]", ["\tcode=TEXT", "\tname=Text Adventures", "\tars="]))
    codes = set()
    for file in files:
        stem = file.rsplit(".", 1)[0]
        code = re.sub(r"[^A-Z0-9]", "", stem.upper())[:8]
        if not code or code in codes:
            raise SystemExit(f"Rename {file}: its first eight letters match another story")
        codes.add(code)
        title = STORIES.get(stem, re.sub(r"[_-]+", " ", stem).title())
        # 12 is DOOR32.SYS. The settings are the ones install-xtrn.js gave LORD.ts and NetHack.
        parts.append((f"[prog:TEXT:{code}]", [
            f"\tcode=TEXT:{code}", f"\tname={title}", f"\tcmd=bash play.sh %f {file}", "\ttype=12",
            "\tsettings=1196037", "\texecution_ars=ANSI AND NOT GUEST",
            "\tstartup_dir=../xtrn/adventures/"]))
    return parts


def muds(parts):
    """List the MUDs in their own section, after the others."""
    parts = [(h, b) for h, b in parts if not name(h).startswith(("sec:MUDS", "prog:MUDS:"))]
    spot = 1 + max(n for n, (h, _) in enumerate(parts) if name(h).startswith("sec:"))
    parts.insert(spot, ("[sec:MUDS]", ["\tcode=MUDS", "\tname=MUDs (worlds on other computers)", "\tars="]))
    for code, (title, address) in MUDS.items():
        # The setting lets more than one caller in, and -m2 sends a full line ending for Enter. https://wiki.synchro.net/module:telgate
        parts.append((f"[prog:MUDS:{code}]", [
            f"\tcode=MUDS:{code}", f"\tname={title}", f"\tcmd=?telgate.js {address} -v -m2", "\ttype=0",
            "\tsettings=1", "\texecution_ars=NOT GUEST"]))
    return parts


def ours(parts):
    """Move the games written here to their own section, under a header that says they're unfinished.

    Synchronet's installer puts them with the other games. The header is screens/menu/xtrnmainelan_head.txt.
    """
    parts = [(h, b) for h, b in parts if name(h) != "sec:MAINELAN"]
    found = False
    for n, (head, body) in enumerate(parts):
        code = name(head).split(":")[-1]
        if name(head).startswith("prog:") and code in OURS:
            parts[n] = (f"[prog:MAINELAN:{code}]", body)
            put(parts, f"prog:MAINELAN:{code}", code=f"MAINELAN:{code}", name=OURS[code])
            found = True
    if found:
        spot = 1 + max(n for n, (h, _) in enumerate(parts) if name(h) == "sec:GAMES")
        parts.insert(spot, ("[sec:MAINELAN]", ["\tcode=MAINELAN", "\tname=MaineLAN Games", "\tars="]))
    return parts


def by_name(parts):
    """List the games in each section alphabetically. The sections keep their order."""
    spots = {}
    for n, (h, _) in enumerate(parts):
        if name(h).startswith("prog:"):
            spots.setdefault(name(h).split(":")[1], []).append(n)
    out = list(parts)
    for places in spots.values():
        games = sorted((parts[n] for n in places), key=lambda p: get([p], name(p[0]), "name").lower())
        for n, game in zip(places, games):
            out[n] = game
    return out


def members_only(parts):
    """Guests can look through the lists, but only members can start anything."""
    for head, _ in parts:
        if name(head).startswith("prog:"):
            rule = get(parts, name(head), "execution_ars", "")
            if "NOT GUEST" not in rule:
                put(parts, name(head), execution_ars=f"({rule}) AND NOT GUEST" if rule else "NOT GUEST")
    return parts


def xtrn_ini(parts):
    # Keep the bulletin list and avatar editor out of the way of logging in and signing up.
    for prog in ("BULLSEYE", "AVATCHOO"):
        put(parts, f"prog:MAIN:{prog}", event="0")
    put(parts, "sec:MAIN", name="Applications")  # Synchronet calls it Main.
    # LORD.ts replaces the stock Legend of the Red Dragon, whose files stay in xtrn/lord.
    if any(name(h) == "prog:GAMES:LORDTS" for h, _ in parts):
        put(parts, "prog:GAMES:LORDTS", name="Legend of the Red Dragon")
        parts = [(h, b) for h, b in parts
                 if name(h) not in ("prog:GAMES:LORD", "prog:OPERATOR:LORD-CFG", "prog:OPERATOR:LORD-RST")]
    if not any(name(h) == "event:GETIMLST" for h, _ in parts):
        model = next(b for h, b in parts if name(h) == "event:CHKSPACE")
        parts.append(("[event:GETIMLST]", list(model)))
    put(parts, "event:GETIMLST", code="GETIMLST", cmd="?wget.js ftp://vert.synchro.net/sbbsimsg.lst",
        startup_dir="../ctrl/", days="255", time="0", freq="1440")
    return [(h, b) for h, b in parts
            if not name(h).startswith("event:") or name(h)[6:] in EVENTS]


def modopts_ini(parts):
    # Ask guests nothing, and skip the referral question for new callers.
    put(parts, "logon", guest_name="false", guest_email="false", guest_location="false",
        guest_referral="false")
    put(parts, "login", email_passwords="false")
    put(parts, "newuser", survey="false")
    # No side column. The home page has its own list of who is online and who called.
    put(parts, "web", layout_sidebar_off="true", darkmode_off="true", ftelnet_splash="../text/mainelan.ans", wssp="443",
        xtrn_blacklist="scfg,oneliner,bullseye,avatchoo,sbbslist")
    # The games menu: a title bar under the picture, then a list with a bar the arrow keys move.
    # singlecolumn_margin is the lines used by everything but the list. Synchronet trims spaces from the
    # ends of an option, so the entries start and end with a color code.
    title = "{n}{4}{h}{w}  %-77s{n}\\r\\n"
    entry, ask = "{n}  {h}{y}%3u  {n}%s {n}", "\\r\\n{n}{h}{w}type a number, or Q to go back: {n}"
    put(parts, "xtrn_sec", singlecolumn_margin="13", selected_item_attr="WH4", highlight_line="true")
    put_text(parts, "xtrn_sec", titles='" "', underline='" "', header_fmt=title,
             section_header_fmt=title, section_header_title="Apps & Games", singlecolumn_fmt=entry,
             section_fmt=entry + "\\r\\n", which=ask, section_which=ask)
    # Shown before a MUD. Telnet isn't encrypted.
    if not any(name(h) == "telgate" for h, _ in parts):
        parts.append(("[telgate]", []))
    put_text(parts, "telgate", help_msg="\\r\\n{n}{h}{w}Ctrl-] then D leaves. What you type isn't encrypted, so use a new "
             "password.{n}\\r\\n\\r\\n")
    # IRC on the Chat menu joins this BBS's own server.
    put(parts, "chat_sec", irc_server="127.0.0.1 6667", irc_channel="#MaineLAN", finger="true", imsg="true")
    # Finger and the active user list leave out ages, genders and real names.
    if not any(name(h) == "fingerservice" for h, _ in parts):
        parts.append(("[fingerservice]", []))
    put(parts, "fingerservice", include_age="false", include_gender="false", include_real_name="false")
    # The BBS works out the terminal by itself, so skip those questions.
    if not any(name(h) == "logon:guest_prompts" for h, _ in parts):
        parts.append(("[logon:guest_prompts]", []))
    for section in ("newuser_prompts", "logon:guest_prompts"):
        put(parts, section, autoterm="false", backspace="false", mouse="false", charset="false")


def ircd_ini(parts):
    for section in ("Info", "Port:6697"):
        if not any(name(h) == section for h, _ in parts):
            parts.append((f"[{section}]", []))
    put(parts, "Info", Servername="bbs.mainelan.net", Description="MaineLAN BBS", Admin1="MaineLAN BBS",
        Admin2="https://bbs.mainelan.net/", Admin3="Brad, KC1JMH")
    put(parts, "Port:6697", SSL="true")


def sockopts_ini(parts):
    # Without this, Linux holds the SSH port for a minute after a call, so a restart leaves SSH off that long.
    put(parts, "tcp", REUSEADDR="TRUE")


def color(text):
    """{h}{w} in a screen file becomes Synchronet's Ctrl-A codes. {4} is a blue background."""
    return re.sub(r"\{([a-z0-9])\}", "\x01\\1", text)


def encode(text):
    return color(text).replace("\n", "\r\n").encode("cp437")


def screens(base):
    """Install our screens in mods/, which Synchronet reads before its stock text."""
    source = Path(__file__).resolve().parent / "screens"
    for file in source.rglob("*.txt"):
        target = base / "mods" / "text" / file.relative_to(source).with_suffix(".msg")
        # Synchronet reads these two only from its stock folder: the new member's mail and the IRC greeting.
        if file.name in ("welcome.txt", "ircmotd.txt"):
            target = base / "text" / {"welcome.txt": "welcome.msg"}.get(file.name, file.name)
            stock = target.with_name(target.name + ".stock")
            if not stock.exists():
                shutil.copy2(target, stock)
        target.parent.mkdir(parents=True, exist_ok=True)
        # Synchronet turns CP437 lines and corners into whatever the caller's terminal can show.
        text = encode(file.read_text(encoding="utf-8"))
        target.write_bytes(text)
        if target.is_relative_to(base / "mods"):  # Without color or block characters, in place of the picture
            for kind in (".mon", ".asc"):
                target.with_suffix(kind).write_bytes(text)
    import art  # doors.sh sends this file by itself to sort the games.
    for screen, text in art.build(source).items():
        (base / "mods" / "text" / screen).write_bytes(encode(text))
    # Synchronet shows one of its random*.msg pictures at each login unless there's one here. This one runs holiday.js,
    # which shows nothing on most days.
    for kind in (".msg", ".mon", ".asc"):
        (base / "mods" / "text" / "menu" / "random_mainelan").with_suffix(kind).write_bytes(b"@EXEC:holiday@")
    here = Path(__file__).resolve().parent
    import holidays
    pictures = base / "mods" / "text" / "holidays"
    pictures.mkdir(parents=True, exist_ok=True)
    fresh = {name: encode(text) for name, text in holidays.build().items()}
    for old in pictures.iterdir():
        if old.name not in fresh:
            old.unlink()
    for name, data in fresh.items():
        (pictures / name).write_bytes(data)
    (pictures / "calendar.json").write_text(holidays.calendar_json())
    shutil.copyfile(here / "mods" / "holiday.js", base / "mods" / "holiday.js")
    shutil.copytree(here / "art" / "sixel", base / "mods" / "text" / "sixel", dirs_exist_ok=True)
    shutil.copyfile(here / "mods" / "picture.js", base / "mods" / "picture.js")
    shutil.copyfile(here / "mods" / "share.js", base / "mods" / "share.js")
    for kind in (".msg", ".mon", ".asc"):  # Synchronet shows this when a caller presses U under Files.
        (base / "mods" / "text" / "menu" / "upload").with_suffix(kind).write_bytes(b"@EXEC:share@")
    prompt = {"shell_prompt_begin": "{n}{h}{w}", "shell_prompt_middle": "{n}{c} - {h}",
              "shell_main_prompt_end": "{n}{c} - {h}{w}@SUB@{n}{c}: {n}",
              "shell_file_prompt_end": "{n}{c} - {h}{w}@DIR@{n}{c}: {n}"}
    # Shown when a program won't start for this caller: guests, and members without ANSI where it's needed.
    refusal = ("\\r\\n{n}{h}{w}You need an account to use the apps and games.{n}\\r\\n"
               "To join, log off and type {h}{w}New{n} at the login prompt.\\r\\n\\r\\n"
               "Already a member? This one needs a terminal with ANSI color.\\r\\n\\r\\n{p}")
    (base / "ctrl" / "text.ini").write_text(
        # Without its text, Synchronet doesn't ask "Hang up after transfer?", where Enter meant yes.
        "HangUpAfterXferQ=\nCantRunThatProgram: " + color(refusal).replace("\x01", "\\x01") + "\n[default.js]\n" + "".join(f"{key}={color(value)}\n" for key, value in prompt.items()))


def pages(base):
    """Install the public pages update.sh built, and the reader that G on the main menu opens."""
    here = Path(__file__).resolve().parent
    target = base / "mods" / "text" / "pages"
    target.mkdir(parents=True, exist_ok=True)
    fresh = {file.name: file.read_bytes() for file in (here / "pages").iterdir()}
    if "menu.msg" not in fresh:
        raise SystemExit("Run update.sh, which builds the pages first.")
    menus = {file: fresh.pop(file) for file in list(fresh) if file.startswith("menu.")}
    for old in target.glob("*.msg"):
        if old.name not in fresh:
            old.unlink()
    for file, data in fresh.items():
        (target / file).write_bytes(data)
    for file, data in menus.items():
        (base / "mods" / "text" / "menu" / file.replace("menu", "pages", 1)).write_bytes(data)
    shutil.copyfile(here / "mods" / "text_sec.js", base / "mods" / "text_sec.js")


def lines(base):
    for number in range(2, LINES + 1):
        folder = base / f"node{number}"
        folder.mkdir(exist_ok=True)
        if not (folder / "node.ini").exists():
            shutil.copyfile(base / "node1/node.ini", folder / "node.ini")


def patch(path, *changes):
    """Replace exact text in one of Synchronet's files, keeping a .stock copy. Only for settings, and Trade Wars 2."""
    if not path.exists():
        return
    text = fixed = path.read_text(encoding="latin-1")
    ending = "\r\n" if b"\r\n" in path.read_bytes() else "\n"
    for old, new in changes:
        if new in fixed:
            continue
        if fixed.count(old) != 1:
            raise SystemExit(f"{path} has changed. Check whether it still needs this fix.")
        fixed = fixed.replace(old, new)
    if fixed != text:
        backup = path.with_suffix(path.suffix + ".stock")
        if not backup.exists():
            shutil.copy2(path, backup)
        path.write_text(fixed, encoding="latin-1", newline=ending)


def block_list(base):
    # The stock block list has no line break at the end, which would hide the first blocked address.
    blocked = base / "text/ip.can"
    listed = blocked.read_text(encoding="latin-1")
    if not listed.endswith("\n"):
        blocked.write_text(listed + "\n", encoding="latin-1")


def preview():
    """The login screen in ANSI. The browser terminal shows it until the caller connects."""
    import art
    blocks = art.build()["answer.c80.msg"].split("@ELSE@")[1]  # What comes before it is for sixel.
    codes = {"n": 0, "h": 1, **{letter: 30 + n for n, letter in enumerate("krgybmcw")}, **{str(n): 40 + n for n in range(8)}}
    screen = re.sub(r"\{([a-z0-7])\}", lambda m: f"\x1b[{codes[m[1]]}m", re.sub(r"@[A-Z]+@", "", blocks))
    return screen.strip("\n").replace("\n", "\r\n")


def web(base):
    """Give the web pages MaineLAN's look. Synchronet reads webv4/mods and custom.css before its own."""
    here, webv4 = Path(__file__).resolve().parent / "web", base / "webv4"
    for file in (*here.glob("pages/*.xjs"), *here.glob("components/*.xjs")):
        target = webv4 / "mods" / file.relative_to(here)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(file, target)
    shutil.copyfile(here / "custom.css", webv4 / "root/css/custom.css")
    shutil.copyfile(here / "mark.svg", webv4 / "root/images/mark.svg")
    (base / "text" / "mainelan.ans").write_bytes(preview().encode("cp437"))


def doors(base):
    """Start DOS games in the sandbox, and hide their start-up messages from callers.

    dosemu_boot.log in the node's folder has the messages.

    Also fix the daily upkeep in Trade Wars 2, an old game that Synchronet rarely changes. The database
    never answers a read without a lock, so the day's first player waited 30 seconds and was logged
    off. Then a misspelled name stopped it once the Cabal passed 1,000 fighters.
    """
    patch(base / "ctrl" / "dosemu.ini",
          ("dosemu_boot.log $EXTLOG", "dosemu_boot.log $EXTLOG 2>/dev/null"),
          (" $DOSEMUBIN -q", " /opt/mainelan/dosjail.sh $CTRLDIR $NODEDIR $DOSEMUBIN -q"))
    patch(base / "xtrn" / "tw2" / "maint.js",
          ("var allplayers=db.read(Settings.DB,'players');",
           "var allplayers=db.read(Settings.DB,'players',LOCK_READ);"),
          ("db.write(Settings.DB,'cabals.2',cabal2);", "db.write(Settings.DB,'cabals.2',group2);"))


def local_scores(base):
    """Keep Thirstyville on this BBS. Its installer shares scores with the author's by default."""
    game = base / "xtrn" / "thirsty" / "game.ini"
    if 'prog:GAMES:THIRSTY]' not in (base / "ctrl" / "xtrn.ini").read_text(encoding="latin-1"):
        return
    edit(game, lambda parts: put(parts, "", server="localhost", port="10088"))

    def service(parts):
        if not any(name(h) == "thirsty" for h, _ in parts):
            parts.append(("[thirsty]", []))
        put(parts, "thirsty", dir="../xtrn/thirsty/")
    edit(base / "ctrl" / "json-service.ini", service)


def guest(base):
    """Guests read the boards and see the lists of games. Playing needs an account, since all guests would
    share one player, so members_only() has to run first.

    E stops mail to members and S stops mail to the sysop. U stops uploads, which FTP allows otherwise.
    """
    script = """load("userdefs.js"); var u = new User(system.matchuser("guest"));
        if (u.number) {
            u.security.restrictions = (u.security.restrictions | UFLAG_E | UFLAG_S | UFLAG_U) & ~UFLAG_X;
            u.settings |= USER_AUTOTERM | USER_SWAP_DELETE;
        }"""
    subprocess.run([base / "exec" / "jsexec", "-n", "-c", base / "ctrl", "-r", script], check=True,
                   stdout=subprocess.DEVNULL)


def games_list(base):
    edit(base / "ctrl" / "file.ini", file_ini)
    edit(base / "ctrl" / "xtrn.ini",
         lambda p: by_name(members_only(muds(ours(adventures(xtrn_ini(p), base / "data/adventures/stories"))))))
    for code in (*FILES, "WAITING"):
        (base / "data" / "dirs" / code.lower()).mkdir(mode=0o700, exist_ok=True)
    # The largest file the terminal's transfer program will take from a caller. It reads this from its own folder.
    (base / "exec" / "sexyz.ini").write_text("MaxFileSize = 100M\n")
    print("Configured file.ini and xtrn.ini")


def main(base, only=""):
    base = Path(base)
    if only == "--games":
        games_list(base)
        return
    if only == "--screens":  # Safe while the BBS is running.
        screens(base)
        pages(base)
        web(base)
        print("Installed screens and pages")
        return
    ctrl = base / "ctrl"
    lines(base)
    for file, change in (("main.ini", main_ini), ("sbbs.ini", sbbs_ini), ("services.ini", services_ini),
                         ("msgs.ini", msgs_ini),
                         ("modopts.ini", modopts_ini), ("sockopts.ini", sockopts_ini),
                         ("ircd.ini", ircd_ini)):
        edit(ctrl / file, change)
        print("Configured", file)
    games_list(base)
    screens(base)
    pages(base)
    print("Installed screens and pages")
    block_list(base)
    web(base)
    doors(base)
    local_scores(base)
    guest(base)
    print("Limited guests to reading")


if __name__ == "__main__":
    main(*sys.argv[1:])
