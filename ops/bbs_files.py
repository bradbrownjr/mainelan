"""Keep the BBS Software files on the BBS current: SyncTERM's newest builds, Synchronet's newest release and the
Synchronet source this BBS runs.

It runs once a week from the mainelan-files timer, or any time with: ./ops/bbs_files.sh
SyncTERM comes from the places syncterm.bbsdev.net links to. Each file is checked before it replaces the old one,
and the old one stays if anything goes wrong. ntfy says what changed.
"""
from dataclasses import dataclass
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
import zipfile

GITLAB = "https://gitlab.synchro.net/api/v4/projects/Deuce%2Fsyncterm"
SOURCE = "https://syncterm.bbsdev.net/syncterm-src.tgz"
SIGNED = "https://api.github.com/repos/DERDORKS/syncterm-releases/releases/latest"
SYNCHRONET = "ftp://ftp.synchro.net/"  # Lists every release, but refuses some downloads
WEB = "https://web.synchro.net/Synchronet/"  # Has the same files
PACKAGE = "build-ci/packages/syncterm-build.zip"
RADIO = "SyncTERM Radio on this BBS needs a build from late December 2026 or newer."
# The build's name on GitLab, our file name, and what it's for. The BBS's list shows only 8 letters of a name. These are the builds syncterm.bbsdev.net links to.
BUILDS = [("windows-msvc: [x64]", "ST-Win64.zip", "64-bit Windows", "Unzip it anywhere and run syncterm.exe."),
          ("windows-msvc: [x86]", "ST-Win32.zip", "32-bit Windows", "Unzip it anywhere and run syncterm.exe."),
          ("macos-universal", "ST-Mac.zip", "Mac", "Not signed, so macOS will ask before opening it. STMacSgn.dmg "
           "is easier to install, but can be a few weeks older."),
          ("linux-gcc", "ST-Lin64.zip", "64-bit Linux", "For PCs with an Intel or AMD processor."),
          ("linux-arm64", "ST-ARM64.zip", "Linux on ARM", "For a Raspberry Pi with a 64-bit system, and other ARM computers.")]
RELEASES = [("sbbs", "zip", "Synchronet {} for Windows", "The full BBS. Unzip it and run the installer inside."),
            ("ssrc", "tgz", "Synchronet {} for Linux, part 1 of 2", "The source code. Unpack both parts in one folder, then follow wiki.synchro.net/install:nix"),
            ("srun", "tgz", "Synchronet {} for Linux, part 2 of 2", "Its menus, settings and scripts. Get part 1 too.")]

# Runs in the BBS's VM as the BBS's own user. It gets the file through standard input.
REMOTE = r'''
import hashlib, json, os, subprocess, sys
folder, notes = "/sbbs/data/dirs/bbs", "/sbbs/data/bbs_files.json"
have = json.load(open(notes)) if os.path.exists(notes) else {}
have = {key: item for key, item in have.items() if os.path.exists(f"{folder}/{item['name']}")}
git = ["git", "-c", "safe.directory=*", "-C", "/sbbs/repo"]
if sys.argv[1] == "list":
    said = subprocess.run([*git, "log", "-1", "--format=%H %cs"], capture_output=True, text=True, check=True).stdout.split()
    print(json.dumps({"have": have, "running": said}))
    raise SystemExit
item = json.loads(sys.argv[2])
os.makedirs(folder, exist_ok=True)
part = f"{folder}/.{item['name']}.part"
try:
    with open(part, "wb") as out:
        if item["key"] == "running":
            tree = subprocess.Popen([*git, "archive", "--prefix=synchronet/", item["version"]], stdout=subprocess.PIPE)
            subprocess.run(["gzip", "-n"], stdin=tree.stdout, stdout=out, check=True)
            if tree.wait():
                raise SystemExit("Couldn't pack the source")
        else:
            seen = hashlib.sha256()
            while data := sys.stdin.buffer.read(1 << 20):
                seen.update(data)
                out.write(data)
            if seen.hexdigest() != item["sha256"]:
                raise SystemExit("The file arrived damaged")
    os.replace(part, f"{folder}/{item['name']}")
finally:
    if os.path.exists(part):
        os.unlink(part)
old = have.get(item["key"], {}).get("name")
script = """var item = %s, old = %s, base = new FileBase("bbs");
if (!base.open()) throw new Error("Can't open the file list: " + base.last_error);
if (base.get(item.name)) base.remove(item.name, false);
if (!base.add({name: item.name, desc: item.desc, extdesc: item.about, from: system.operator}, false))
    throw new Error("Can't list the file: " + base.last_error);
if (old && old != item.name && base.get(old)) base.remove(old, true);
base.close(); print("listed");""" % (json.dumps(item), json.dumps(old))
said = subprocess.run(["/sbbs/exec/jsexec", "-n", "-c", "/sbbs/ctrl", "-r", script], capture_output=True, text=True, stdin=subprocess.DEVNULL)
if "listed" not in said.stdout:
    raise SystemExit("The BBS didn't list it: " + (said.stdout + said.stderr)[-400:])
have[item["key"]] = {"name": item["name"], "version": item["version"]}
with open(notes + ".new", "w") as out:
    json.dump(have, out)
os.replace(notes + ".new", notes)
'''


