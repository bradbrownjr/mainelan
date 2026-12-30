"""Tell the operator, through ntfy, when the BBS is down, has someone new or runs something with an update.

Private. Sends counts only, no names or posts, since notifications can pass through other companies.
It looks at the BBS from inside the VM. Calling in would look like someone on the BBS.
"""
from datetime import date
import hashlib
import html
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import time
import urllib.request

DAY = 86400
STATE = Path.home() / ".local/state/mainelan/bbs-watch.json"
SYNCHRONET = "SynchronetBBS/sbbs"
WORDLE = "bbswordle.com/wordle"
TRADE_WARS = "https://www.eisonline.com/tw-dev/"
# Parts of Synchronet that MaineLAN doesn't run, by the words its changes use for them.
UNUSED = re.compile(r"fido|\bfts-|\bftn|\bftsc|nodelist|nodediff|netmail|tickit|binki?[tp]|sexpots|sbbsecho|echocfg|d-modem"
                    r"|modem|voip|\bimi\b|\bitn\b|qwk|telink|win32|windows|msvc|borland|jsdocs|\btests?\b", re.I)
PORTS = {"2222": "SSH", "80": "the web pages", "1123": "the browser terminal"}
REMOTE = """systemctl is-active sbbs || true
ss -ltnH | awk '{print $4}'
echo VERSIONS
cat /opt/*/release 2>/dev/null || true
echo SynchronetBBS/sbbs $(sudo git -c safe.directory='*' -C /sbbs/repo rev-parse HEAD) dailybuild_linux-x64
apt-cache policy dosemu2 | awk '/Installed:/ {i = $2} /Candidate:/ {print "dosemu2", i, $2}'
echo HOLIDAYS
sudo cat /sbbs/mods/text/holidays/calendar.json || true
echo
echo NEWS
f=$(mktemp /tmp/watch.XXXXXX.js); trap 'rm -f $f' EXIT; cat > $f; chmod a+r $f; cd /
sudo -u sbbs /sbbs/exec/jsexec -n -c /sbbs/ctrl $f news %s </dev/null
"""


def problems(shown):
    """What is wrong, from the service state and the addresses it listens on."""
    active, *addresses = shown.split() or ["unknown"]
    if active not in ("active", "reloading"):  # It reloads its settings after a change.
        return ["The BBS isn't running."]
    ports = {a.rsplit(":", 1)[1] for a in addresses if ":" in a and not a.startswith(("127.", "[::1]"))}
    return [f"Nobody can reach {name}." for port, name in PORTS.items() if port not in ports]


def decide(state, wrong, news):
    """Messages to send, as (subject, text, level). Updates the saved state."""
    out = []
    state["bad"] = state.get("bad", 0) + 1 if wrong else 0
    if state["bad"] == 2:  # Twice in a row, so a backup or restart doesn't count.
        out.append(("BBS problem", " ".join(wrong), "alert"))
        state["told"] = True
    if not wrong and state.pop("told", False):
        out.append(("BBS is back", "Callers can reach it again.", "normal"))
    if news:
        parts = [f"{n} new {word}{'' if n == 1 else 's'}" for n, word in
                 ((news["members"], "member"), (news["posts"], "post")) if n]
        if parts and "member" in state:
            out.append(("BBS activity", " and ".join(parts) + ". See Look after the BBS in the mainelan menu.", "normal"))
        if (waiting := news.get("waiting", 0)) and news["shared"] > state.get("shared", 0):
            out.append(("Files to look at", f"{waiting} shared file{' is' if waiting == 1 else 's are'} waiting for your OK. "
                        "See Look after the BBS in the mainelan menu.", "normal"))
            state["shared"] = news["shared"]
        state.update(member=news["member"], boards=news["boards"])
    return out


def github(path):
    with urllib.request.urlopen(f"https://api.github.com/repos/{path}", timeout=15) as reply:
        return json.load(reply)


def newest(repo, line=""):
    """The latest release's name, within one line of versions such as v24. if given."""
    if repo == WORDLE:  # The game reads this address to look for a newer version of itself.
        found = read("https://www.bbswordle.com/wordleversion.txt").strip()
        if not re.fullmatch(r"[0-9.]{5,20}", found):
            raise ValueError("no version there")
        return found
    # Counts test releases, since a game may have nothing else.
    # https://docs.github.com/en/rest/releases/releases#list-releases
    found = [r for r in github(f"{repo}/releases?per_page=50") if r["published_at"] and r["tag_name"].startswith(line)]
    return max(found, key=lambda r: r["published_at"])["tag_name"]


