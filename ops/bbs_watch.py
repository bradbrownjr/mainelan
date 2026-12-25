"""Tell the operator, through ntfy, when the BBS is down, has someone new or runs something with an update.

Private. Sends counts only, no names or posts, since notifications can pass through other companies.
It looks at the BBS from inside the VM. Calling in would look like someone on the BBS.
"""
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
PORTS = {"2222": "SSH", "80": "the web pages", "1123": "the browser terminal"}
REMOTE = """systemctl is-active sbbs || true
ss -ltnH | awk '{print $4}'
echo VERSIONS
cat /opt/*/release 2>/dev/null || true
echo SynchronetBBS/sbbs $(sudo git -c safe.directory='*' -C /sbbs/repo rev-parse HEAD) dailybuild_linux-x64
apt-cache policy dosemu2 | awk '/Installed:/ {i = $2} /Candidate:/ {print "dosemu2", i, $2}'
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
            out.append(("BBS activity", " and ".join(parts) + ". See bbs/sysop.sh.", "normal"))
        state.update(member=news["member"], boards=news["boards"])
    return out


def github(path):
    with urllib.request.urlopen(f"https://api.github.com/repos/{path}", timeout=15) as reply:
        return json.load(reply)


def newest(repo, line=""):
    """The latest release's name, within one line of versions such as v24. if given."""
    # Counts test releases, since a game may have nothing else.
    # https://docs.github.com/en/rest/releases/releases#list-releases
    found = [r for r in github(f"{repo}/releases?per_page=50") if r["published_at"] and r["tag_name"].startswith(line)]
    return max(found, key=lambda r: r["published_at"])["tag_name"]


def changes(repo, running, branch):
    """How many changes the project has made since the commit we run."""
    # https://docs.github.com/en/rest/commits/commits#compare-two-commits
    return github(f"{repo}/compare/{running}...{branch}?per_page=1")["ahead_by"]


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
                lines.append(f"{title} {latest} is out, and we run {running}: https://github.com/{name}/releases")
                told[name] = latest
        except (OSError, ValueError, KeyError) as error:
            print(f"Can't look up {name}: {error}")
    return [("BBS updates", "\n".join(lines), "normal")] if lines else []


def look(state):
    script = Path(__file__).with_name("bbs_sysop.js").read_bytes()
    seen = [str(state.get("member", 0)), json.dumps(state.get("boards", {}))]
    command = REMOTE % " ".join(map(shlex.quote, seen))
    try:
        result = subprocess.run(["ssh", "-oBatchMode=yes", "-oConnectTimeout=8", os.environ["BBS_HOST"], command],
                                input=script, capture_output=True, timeout=40)
    except subprocess.TimeoutExpired:
        return ["The BBS computer doesn't answer."], None, []
    shown, _, news = result.stdout.decode(errors="replace").partition("NEWS\n")
    if not shown:
        return ["The BBS computer doesn't answer."], None, []
    shown, _, versions = shown.partition("VERSIONS\n")
    programs = [line.split() for line in versions.splitlines() if len(line.split()) in (2, 3)]
    wrong = problems(shown)
    try:
        return wrong, json.loads(news.strip().splitlines()[-1]), programs
    except (IndexError, ValueError):
        return wrong or ["The BBS can't read its members and boards."], None, programs


def tell(subject, text, level):
    # https://docs.ntfy.sh/publish/ lists these headers.
    headers = {"Title": subject, "Priority": "urgent" if level == "alert" else "default"}
    request = urllib.request.Request(os.environ["NTFY_URL"], text.encode(), headers, method="POST")
    urllib.request.urlopen(request, timeout=15).close()


def main():
    state = json.loads(STATE.read_text()) if STATE.exists() else {}
    wrong, news, programs = look(state)
    messages = decide(state, wrong, news) + updates(state, programs, time.time())
    for message in messages:
        print(*message)
        tell(*message)
    STATE.parent.mkdir(parents=True, exist_ok=True)
    temp = STATE.with_suffix(".new")
    temp.write_text(json.dumps(state))
    temp.replace(STATE)


if __name__ == "__main__":
    sys.exit(main())