@dataclass
class Item:
    key: str
    name: str
    version: str  # When this changes, there's a new file.
    desc: str  # Synchronet's lists have room for 58 characters.
    about: str
    url: str = ""
    size: int = 0
    sha256: str = ""
    product: str = ""  # A name that has to be inside the program


def fetch(url):
    with urllib.request.urlopen(url, timeout=60) as reply:
        return reply.read()


def day(stamp):
    when = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    return f"{when:%b} {when.day}, {when.year}"


def syncterm(fetch=fetch):
    pipeline = json.loads(fetch(f"{GITLAB}/pipelines?ref=master&status=success&per_page=1"))[0]
    jobs = {job["name"]: job for job in json.loads(fetch(f"{GITLAB}/pipelines/{pipeline['id']}/jobs?per_page=100"))}
    built = day(pipeline["created_at"])
    out = []
    for job, name, system, note in BUILDS:
        out.append(Item(name, name, pipeline["sha"], f"SyncTERM for {system}, {built}",
                        f"SyncTERM, the terminal program we recommend for calling this BBS.\nFor {system}. Test build from {built}.\n{note}\n{RADIO}\n"
                        "From syncterm.bbsdev.net", f"{GITLAB}/jobs/{jobs[job]['id']}/artifacts/{PACKAGE}", product="SyncTERM"))
    # The source on the site is remade every night, so take it only when the builds change too.
    out.append(Item("ST-Src.tgz", "ST-Src.tgz", pipeline["sha"], f"SyncTERM source code, {built}",
                    "Everything needed to build SyncTERM yourself.\nFrom syncterm.bbsdev.net", SOURCE))
    return out


def signed(fetch=fetch):
    release = json.loads(fetch(SIGNED))
    asset = next(a for a in release["assets"] if a["name"].endswith(".dmg"))
    built = day(release["published_at"])
    return [Item("STMacSgn.dmg", "STMacSgn.dmg", release["tag_name"], f"SyncTERM for Mac, signed, {built}",
                 f"SyncTERM, the terminal program we recommend for calling this BBS.\nFor macOS 11 or newer. Test build from {built}, signed and "
                 f"checked by Apple.\n{RADIO}\nBy HM Derdoc, linked from syncterm.bbsdev.net",
                 asset["browser_download_url"], asset["size"], asset["digest"].removeprefix("sha256:"))]


def synchronet(fetch=fetch):
    """The newest release that has all three files. Names are like sbbs321e.zip, for version 3.21e."""
    listing = {line.split()[-1]: int(line.split()[4]) for line in fetch(SYNCHRONET).decode(errors="replace").splitlines()
               if len(line.split()) >= 9}
    versions = [set(re.findall(rf"^{start}(\d{{3}}[a-z])\.{end}$", "\n".join(listing), re.M)) for start, end, _, _ in RELEASES]
    newest = max(set.intersection(*versions))
    shown = f"{newest[0]}.{newest[1:]}"
    return [Item(start, f"{start}{newest}.{end}", newest, desc.format(shown), f"{desc.format(shown)}.\n{note}\nThis BBS runs a newer test "
                 "version of Synchronet. Start with this release.\nFrom web.synchro.net", f"{WEB}{start}{newest}.{end}", listing[f"{start}{newest}.{end}"])
            for start, end, desc, note in RELEASES]


