"""Publish only a UTC timestamp and two bounded states. No visitor data."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import tempfile

from remote import run

HOME = Path.home()
NODE = "5e2d91eae6e8a721f7f4bed26846aa50"
CONFIG = """[reticulum]
  share_instance = No
[interfaces]
  [[MaineLAN]]
    type = TCPClientInterface
    enabled = yes
    target_host = gateway.mainelan.net
    target_port = 4242
"""


def check(cmd, marker, timeout):
    try:
        result = subprocess.run(cmd, capture_output=True, timeout=timeout)
    except OSError:
        return "unknown"
    except subprocess.TimeoutExpired:
        return "failed"
    if result.returncode in (126, 127, 255) or b"Traceback" in result.stderr:
        return "unknown"
    return "ok" if result.returncode == 0 and marker in result.stdout else "failed"


def measure():
    web = check(["ssh", "-oBatchMode=yes", "-oConnectTimeout=8", "--",
                 os.environ["MAINELAN_PROBE"], "curl -fsS --max-time 15 https://mainelan.net/"],
                b"<title>MaineLAN", 28)
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "config").write_text(CONFIG)
        gateway = check([HOME / ".local/share/pipx/venvs/nomadnet/bin/python",
                         Path(__file__).with_name("rns_fetch.py"), "--rnsconfig", tmp,
                         "--timeout", "15", NODE, "/page/index.mu"], b"MaineLAN Gateway", 55)
    return [datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), web, gateway]


if __name__ == "__main__":
    snapshot = measure()
    print(*snapshot)
    run("status", payload=json.dumps(snapshot).encode())