def changes(repo, running, branch):
    """How many changes the project has made since the commit we run."""
    # https://docs.github.com/en/rest/commits/commits#compare-two-commits
    return github(f"{repo}/compare/{running}...{branch}?per_page=1")["ahead_by"]


def arrived(repo, base, branch):
    """Commits on the branch since base, oldest first, as (id, title)."""
    found = []
    for page in range(1, 11):  # At most 1,000 changes.
        batch = github(f"{repo}/compare/{base}...{branch}?per_page=100&page={page}")["commits"]
        found += [(c["sha"], c["commit"]["message"].split("\n")[0]) for c in batch]
        if len(batch) < 100:
            break
    return found


def synchronet(state, programs, now, arrived=arrived):
    """Once a day, the titles of Synchronet's changes since the last message, leaving out parts we don't run."""
    ours = next((p for p in programs if p[0] == SYNCHRONET and len(p) == 3), None)
    if not ours or now - state.get("synchronet_looked", 0) < DAY:
        return []
    state["synchronet_looked"] = now
    _, running, branch = ours
    told = state.get("synchronet", {})
    # After an upgrade, start again from the version we moved to.
    base = told["head"] if told.get("running") == running else running
    try:
        found = arrived(SYNCHRONET, base, branch)
    except (OSError, ValueError, KeyError) as error:
        print(f"Can't look up Synchronet: {error}")
        return []
    if not found:
        return []
    state["synchronet"] = {"running": running, "head": found[-1][0]}
    titles = [title for _, title in reversed(found) if not UNUSED.search(title)]
    titles.sort(key=lambda title: "(CID" in title)  # Fixes from a code scanner go last.
    end = f"\nhttps://github.com/{SYNCHRONET}/compare/{base[:10]}...{found[-1][0][:10]}"
    if unused := len(found) - len(titles):
        end = f"\n{unused} more for parts we don't use." + end
    text, left = "", len(titles)
    for title in titles:
        line = "- " + "".join(filter(str.isprintable, title.split(" (CID")[0]))[:150] + "\n"
        # ntfy turns a message over 4,096 bytes into a file: https://docs.ntfy.sh/publish/#limitations
        if len((text + line + end).encode()) > 3900:
            break
        text, left = text + line, left - 1
    if left:
        text += f"And {left} others.\n"
    return [(f"Synchronet: {len(found)} new change{'' if len(found) == 1 else 's'}", (text + end).strip(), "normal")]


def updates(state, programs, now, newest=newest, changes=changes):
    """One message a day at most about new versions of what the BBS runs. Nothing is installed.

    Each program is a name, the version we run, and what to follow. A release is mentioned once. Projects
    that change every few days without releases are mentioned once a month.
    """
    if not programs or now - state.get("looked", 0) < DAY:
        return []
    state["looked"] = now
    lines, told = [], state.setdefault("versions", {})
    for name, running, *follow in programs:
        follow = follow[0] if follow else ""
        last = told.get(name)
        monthly = not isinstance(last, (int, float)) or now - last >= 30 * DAY
        title = name.split("/")[-1]
        try:
            if "/" not in name:  # A Debian package that doesn't update itself.
                if follow != running and monthly:
                    lines.append(f"{title} has a newer package.")
                    told[name] = now
            elif re.fullmatch("[0-9a-f]{7,40}", running):
                if monthly and (count := changes(name, running, follow)):
                    lines.append(f"{title} has {count} changes since ours: https://github.com/{name}/commits/{follow}")
                    told[name] = now
            elif (latest := newest(name, follow)) not in (running, last):
                page = "bbswordle.com/downloads.html" if name == WORDLE else f"github.com/{name}/releases"
                lines.append(f"{title} {latest} is out, and we run {running}: https://{page}")
                told[name] = latest
        except (OSError, ValueError, KeyError) as error:
            print(f"Can't look up {name}: {error}")
    return [("BBS updates", "\n".join(lines), "normal")] if lines else []


def plans(page):
    """The words under "My Plans for Trade Wars 2002" on its owner's page."""
    text = re.search(r'<h2 id="my-plans[^>]*>(.*)', page, re.S)[1]
    text = re.sub(r"(?s)<(script|style)\b.*?</\1>|<[^>]*>", " ", text)
    return " ".join(html.unescape(text).split())


def read(url):
    with urllib.request.urlopen(url, timeout=15) as reply:
        return reply.read().decode(errors="replace")