def running(commit, made):
    made = day(made)
    return [Item("running", "SBBS-Our.tgz", commit, f"The Synchronet source this BBS runs, {made}",
                 f"The exact source code this BBS was built from, dated {made}.\nIt's a test version. For your own BBS, start with the newest release.\n"
                 f"Commit {commit[:12]} at gitlab.synchro.net/main/sbbs")]


def check(path, item):
    """Raise ValueError unless the whole file arrived and opens."""
    size = path.stat().st_size
    if item.size and size != item.size:
        raise ValueError(f"{size} bytes in place of {item.size}")
    if item.sha256 and digest(path) != item.sha256:
        raise ValueError("wrong checksum")
    if path.suffix == ".zip":
        with zipfile.ZipFile(path) as archive:
            if bad := archive.testzip():
                raise ValueError(f"{bad} is damaged")
            if item.product and not any(item.product.encode() in archive.read(name) for name in archive.namelist()):
                raise ValueError(f"no {item.product} inside")
    elif path.suffix == ".tgz":
        with tarfile.open(path) as archive:
            if sum(1 for _ in archive) < 10:
                raise ValueError("almost empty")
    elif not item.sha256:
        raise ValueError("nothing to check it against")


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def remote(*args, stdin=None):
    command = "cd / && sudo -u sbbs " + shlex.join(["python3", "-c", REMOTE, *args])
    done = subprocess.run(["ssh", "-oBatchMode=yes", "-oConnectTimeout=10", os.environ["BBS_HOST"], command],
                          stdin=stdin or subprocess.DEVNULL, capture_output=True, text=True, timeout=1800)
    if done.returncode:
        raise OSError(done.stderr.strip()[-400:] or "The BBS computer doesn't answer")
    return done.stdout


def send(item):
    if item.key == "running":  # The VM packs its own copy.
        remote("put", json.dumps(vars(item)))
        return
    work = Path.home() / ".cache/mainelan-files"
    work.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=work) as folder:
        path = Path(folder) / item.name
        with urllib.request.urlopen(item.url, timeout=60) as reply, path.open("wb") as out:
            while data := reply.read(1 << 20):
                out.write(data)
            length = reply.headers.get("Content-Length")
        item.size = item.size or int(length or 0)
        check(path, item)
        item.sha256 = digest(path)
        with path.open("rb") as stream:
            remote("put", json.dumps(vars(item)), stdin=stream)


def tell(subject, text):
    # https://docs.ntfy.sh/publish/ lists these headers.
    request = urllib.request.Request(os.environ["NTFY_URL"], text.encode(), {"Title": subject}, method="POST")
    urllib.request.urlopen(request, timeout=15).close()


def update(state, sources, send):
    """Send each file whose version has changed. Returns what was added and what went wrong."""
    added, wrong = [], []
    for title, source in sources:
        try:
            items = source()
        except Exception as error:  # A site is down or has changed. The others can still go ahead.
            wrong.append(f"{title}: {error!r}")
            continue
        for item in items:
            if state.get(item.key, {}).get("version") == item.version:
                continue
            try:
                send(item)
            except Exception as error:  # The next run tries again.
                wrong.append(f"{item.name}: {error}")
                continue
            added.append(item.desc)
            print("Added", item.name, flush=True)
    return added, wrong


def main():
    seen = json.loads(remote("list"))
    added, wrong = update(seen["have"], [("SyncTERM", syncterm), ("SyncTERM for Mac", signed), ("Synchronet", synchronet),
                                         ("Our Synchronet source", lambda: running(*seen["running"]))], send)
    lines = [f"New: {desc}" for desc in added] + [f"Kept the old file. {problem}"[:300] for problem in wrong]
    print("\n".join(lines) or "Everything is current.")
    if lines:
        tell("BBS files: some didn't update" if wrong else "BBS files updated", "\n".join(lines)[:3900])
    return bool(wrong)


if __name__ == "__main__":
    sys.exit(main())
