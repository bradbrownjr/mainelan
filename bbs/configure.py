#!/usr/bin/env python3
"""Apply MaineLAN's settings to Synchronet, after install.sh or upgrade.sh.

Run as the sbbs user with the BBS stopped: python3 configure.py /sbbs
With --screens it installs only the screens, pages and web files, and the BBS can stay up.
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
# WS is the browser terminal. JSON is the local-only store TradeWars 2 uses.
# The rest are reachable at home. Outside callers get only what the firewall forwards.
# Finger and Hotline stay off because they show each member's last IP address, and MSP because
# strangers could send members messages.
SERVICES = {"WS", "JSON", "Gopher", "NNTP", "NNTPS", "ActiveUser", "QOTD"}
# Scheduled jobs that keep this board tidy. The rest contact other systems.
EVENTS = {"MSGMAINT", "DELFILES", "CHKSPACE"}
# Callers who can be on at once, on the web terminal and SSH together. Past that, SSH hangs up.
LINES = 12
STORIES = {"zork1": "Zork I: The Great Underground Empire", "zork2": "Zork II: The Wizard of Frobozz",
           "zork3": "Zork III: The Dungeon Master"}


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
    body = next(b for h, b in parts if name(h) == "node_dir")
    body[:] = [f"\t{n}=../node{n}/" for n in range(1, LINES + 1)] + [""]
    if get(parts, "", "password") == "SYSPASS":
        put(parts, "", password=secrets.token_hex(8).upper())
    put(parts, "", name="MaineLAN", qwk_id="MAINELAN", location="Maine", operator="Brad",
        min_password_length="8", autodel="0", new_install="false")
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
        # The browser terminal reaches the BBS through Telnet. Nothing outside the VM can.
        TelnetInterface="127.0.0.1", RLoginInterface="127.0.0.1",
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
    # Only the sysop adds files. Anyone can download them.
    for head, _ in parts:
        if name(head).startswith("dir:"):
            put(parts, name(head), upload_ars="SYSOP")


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
            f"\tcode={code}", f"\tname={title}", f"\tcmd=bash play.sh %f {file}", "\ttype=12",
            "\tsettings=1196037", "\texecution_ars=ANSI AND NOT GUEST",
            "\tstartup_dir=../xtrn/adventures/"]))
    return parts


def xtrn_ini(parts):
    # Keep the bulletin list and avatar editor out of the way of logging in and signing up.
    for prog in ("BULLSEYE", "AVATCHOO"):
        put(parts, f"prog:MAIN:{prog}", event="0")
    # LORD.ts replaces the stock Legend of the Red Dragon, whose files stay in xtrn/lord.
    if any(name(h) == "prog:GAMES:LORDTS" for h, _ in parts):
        put(parts, "prog:GAMES:LORDTS", name="Legend of the Red Dragon")
        parts = [(h, b) for h, b in parts
                 if name(h) not in ("prog:GAMES:LORD", "prog:OPERATOR:LORD-CFG", "prog:OPERATOR:LORD-RST")]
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
    # The active user list leaves out ages, genders and real names.
    if not any(name(h) == "fingerservice" for h, _ in parts):
        parts.append(("[fingerservice]", []))
    put(parts, "fingerservice", include_age="false", include_gender="false", include_real_name="false")
    # The BBS works out the terminal by itself, so skip those questions.
    if not any(name(h) == "logon:guest_prompts" for h, _ in parts):
        parts.append(("[logon:guest_prompts]", []))
    for section in ("newuser_prompts", "logon:guest_prompts"):
        put(parts, section, autoterm="false", backspace="false", mouse="false", charset="false")


def sockopts_ini(parts):
    # Without this, Linux holds the SSH port for a minute after a call, so a restart leaves SSH off that long.
    put(parts, "tcp", REUSEADDR="TRUE")


def color(text):
    """{h}{w} in a screen file becomes Synchronet's Ctrl-A codes. {4} is a blue background."""
    return re.sub(r"\{([a-z0-9])\}", "\x01\\1", text)


def screens(base):
    """Install our screens in mods/, which Synchronet reads before its stock text."""
    source = Path(__file__).resolve().parent / "screens"
    for file in source.rglob("*.txt"):
        target = base / "mods" / "text" / file.relative_to(source).with_suffix(".msg")
        if file.name == "welcome.txt":  # exec/newuser.js mails this one from the stock folder.
            target = base / "text" / "welcome.msg"
            if not target.with_suffix(".msg.stock").exists():
                shutil.copy2(target, target.with_suffix(".msg.stock"))
        target.parent.mkdir(parents=True, exist_ok=True)
        # Synchronet turns CP437 lines and corners into whatever the caller's terminal can show.
        target.write_bytes(color(file.read_text(encoding="utf-8")).replace("\n", "\r\n").encode("cp437"))
    prompt = {"shell_prompt_begin": "{n}{h}{w}", "shell_prompt_middle": "{n}{c} - {h}",
              "shell_main_prompt_end": "{n}{c} - {h}{w}@SUB@{n}{c}: {n}",
              "shell_file_prompt_end": "{n}{c} - {h}{w}@DIR@{n}{c}: {n}"}
    (base / "ctrl" / "text.ini").write_text(
        "[default.js]\n" + "".join(f"{key}={color(value)}\n" for key, value in prompt.items()))


