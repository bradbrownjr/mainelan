"""Publish only a UTC timestamp and bounded service states. No visitor data."""
from concurrent.futures import ThreadPoolExecutor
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


def check(cmd, marker, timeout, request=None):
    try:
        result = subprocess.run(cmd, input=request, capture_output=True, timeout=timeout)
    except OSError:
        return "unknown"
    except subprocess.TimeoutExpired:
        return "failed"
    if result.returncode in (126, 127, 255) or b"Traceback" in result.stderr:
        return "unknown"
    return "ok" if result.returncode == 0 and marker in result.stdout else "failed"


def small_services():
    # The I2P address and proxy stay in the private operator configuration.
    proxy = os.environ.get("MAINELAN_I2P_PROXY")
    address = os.environ.get("MAINELAN_EEPSITE")
    i2p = "unknown"
    if proxy and address:
        # The first request over an idle tunnel often times out while I2P builds a new one.
        for _ in range(2):
            i2p = check(["curl", "--noproxy", "", "-x", proxy, "-fsS", "--max-time", "25",
                         "http://" + address + "/"], b"MaineLAN on I2P", 27)
            if i2p == "ok":
                break
    gopher = check(["curl", "-fsS", "--max-time", "10", "gopher://gopher.mainelan.net/"],
                   b"iMaineLAN", 12)
    gemini = check(["openssl", "s_client", "-quiet", "-connect", "gemini.mainelan.net:1965",
                    "-servername", "gemini.mainelan.net", "-ignore_unexpected_eof"],
                   b"# MaineLAN", 12, b"gemini://gemini.mainelan.net/\r\n")
    return [i2p, gopher, gemini]


def original_checks():
    web = check(["ssh", "-oBatchMode=yes", "-oConnectTimeout=8", "--",
                 os.environ["MAINELAN_PROBE"], "curl -fsS --max-time 15 https://mainelan.net/"],
                b"<title>MaineLAN", 28)
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "config").write_text(CONFIG)
        gateway = check([HOME / ".local/share/pipx/venvs/nomadnet/bin/python",
                         Path(__file__).with_name("rns_fetch.py"), "--rnsconfig", tmp,
                         "--timeout", "15", NODE, "/page/index.mu"], b"MaineLAN Gateway", 55)
    return [web, gateway]


def measure():
    with ThreadPoolExecutor(max_workers=2) as pool:
        extra = pool.submit(small_services)
        states = original_checks() + extra.result()
    return [datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), *states]


if __name__ == "__main__":
    snapshot = measure()
    print(*snapshot)
    run("status", payload=json.dumps(snapshot).encode())
