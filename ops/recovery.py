"""Stream selected service data on the server or validate a decrypted stream."""
from pathlib import Path
import os
import sqlite3
import sys
import tarfile
import tempfile

BASE = Path("/mnt/user/appdata")
APPS = "rns-apps/data/apps/"
DATABASE = APPS + "bbs.db"
REQUIRED = [
    DATABASE, APPS + "config.json", APPS + "users.json", APPS + "secret.key",
    "rns-apps/data/nomadnet/storage/identity", "rns-apps/data/reticulum/storage/transport_identity",
    "Reticulum-MeshChat/.meshchat/identity", "Reticulum-MeshChat/.reticulum/config",
    "Reticulum-MeshChat/.reticulum/storage/transport_identity",
    "i2p/config/eepsite/mainelan-privKeys.dat",
    "agate/certs/gemini.mainelan.net/key.der", "agate/certs/gemini.mainelan.net/cert.der",
    "mainelan/eepsite/directory.html", "mainelan/gopher-template.json",
    "mainelan/status-template", "mainelan/gemini-status-template",
    "gophernicus/xinetd.conf", "gophernicus/gopher/gophermap",
]


def collect():
    os.chdir(BASE)
    tunnels = list(Path("i2p/config/i2ptunnel.config.d").glob("*-MaineLAN-i2ptunnel.config"))
    if len(tunnels) != 1:
        raise ValueError("Check the MaineLAN tunnel configuration")
    paths = set(map(Path, REQUIRED)) | set(tunnels)
    for folder in ["mainelan/eepsite", "gophernicus/gopher", "agate/content/gemini.mainelan.net",
                   "rns-apps/data/files"]:
        paths.update(p for p in Path(folder).rglob("*") if p.is_file())
    paths.update(Path(APPS).glob("*.json"))
    for name in ["mainelan/Caddyfile", "rns-apps/data/nomadnet/config", "rns-apps/data/reticulum/config"]:
        if Path(name).is_file():
            paths.add(Path(name))
    with tempfile.TemporaryDirectory(dir="/dev/shm") as tmp:
        copy = Path(tmp) / "bbs.db"
        with sqlite3.connect("file:" + DATABASE + "?mode=ro", uri=True) as src, sqlite3.connect(copy) as dest:
            src.backup(dest)
        with tarfile.open(fileobj=sys.stdout.buffer, mode="w|gz", dereference=True) as archive:
            for path in sorted(paths):
                if path.resolve() != BASE / path or not path.is_file():
                    raise ValueError("Check recovery inputs")
                archive.add(copy if str(path) == DATABASE else path, arcname=str(path), recursive=False)
            for name in ("docker-compose.yml", "docker-compose.override.yml"):
                archive.add(Path("/boot/config/plugins/compose.manager/projects/gophernicus") / name,
                            arcname="compose/" + name, recursive=False)


def verify():
    found = set()
    with tarfile.open(fileobj=sys.stdin.buffer, mode="r|gz") as archive:
        for item in archive:
            if not item.isfile() or item.name.startswith("/") or ".." in Path(item.name).parts:
                raise ValueError("Unexpected recovery entry")
            if item.size:
                found.add(item.name)
            if item.name == DATABASE:
                with tempfile.TemporaryDirectory(dir="/dev/shm") as tmp:
                    db = Path(tmp) / "bbs.db"
                    db.write_bytes(archive.extractfile(item).read())
                    with sqlite3.connect(db) as conn:
                        if conn.execute("pragma integrity_check").fetchone() != ("ok",):
                            raise ValueError("Database check failed")
    # Drain the stream so the decryptor authenticates the final chunk.
    while sys.stdin.buffer.read(65536):
        pass
    if set(REQUIRED) - found or not any(k.endswith("-MaineLAN-i2ptunnel.config") for k in found):
        raise ValueError("Incomplete recovery archive")
    print(len(found), "nonempty files verified including service identities and SQLite integrity")


if __name__ == "__main__":
    {"collect": collect, "verify": verify}[sys.argv[1]]()