def pages(base):
    """Install the public pages update.sh built, and the reader that G on the main menu opens."""
    here = Path(__file__).resolve().parent
    target = base / "mods" / "text" / "pages"
    target.mkdir(parents=True, exist_ok=True)
    fresh = {file.name: file.read_bytes() for file in (here / "pages").glob("*.msg")}
    if not fresh:
        raise SystemExit("Run update.sh, which builds the pages first.")
    menu = fresh.pop("menu.msg")
    for old in target.glob("*.msg"):
        if old.name not in fresh:
            old.unlink()
    for file, data in fresh.items():
        (target / file).write_bytes(data)
    (base / "mods" / "text" / "menu" / "pages.msg").write_bytes(menu)
    shutil.copyfile(here / "mods" / "text_sec.js", base / "mods" / "text_sec.js")


def lines(base):
    for number in range(2, LINES + 1):
        folder = base / f"node{number}"
        folder.mkdir(exist_ok=True)
        if not (folder / "node.ini").exists():
            shutil.copyfile(base / "node1/node.ini", folder / "node.ini")


def patch(path, *changes):
    """Replace exact text in one of Synchronet's own files, keeping a .stock copy."""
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


def terminal(base):
    """Load the browser terminal from the copy secure.sh installed.

    Stock pages load it from ftelnet.ca, including the games page, which holds the member's
    password. The home page also has each visitor's browser ask wtfismyip.com for its address.
    """
    web = base / "webv4"
    if not (web / "root/ftelnet/ftelnet.norip.noxfer.min.js").exists():
        raise SystemExit("Run secure.sh first, which installs the browser terminal.")
    patch(web / "lib/ftelnet.js",
          ("function get_url() {\n",
           "function get_url() {\n    return './ftelnet/ftelnet.norip.noxfer.min.js?v=5eb2c51';\n"))
    # Send the login cookie over HTTPS only.
    patch(web / "lib/auth.js",
          ("\t\t\t'/'\n\t\t);\n\t\tsetSessionValue", "\t\t\t'/',\n\t\t\ttrue\n\t\t);\n\t\tsetSessionValue"))
    for page, indent in (("000-home.xjs", "\t\t\t\t"), ("003-games.xjs", "\t\t")):
        line = f"{indent}Options.BareLFtoCRLF = false;\n"
        patch(web / "pages" / page, (line, f"{line}{indent}Options.SendLocation = false;\n"))


def block_list(base):
    # The stock block list has no line break at the end, which would hide the first blocked address.
    blocked = base / "text/ip.can"
    listed = blocked.read_text(encoding="latin-1")
    if not listed.endswith("\n"):
        blocked.write_text(listed + "\n", encoding="latin-1")


def drop_old_fixes(base):
    """Synchronet v3.22 passes on browser terminal visitors' addresses itself, so remove our way of doing it."""
    (base / "mods/websocketservice.js").unlink(missing_ok=True)
    exempt = base / "ctrl/ipfilter_exempt.cfg"
    if exempt.with_suffix(".cfg.stock").exists():
        exempt.with_suffix(".cfg.stock").replace(exempt)


def local_fixes(base):
    """Apply the patches in local/, which Git leaves out, to Synchronet's own files."""
    patches = sorted((Path(__file__).resolve().parent / "local").glob("*.patch"))
    if not patches:
        print("WARNING: bbs/local has no patches to apply.")
    for file in patches:
        root = (base / "webv4").resolve().parent  # patch won't go through the links in /sbbs.
        run = ["patch", "-p1", "--binary", "-sf", "-r", "-", "--no-backup-if-mismatch", "-d", root, "-i", file]
        if subprocess.run([*run, "-R", "--dry-run"], capture_output=True).returncode == 0:
            continue  # Already in place.
        if subprocess.run([*run, "--dry-run"], capture_output=True).returncode:
            raise SystemExit(f"{file.name} doesn't fit this version. Check whether it's still needed.")
        for name in re.findall(r"^\+\+\+ b/(\S+)", file.read_text(encoding="latin-1"), re.M):
            shutil.copy2(root / name, root / (name + ".stock"))
        subprocess.run(run, check=True)


