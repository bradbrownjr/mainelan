"""Run on the Unraid host. Keep public HTML separate from release metadata."""
from datetime import datetime, timezone
import fcntl
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from xml.etree import ElementTree

ROOT = Path("/mnt/user/media/Text/www")
I2P = Path("/mnt/user/appdata/mainelan")
GEMINI = Path("/mnt/user/appdata/agate/content/gemini.mainelan.net")
GOPHER = Path("/mnt/user/appdata/gophernicus/gopher")
RNS_DATA = Path("/mnt/user/appdata/rns-apps/data/apps")
LIVE = ROOT / "mainelan-live"
RELEASES = ROOT / ".mainelan-releases"
LEGACY = ROOT / "mainelan"
PAGES = ["index.html", "about/index.html", "community/index.html", "i2p/index.html",
         "reticulum/index.html", "gopher-gemini/index.html", "404.html", "site.css",
         "mark.svg", "naples.jpg", "bridgton.jpg", "sitemap.xml"]
STATUS = "status/index.html"
# Pinned so a rebuild years from now gives the same pages. Pull it on Unraid before changing it here.
HUGO = "ghcr.io/gohugoio/hugo:v0.173.0@sha256:2999045be0c79080ea9a748daa946ef422350040b91e5c1af5c7330763100250"
# Releases from before the bulletin lack these, so only new builds must have them.
BULLETINS = ["bulletins/index.html", "bulletins/index.xml", "bulletins/atom.xml"]
LABELS = {"ok": "Reached", "failed": "No response", "unknown": "Unknown"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def render(template, snapshot, *, html=True):
    require(len(snapshot) in (3, 5, 6), "Unexpected status data")
    stamp, *states = snapshot
    if len(states) == 2:
        states.extend(["unknown"] * 2)
    elif len(states) == 5:
        del states[2]  # Saved before the I2P check was removed.
    parsed = datetime.strptime(stamp, "%Y-%m-%d %H:%M UTC")
    result = template.replace("Awaiting first check", parsed.strftime("%Y-%m-%d %H:%M UTC"))
    names = ["Web", "Gateway", "Gopher", "Gemini"]
    # Releases from before the I2P check was removed still list it after a rollback.
    result = result.replace("I2P check pending", LABELS["unknown"])
    for name, state in zip(names, states):
        placeholder = name + " check pending"
        label = LABELS[state]
        if html and state == "ok":
            label = '<span class="ok">Reached</span>'
        result = result.replace(placeholder, label)
    return result


def atomic_text(path, text):
    with tempfile.NamedTemporaryFile(dir=path.parent, mode="w", delete=False) as out:
        out.write(text)
    temp = Path(out.name)
    temp.chmod(0o644)
    temp.replace(path)


def refresh(site, snapshot):
    if site != LEGACY:
        template = (site.parent / "status-template").read_text()
        atomic_text(site / STATUS, render(template, snapshot))


def refresh_eepsite(snapshot):
    # Only shared check results flow into the independently deployed I2P site.
    template = I2P / "status-template"
    if template.is_file():
        atomic_text(I2P / "eepsite/status.html", render(template.read_text(), snapshot))


def refresh_gemini(snapshot):
    template = I2P / "gemini-status-template"
    if template.is_file() and GEMINI.is_dir():
        atomic_text(GEMINI / "status.gmi", render(template.read_text(), snapshot, html=False))


def refresh_gopher(snapshot):
    template = I2P / "gopher-template.json"
    if template.is_file() and GOPHER.is_dir():
        mirror = json.loads(template.read_text())
        items = mirror["items"]
        status = render(items["0/status.txt"], snapshot, html=False)
        atomic_text(GOPHER / "status.txt", status)
        if RNS_DATA.is_dir():
            items["0/status.txt"] = status
            atomic_text(RNS_DATA / "gopher.json", json.dumps(mirror))


def validate(site):
    for name in PAGES + ([] if site == LEGACY else [STATUS]):
        require((site / name).stat().st_size, "Empty file " + name)
    require("MaineLAN" in (site / "index.html").read_text(), "Missing homepage")
    if site != LEGACY:
        template = (site.parent / "status-template").read_text()
        for marker in ["Awaiting first check", "Web check pending", "Gateway check pending"]:
            require(template.count(marker) == 1, "Missing status marker " + marker)


def switch(site):
    link = ROOT / ".mainelan-next"
    link.unlink(missing_ok=True)
    link.symlink_to(site.relative_to(ROOT))
    link.replace(LIVE)


def verify(site):
    paths = ["", "about/", "community/", "i2p/", "reticulum/", "gopher-gemini/", "site.css"]
    if site != LEGACY:
        paths.append("status/")
    paths.extend(name.removesuffix("index.html") for name in BULLETINS if (site / name).is_file())
    for path in paths:
        req = urllib.request.Request("http://127.0.0.1/" + path, headers={"Host": "mainelan.net"})
        with urllib.request.urlopen(req, timeout=5) as response:
            expected = site / path if path.endswith((".css", ".xml")) else site / path / "index.html"
            require(response.read() == expected.read_bytes(), "Caddy mismatch at /" + path)


def activate(site):
    validate(site)
    previous = LIVE.resolve(strict=True)
    if (RELEASES / "latest.json").exists():
        refresh(site, json.loads((RELEASES / "latest.json").read_text()))
    switch(site)
    try:
        verify(site)
    except BaseException:
        switch(previous)
        print("Restored", previous, file=sys.stderr)
        raise
    print("Serving", site, "previously", previous)


def edition_paths():
    # The live I2P directory and any independently curated menus are never targets.
    paths = {}
    shared = ["about", "community", "reticulum", "i2p", "gopher-gemini", "bulletins"]
    for name in shared + ["index", "help"]:
        paths["eepsite/" + name + ".html"] = I2P / "eepsite" / (name + ".html")
    paths["eepsite/site.css"] = I2P / "eepsite/site.css"
    for name in shared + ["index"]:
        paths["gemini/" + name + ".gmi"] = GEMINI / (name + ".gmi")
    for name in shared:
        paths["gopher/" + name + ".txt"] = GOPHER / (name + ".txt")
    paths["gopher/gophermap"] = GOPHER / "gophermap"
    paths["eepsite/status.html"] = I2P / "status-template"
    paths["gemini/status.gmi"] = I2P / "gemini-status-template"
    paths["mirror"] = I2P / "gopher-template.json"
    return paths


def validate_bundle(files):
    paths = edition_paths()
    require(set(files) == set(paths) | {"gopher/status.txt"}, "Unexpected edition files")
    for key, path in paths.items():
        require(path.parent.is_dir() and not path.is_symlink(), "Check edition destination " + key)
        require(isinstance(files[key], str) and files[key].strip(), "Empty file " + key)
    items = json.loads(files["mirror"])["items"]
    for key, text in files.items():
        if key.startswith("gopher/") and key.endswith(".txt"):
            require(items["0" + key[6:]] == text, "Mirror mismatch " + key)
    for key in ("gopher/status.txt", "gemini/status.gmi", "eepsite/status.html"):
        require("Awaiting first check" in files[key], "Missing status template")


def local_navigation(files):
    # Add only links to the native directories. Never copy listings to the mirror.
    local = dict(files)
    if (GEMINI / "directory.gmi").is_file():
        local["gemini/index.gmi"] += "=> directory.gmi Explore other Gemini capsules\n"
    if (GOPHER / "directory/gophermap").is_file():
        local["gopher/gophermap"] += "1Explore other Gopher menus\t/directory/\tgopher.mainelan.net\t70\n"
    return local


def write_editions(files):
    paths = edition_paths()
    for key, path in paths.items():
        if files[key] is None:
            path.unlink(missing_ok=True)
        else:
            atomic_text(path, files[key])
    snapshot = json.loads((RELEASES / "latest.json").read_text())
    refresh_eepsite(snapshot)
    refresh_gemini(snapshot)
    refresh_gopher(snapshot)


def activate_all(target, files):
    previous = LIVE.resolve(strict=True)
    saved = {key: path.read_text() if path.exists() else None for key, path in edition_paths().items()}
    recovery = I2P / "edition-rollback"
    recovery.mkdir(mode=0o700, exist_ok=True)
    backup = recovery / (target.name + ".json")
    require(not backup.exists(), "This commit was already released with --all, or that release was interrupted. "
            "See Combined publishing in docs/operations.md")
    atomic_text(backup, json.dumps({"previous": previous.parent.name, "files": saved}))
    try:
        write_editions(local_navigation(files))
        activate(target / "public")
    except BaseException:
        write_editions(saved)
        backup.unlink()
        raise


def undo_all(revision):
    require(re.fullmatch("[0-9a-f]{40}", revision), "Invalid release")
    require(LIVE.resolve() == RELEASES / revision / "public", "Only undo the active release")
    backup = I2P / "edition-rollback" / (revision + ".json")
    saved = json.loads(backup.read_text())
    previous = saved["previous"]
    require(re.fullmatch("[0-9a-f]{40}", previous), "Invalid previous revision")
    current = {key: path.read_text() for key, path in edition_paths().items()}
    try:
        write_editions(saved["files"])
        activate(RELEASES / previous / "public")
    except BaseException:
        write_editions(current)
        raise
    # Allow the same commit to be released again.
    backup.unlink()


def build(mode, revision):
    require(re.fullmatch("[0-9a-f]{40}", revision), "Expected Git commit")
    with tempfile.TemporaryDirectory(dir=RELEASES) as tmp:
        stage = Path(tmp)
        src, out = stage / "source", stage / "public"
        src.mkdir()
        out.mkdir()
        subprocess.run(["tar", "xf", "-", "-C", str(src)], check=True)
        require(not any(p.is_symlink() for p in src.rglob("*")), "Unexpected source link")
        files = None
        if mode in ("--all", "--check-all"):
            bundle = src / ".editions.json"
            files = json.loads(bundle.read_text())
            bundle.unlink()
            validate_bundle(files)
        subprocess.run(["docker", "run", "--rm", "--pull=never", "--network", "none", "--user", "0:0",
                        "-e", "HUGO_CACHEDIR=/tmp/hugo", "--entrypoint", "hugo", "-v", f"{src}:/src", "-v", f"{out}:/out",
                        "-w", "/src", HUGO, "--destination", "/out",
                        "--panicOnWarning"], check=True)
        shutil.copyfile(out / STATUS, stage / "status-template")
        validate(out)
        for name in BULLETINS:
            require((out / name).is_file(), "Missing " + name)
            if name.endswith(".xml"):
                ElementTree.parse(out / name)
        print("Validated", revision)
        if mode in ("publish", "--all"):
            target = RELEASES / revision
            if target.exists():
                # An earlier attempt built this commit. Activate that copy.
                print("Using the existing build of", revision)
            else:
                stage.chmod(0o755)
                stage.rename(target)
            if files:
                activate_all(target, files)
            else:
                activate(target / "public")


def main(mode, *args):
    RELEASES.mkdir(exist_ok=True)
    with (RELEASES / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if mode in ("--check", "publish", "--all", "--check-all"):
            build(mode, *args)
        elif mode == "--undo-all":
            undo_all(*args)
        elif mode == "--list":
            print("Active", LIVE.resolve())
            print("legacy")
            for d in sorted(RELEASES.iterdir(), key=lambda p: p.stat().st_mtime):
                if (d / "public").is_dir():
                    print(d.name)
        elif mode == "--rollback":
            name, = args
            require(name == "legacy" or re.fullmatch("[0-9a-f]{40}", name), "Invalid release")
            activate(LEGACY if name == "legacy" else RELEASES / name / "public")
        elif mode == "status":
            snapshot = json.load(sys.stdin)
            refresh(LIVE.resolve(strict=True), snapshot)
            atomic_text(RELEASES / "latest.json", json.dumps(snapshot))
            refresh_eepsite(snapshot)
            refresh_gemini(snapshot)
            refresh_gopher(snapshot)
        else:
            raise ValueError("Unknown operation")


if __name__ == "__main__":
    main(*sys.argv[1:])
