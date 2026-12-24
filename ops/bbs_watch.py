"""Tell the operator, through ntfy, when the BBS is down or has someone new.

Private. Sends counts only, no names or posts, since notifications can pass through other companies.
It looks at the BBS from inside the VM. Calling in would look like someone on the BBS.
"""
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import urllib.request

STATE = Path.home() / ".local/state/mainelan/bbs-watch.json"
PORTS = {"2222": "SSH", "80": "the web pages", "1123": "the browser terminal"}
REMOTE = """systemctl is-active sbbs || true
ss -ltnH | awk '{print $4}'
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


def look(state):
    script = Path(__file__).with_name("bbs_sysop.js").read_bytes()
    seen = [str(state.get("member", 0)), json.dumps(state.get("boards", {}))]
    command = REMOTE % " ".join(map(shlex.quote, seen))
    try:
        result = subprocess.run(["ssh", "-oBatchMode=yes", "-oConnectTimeout=8", os.environ["BBS_HOST"], command],
                                input=script, capture_output=True, timeout=40)
    except subprocess.TimeoutExpired:
        return ["The BBS computer doesn't answer."], None
    shown, _, news = result.stdout.decode(errors="replace").partition("NEWS\n")
    if not shown:
        return ["The BBS computer doesn't answer."], None
    wrong = problems(shown)
    try:
        return wrong, json.loads(news.strip().splitlines()[-1])
    except (IndexError, ValueError):
        return wrong or ["The BBS can't read its members and boards."], None


def tell(subject, text, level):
    # https://docs.ntfy.sh/publish/ lists these headers.
    headers = {"Title": subject, "Priority": "urgent" if level == "alert" else "default"}
    request = urllib.request.Request(os.environ["NTFY_URL"], text.encode(), headers, method="POST")
    urllib.request.urlopen(request, timeout=15).close()


def main():
    state = json.loads(STATE.read_text()) if STATE.exists() else {}
    messages = decide(state, *look(state))
    for message in messages:
        print(*message)
        tell(*message)
    STATE.parent.mkdir(parents=True, exist_ok=True)
    temp = STATE.with_suffix(".new")
    temp.write_text(json.dumps(state))
    temp.replace(STATE)


if __name__ == "__main__":
    sys.exit(main())