def web(base):
    """Give the web pages MaineLAN's look. Synchronet reads webv4/mods and custom.css before its own."""
    here, webv4 = Path(__file__).resolve().parent / "web", base / "webv4"
    for file in (*here.glob("pages/*.xjs"), *here.glob("components/*.xjs")):
        target = webv4 / "mods" / file.relative_to(here)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(file, target)
    shutil.copyfile(here / "custom.css", webv4 / "root/css/custom.css")
    shutil.copyfile(here / "mark.svg", webv4 / "root/images/mark.svg")
    # The browser terminal shows the login screen's map until the caller connects.
    screen = (here.parent / "screens/answer.txt").read_text(encoding="utf-8")
    codes = {"n": "0", "h": "1", "g": "32", "c": "36", "w": "37"}
    screen = re.sub(r"\{([a-z])\}", lambda m: f"\x1b[{codes[m[1]]}m", re.sub(r"@[A-Z]+@", "", screen))
    (base / "text" / "mainelan.ans").write_bytes(screen.strip("\n").replace("\n", "\r\n").encode("cp437"))


def doors(base):
    """Hide DOS start-up messages from callers. dosemu_boot.log in the node's folder has them.

    Also fix the daily upkeep in Trade Wars 2, which stops partway in v3.21e.
    The database never answers a read without a lock, so the day's first player waited 30 seconds
    and was logged off. Then a misspelled name stopped it once the Cabal passed 1,000 fighters.
    """
    patch(base / "ctrl" / "dosemu.ini",
          ("dosemu_boot.log $EXTLOG", "dosemu_boot.log $EXTLOG 2>/dev/null"),
          (" $DOSEMUBIN -q", " /opt/mainelan/dosjail.sh $CTRLDIR $NODEDIR $DOSEMUBIN -q"))
    patch(base / "xtrn" / "tw2" / "maint.js",
          ("var allplayers=db.read(Settings.DB,'players');",
           "var allplayers=db.read(Settings.DB,'players',LOCK_READ);"),
          ("db.write(Settings.DB,'cabals.2',cabal2);", "db.write(Settings.DB,'cabals.2',group2);"))


def local_scores(base):
    """Keep Thirstyville on this BBS. Its installer shares scores with the author's by default.

    Also try again when its random daily figures add up past 100%, which about one caller in a
    hundred would have seen as a game that failed to start.
    """
    game = base / "xtrn" / "thirsty" / "game.ini"
    if 'prog:GAMES:THIRSTY]' not in (base / "ctrl" / "xtrn.ini").read_text(encoding="latin-1"):
        return
    edit(game, lambda parts: put(parts, "", server="localhost", port="10088"))

    def service(parts):
        if not any(name(h) == "thirsty" for h, _ in parts):
            parts.append(("[thirsty]", []))
        put(parts, "thirsty", dir="../xtrn/thirsty/")
    edit(base / "ctrl" / "json-service.ini", service)
    patch(base / "xtrn" / "thirsty" / "demographics.js",
          ("\t\t\tdemographics = makeDemographics();",
           "\t\t\tfor(var tries = 0; tries < 50 && !(demographics = makeDemographics()); tries++);"))


def guest(base):
    """Guests read the boards. Games need an account, since all guests would share one player.

    E stops mail to members and S stops mail to the sysop. U stops uploads, which FTP allows otherwise.
    """
    script = """load("userdefs.js"); var u = new User(system.matchuser("guest"));
        if (u.number) {
            u.security.restrictions |= UFLAG_X | UFLAG_E | UFLAG_S | UFLAG_U;
            u.settings |= USER_AUTOTERM | USER_SWAP_DELETE;
        }"""
    subprocess.run([base / "exec" / "jsexec", "-n", "-c", base / "ctrl", "-r", script], check=True,
                   stdout=subprocess.DEVNULL)


def main(base, only=""):
    base = Path(base)
    if only == "--screens":  # Safe while the BBS is running.
        screens(base)
        pages(base)
        web(base)
        print("Installed screens and pages")
        return
    ctrl = base / "ctrl"
    lines(base)
    for file, change in (("main.ini", main_ini), ("sbbs.ini", sbbs_ini), ("services.ini", services_ini),
                         ("msgs.ini", msgs_ini), ("file.ini", file_ini),
                         ("xtrn.ini", lambda p: adventures(xtrn_ini(p), base / "data/adventures/stories")),
                         ("modopts.ini", modopts_ini), ("sockopts.ini", sockopts_ini)):
        edit(ctrl / file, change)
        print("Configured", file)
    screens(base)
    pages(base)
    print("Installed screens and pages")
    terminal(base)
    drop_old_fixes(base)
    block_list(base)
    local_fixes(base)
    web(base)
    doors(base)
    local_scores(base)
    guest(base)
    print("Limited guests to reading")


if __name__ == "__main__":
    main(*sys.argv[1:])
