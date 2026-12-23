"""Edit the site listings kept inside I2P, Gopher and Gemini. They stay out of Git."""
from datetime import datetime
import difflib
import json
from pathlib import Path
import shlex
import subprocess
import tempfile
from urllib.parse import urlsplit

from eepsite.build import build as build_eepsite, listings
from ops.release import GEMINI, GOPHER, I2P

EEPSITES = Path.home() / ".config/mainelan/eepsites.txt"
HEADER = """# Eepsites listed on MaineLAN's I2P directory page.
# One per line: Name | address.i2p | Short description
# Use the address alone, with no http:// and no page. Ask the operator first.
# Lines that start with # are ignored.
"""
LIVE = {"i2p": I2P / "eepsite/directory.html", "gopher": GOPHER / "directory/gophermap",
        "gemini": GEMINI / "directory.gmi"}


def eepsites(text):
    """Turn the plain list into the entries eepsite/build.py expects."""
    rows = []
    for number, line in enumerate(text.splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        parts = [part.strip() for part in line.split("|")]
        if len(parts) != 3 or not all(parts):
            raise ValueError(f"Line {number}: use Name | address.i2p | Short description")
        rows.append(dict(zip(("name", "host", "description"), parts)))
    listings(rows)
    return rows


def check_gopher(text):
    if not text.isascii():
        raise ValueError("Use plain keyboard characters. Gopher clients may not show others.")
    for number, line in enumerate(text.splitlines(), 1):
        fields = line.split("\t")
        if len(fields) == 1:
            if "|" not in line and not line.startswith("="):
                continue
            raise ValueError(f"Line {number}: separate the parts of a link with the Tab key")
        if len(fields) != 4 or len(fields[0]) < 2 or not fields[2] or not fields[3].isdigit():
            raise ValueError(f"Line {number}: a link is 1Name, path, host and port, with one Tab between each")


def check_gemini(text):
    for number, line in enumerate(text.splitlines(), 1):
        if line.startswith("=>"):
            parts = line[2:].split(None, 1)
            if len(parts) != 2 or not (parts[0].startswith("gemini://") or
                                       "/" not in parts[0] and parts[0].endswith(".gmi")):
                raise ValueError(f"Line {number}: use => gemini://address/ Name")
        elif "gemini://" in line:
            raise ValueError(f"Line {number}: start a link with =>")


def clean(name, about):
    name, about = " ".join(name.split()), " ".join(about.split())
    if not name or not about:
        raise ValueError("A listing needs a name and a few words about it.")
    return name, about


def add_line(text, new, last):
    """Put a listing after the last one for which last(line) is true, or at the end."""
    lines = text.splitlines()
    spot = max((n for n, line in enumerate(lines, 1) if last(line)), default=len(lines))
    return "\n".join(lines[:spot] + [new] + lines[spot:]) + "\n"


def add_i2p(text, name, address, about):
    host = address.removeprefix("http://").rstrip("/")
    if "|" in name + about:
        raise ValueError("Leave out the | character. It separates the parts of a listing.")
    return text.rstrip("\n") + f"\n{name} | {host} | {about}\n"


def add_gopher(text, name, address, about):
    url = urlsplit(address if "://" in address else "gopher://" + address)
    if url.scheme != "gopher" or not url.hostname:
        raise ValueError("Use an address like gopher://gopher.example.org/")
    kind, selector = (url.path[1], url.path[2:] or "/") if len(url.path) > 1 else ("1", "/")
    return add_line(text, f"{kind}{name} - {about}\t{selector}\t{url.hostname}\t{url.port or 70}",
                    lambda line: "\t" in line and line.split("\t")[2] != "gopher.mainelan.net")


def add_gemini(text, name, address, about):
    url = urlsplit(address if "://" in address else "gemini://" + address)
    if url.scheme != "gemini" or not url.hostname:
        raise ValueError("Use an address like gemini://example.org/")
    return add_line(text, f"=> {url._replace(path=url.path or '/').geturl()} {name} - {about}",
                    lambda line: line.startswith("=> gemini://"))


def fetch(host, path):
    return subprocess.run(["ssh", "-oBatchMode=yes", host, "cat " + shlex.quote(str(path))],
                          check=True, capture_output=True).stdout.decode()


def install(host, path, text, saved=I2P / "directory-backups"):
    """Keep the old copy, then swap in the new one in a single step."""
    copy = f"{saved}/{path.name}-{datetime.now():%Y%m%dT%H%M%S}"
    target, copy, folder = (shlex.quote(str(p)) for p in (path, copy, saved))
    subprocess.run(["ssh", "-oBatchMode=yes", host,
                    f"set -eu; mkdir -p {folder}; cp -p {target} {copy}; cat > {folder}/new; "
                    f"chmod 644 {folder}/new; mv {folder}/new {target}"],
                   input=text.encode(), check=True)
    if fetch(host, path) != text:
        raise ValueError(f"The live copy doesn't match. The old one is on the server at {copy}")


def eepsite_list(live):
    if not EEPSITES.exists():
        if '<li><a rel="noreferrer"' in live:
            raise ValueError(f"The live page has listings but {EEPSITES} is missing. Restore it first.")
        EEPSITES.write_text(HEADER)
        EEPSITES.chmod(0o600)
    return EEPSITES


def page(kind, text):
    """Check the operator's text and return the page to publish."""
    if kind != "i2p":
        {"gopher": check_gopher, "gemini": check_gemini}[kind](text)
        return text
    with tempfile.TemporaryDirectory() as td:
        rows = Path(td) / "rows.json"
        rows.write_text(json.dumps(eepsites(text)))
        build_eepsite(Path(td) / "site", rows)
        return (Path(td) / "site/directory.html").read_text()


def publish(kind, host, live, new, confirm):
    changes = list(difflib.unified_diff(live.splitlines(), new.splitlines(), "live", "new", lineterm="", n=0))
    if not changes:
        print("No changes.")
        return False
    print("\n" + "\n".join(changes[2:]) + "\n")
    if not confirm("Publish this directory?"):
        print("Nothing was published.")
        return False
    install(host, LIVE[kind], new)
    print("The new directory is live.")
    return True


def add(kind, host, name, address, about, confirm):
    name, about = clean(name, about)
    live = fetch(host, LIVE[kind])
    old = eepsite_list(live).read_text() if kind == "i2p" else live
    text = {"i2p": add_i2p, "gopher": add_gopher, "gemini": add_gemini}[kind](old, name, address.strip(), about)
    done = publish(kind, host, live, page(kind, text), confirm)
    if done and kind == "i2p":
        EEPSITES.write_text(text)
    return done


def edit(kind, host, editor, confirm):
    live = fetch(host, LIVE[kind])
    with tempfile.TemporaryDirectory() as td:
        if kind == "i2p":
            work = eepsite_list(live)
        else:
            work = Path(td) / LIVE[kind].name
            work.write_text(live)
        while True:
            editor(work)
            try:
                new = page(kind, work.read_text())
                break
            except ValueError as problem:
                print(f"\n{problem}")
                if not confirm("Go back and fix it?"):
                    print("Nothing was published.")
                    return False
        return publish(kind, host, live, new, confirm)


def nomadnet(host, **request):
    """Ask the gateway to list its categories or add a node, through its own checks."""
    source = Path(__file__).with_name("nomadnet_listing.py").read_text()
    result = subprocess.run(["ssh", "-oBatchMode=yes", host,
                             shlex.join(["docker", "exec", "-i", "rns-apps", "python3", "-c", source])],
                            input=json.dumps(request).encode(), check=True, capture_output=True)
    return json.loads(result.stdout)
