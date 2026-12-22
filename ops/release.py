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
LABELS = {"ok": "Reached", "failed": "No response", "unknown": "Unknown"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def render(template, snapshot, *, html=True):
    stamp, web, gateway = snapshot
    parsed = datetime.strptime(stamp, "%Y-%m-%d %H:%M UTC")
    result = template.replace("Awaiting first check", parsed.strftime("%Y-%m-%d %H:%M UTC"))
    for placeholder, state in [("Web check pending", web), ("Gateway check pending", gateway)]:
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
    for path in paths:
        req = urllib.request.Request("http://127.0.0.1/" + path, headers={"Host": "mainelan.net"})
        with urllib.request.urlopen(req, timeout=5) as response:
            expected = site / path if path.endswith(".css") else site / path / "index.html"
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


def build(mode, revision):
    require(re.fullmatch("[0-9a-f]{40}", revision), "Expected Git commit")
    with tempfile.TemporaryDirectory(dir=RELEASES) as tmp:
        stage = Path(tmp)
        src, out = stage / "source", stage / "public"
        src.mkdir()
        out.mkdir()
        subprocess.run(["tar", "xf", "-", "-C", str(src)], check=True)
        require(not any(p.is_symlink() for p in src.rglob("*")), "Unexpected source link")
        subprocess.run(["docker", "run", "--rm", "--pull=never", "--network", "none",
                        "--entrypoint", "hugo", "-v", f"{src}:/src", "-v", f"{out}:/out",
                        "-w", "/src", "klakegg/hugo:latest", "--destination", "/out",
                        "--panicOnWarning"], check=True)
        shutil.copyfile(out / STATUS, stage / "status-template")
        validate(out)
        print("Validated", revision)
        if mode == "publish":
            target = RELEASES / revision
            require(not target.exists(), "Already built. Use --rollback with this commit.")
            stage.chmod(0o755)
            stage.rename(target)
            activate(target / "public")


def main(mode, *args):
    RELEASES.mkdir(exist_ok=True)
    with (RELEASES / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if mode in ("--check", "publish"):
            build(mode, *args)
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