def trade_wars(state, now, read=read):
    """Once a day, whether the owner of Trade Wars 2002 has changed what he says about the new version."""
    if now - state.get("trade_wars_looked", 0) < DAY:
        return []
    state["trade_wars_looked"] = now
    try:
        found = hashlib.sha256(plans(read(TRADE_WARS)).encode()).hexdigest()
    except (OSError, TypeError) as error:  # TypeError means the heading is gone.
        print(f"Can't look up Trade Wars: {error}")
        if isinstance(error, OSError):
            return []
        found = "moved"
    last, state["trade_wars"] = state.get("trade_wars", found), found
    if found == last:
        return []
    return [("Trade Wars news", f"The plans for the new Trade Wars 2002 have changed: {TRADE_WARS}", "normal")]


def holidays(state, calendar, now):
    """Once a month, the holiday screens whose dates on the BBS run out within 18 months.

    Some religious dates come from calendars published a few years ahead, so holidays.toml needs more of them.
    A test there fails with a year to go. This comes first.
    """
    if calendar is None or now - state.get("holidays_told", 0) < 30 * DAY:
        return []
    last = {}
    try:
        for day, names in json.loads(calendar).items():
            for name in names:
                last[name] = max(last.get(name, date.min), date(*map(int, day.split("-"))))
    except (ValueError, TypeError, AttributeError):
        last = {}
    limit = date.fromtimestamp(now + 548 * DAY)
    ending = [f"{name} (last date {day})" for name, day in sorted(last.items(), key=lambda pair: pair[1]) if day < limit]
    if last and not ending:
        return []
    state["holidays_told"] = now
    if not last:
        return [("Holiday screens", "The BBS has no readable holiday calendar. Run bbs/update.sh in the mainelan repository.", "normal")]
    text = ", ".join(ending[:20]) + (f" and {len(ending) - 20} more" if len(ending) > 20 else "")
    return [("Holiday dates are running out", f"These need more years: {text}.\nIn the mainelan repository, add dates to "
             "bbs/holidays.toml (Claude Code can look them up), commit, then run bbs/update.sh for the BBS and ./deploy.sh --all "
             "for the gateway. If nearly everything is listed, raise the last year in bbs/holidays.py instead.", "normal")]


def look(state):
    script = Path(__file__).with_name("bbs_sysop.js").read_bytes()
    seen = [str(state.get("member", 0)), json.dumps(state.get("boards", {}))]
    command = REMOTE % " ".join(map(shlex.quote, seen))
    try:
        result = subprocess.run(["ssh", "-oBatchMode=yes", "-oConnectTimeout=8", os.environ["BBS_HOST"], command],
                                input=script, capture_output=True, timeout=40)
    except subprocess.TimeoutExpired:
        return ["The BBS computer doesn't answer."], None, [], None
    shown, _, news = result.stdout.decode(errors="replace").partition("NEWS\n")
    if not shown:
        return ["The BBS computer doesn't answer."], None, [], None
    shown, _, versions = shown.partition("VERSIONS\n")
    versions, found, calendar = versions.partition("HOLIDAYS\n")
    calendar = calendar if found else None
    programs = [line.split() for line in versions.splitlines() if len(line.split()) in (2, 3)]
    wrong = problems(shown)
    try:
        return wrong, json.loads(news.strip().splitlines()[-1]), programs, calendar
    except (IndexError, ValueError):
        return wrong or ["The BBS can't read its members and boards."], None, programs, calendar


def tell(subject, text, level):
    # https://docs.ntfy.sh/publish/ lists these headers.
    headers = {"Title": subject, "Priority": "urgent" if level == "alert" else "default"}
    request = urllib.request.Request(os.environ["NTFY_URL"], text.encode(), headers, method="POST")
    urllib.request.urlopen(request, timeout=15).close()


def main():
    state = json.loads(STATE.read_text()) if STATE.exists() else {}
    wrong, news, programs, calendar = look(state)
    now = time.time()
    messages = decide(state, wrong, news) + synchronet(state, programs, now) + trade_wars(state, now)
    messages += updates(state, [p for p in programs if p[0] != SYNCHRONET], now)
    messages += holidays(state, calendar, now)
    for message in messages:
        print(*message)
        tell(*message)
    STATE.parent.mkdir(parents=True, exist_ok=True)
    temp = STATE.with_suffix(".new")
    temp.write_text(json.dumps(state))
    temp.replace(STATE)


if __name__ == "__main__":
    sys.exit(main())
