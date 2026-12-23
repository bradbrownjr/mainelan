"""Save or restore the private files this computer needs to run MaineLAN. Git holds everything else.

SSH keys are left out. A new computer makes its own.
"""
from datetime import datetime, timezone
import io
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tarfile

HOME = Path.home()
KEY = HOME / ".config/mainelan/recovery.agekey"
DEST = "/mnt/user/backups/MaineLAN"
# Relative to the home folder. The recovery key is left out, since it opens this archive.
FILES = [".config/mainelan/config", ".config/mainelan/eepsites.txt", ".config/namecheap-cpanel/lynwood.env",
         "bin/sync_public_caddy_dns.py", "Documents/MaineLAN publishing guide.md"]
FOLDER = "mainelan-ops"
SSH_HOSTS = ".config/mainelan/ssh-hosts"


def ssh_hosts(config, names):
    """The entries for our servers from an SSH config, without this computer's key files."""
    kept, keep = [], False
    for line in config.splitlines():
        words = line.split()
        if words and words[0].lower() in ("host", "match"):
            keep = words[0].lower() == "host" and bool(set(words[1:]) & set(names))
        if keep and words and words[0].lower() not in ("identityfile", "identitiesonly"):
            kept.append(line)
    return "\n".join(kept) + "\n" if kept else ""


def collect(home):
    config = (home / ".config/mainelan/config").read_text()
    servers = [v.strip("\"'").rpartition("@")[2] for v in re.findall(r"^\w+=(.*)$", config, re.MULTILINE)]
    ssh = home / ".ssh/config"
    hosts = ssh_hosts(ssh.read_text() if ssh.exists() else "", servers)
    paths = [home / name for name in FILES]
    paths += [p for p in sorted((home / FOLDER).rglob("*")) if "__pycache__" not in p.parts]
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w:gz") as tar:
        for path in paths:
            if path.is_file() and not path.is_symlink():
                tar.add(path, arcname=str(path.relative_to(home)))
        entry = tarfile.TarInfo(SSH_HOSTS)
        entry.size, entry.mode = len(hosts.encode()), 0o600
        tar.addfile(entry, io.BytesIO(hosts.encode()))
    return out.getvalue()


def unpack(data, home):
    """Put back what is missing. A file already here is never replaced."""
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
        for item in tar:
            if not item.isfile() or item.name.startswith("/") or ".." in Path(item.name).parts:
                raise ValueError("Unexpected file in the backup")
            path = home / item.name
            if path.exists():
                print("kept     ", item.name)
                continue
            for folder in reversed(path.relative_to(home).parents):
                if not (home / folder).exists():
                    (home / folder).mkdir(mode=0o700)
            handle = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, item.mode & 0o700)
            with open(handle, "wb") as stream:
                stream.write(tar.extractfile(item).read())
            print("restored ", item.name)


def ssh(host, command, data=None):
    return subprocess.run(["ssh", "-oBatchMode=yes", "--", host, command], input=data, check=True,
                          stdout=subprocess.PIPE).stdout


def age(*args, data):
    return subprocess.run(["age", *args], input=data, check=True, stdout=subprocess.PIPE).stdout


def backup(host):
    recipient = subprocess.run(["age-keygen", "-y", str(KEY)], check=True, capture_output=True, text=True).stdout.strip()
    data = collect(HOME)
    sealed = age("-r", recipient, data=data)
    name = f"computer-{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}.tar.gz.age"
    target = shlex.quote(f"{DEST}/{name}")
    ssh(host, f"set -eu; umask 077; mkdir -p {DEST}; test ! -e {target}; cat > {target}.part; "
              f"mv {target}.part {target}", sealed)
    if age("-d", "-i", str(KEY), data=ssh(host, f"cat {target}")) != data:
        raise ValueError("The saved copy doesn't match. Try the backup again.")
    with tarfile.open(fileobj=io.BytesIO(data)) as tar:
        print(f"Verified {len(tar.getnames())} files in {name}")


def restore(host):
    names = ssh(host, f"ls {DEST}").decode().split()
    saved = sorted(n for n in names if re.fullmatch(r"computer-\d{8}T\d{6}Z\.tar\.gz\.age", n))
    if not saved:
        raise ValueError(f"There is no computer backup in {DEST}")
    print("Using", saved[-1])
    unpack(age("-d", "-i", str(KEY), data=ssh(host, f"cat {DEST}/{saved[-1]}")), HOME)


if __name__ == "__main__":
    {"backup": backup, "restore": restore}[sys.argv[1]](sys.argv[2])
