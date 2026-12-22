#!/usr/bin/env bash
# Exercise the public route once, without touching the user's normal RNS profile.
set -euo pipefail
cd "$(dirname "$0")"
source ~/.config/mainelan/config
: "${MAINELAN_PROBE:?Set the external SSH probe alias}"
tmp=$(mktemp -d)
cleanup() {
    if [[ -S "$tmp/ssh" ]]; then
        ssh -S "$tmp/ssh" -O exit "$MAINELAN_PROBE" 2>/dev/null || true
    fi
    rm -rf -- "$tmp"
}
trap cleanup EXIT
port=$(python3 -c 'import socket
with socket.socket() as s:
    s.bind(("127.0.0.1", 0))
    print(s.getsockname()[1])')
ssh -o BatchMode=yes -o ConnectTimeout=10 -o ExitOnForwardFailure=yes \
    -M -S "$tmp/ssh" -fNT -L "127.0.0.1:$port:gateway.mainelan.net:4242" "$MAINELAN_PROBE"
python3 -B - "$tmp" "$port" <<'PY'
import subprocess
import sys
from pathlib import Path
from monitor import CONFIG, HOME, NODE

temp = Path(sys.argv[1])
(temp / "config").write_text(CONFIG.replace("gateway.mainelan.net", "127.0.0.1")
                                  .replace("target_port = 4242", "target_port = " + sys.argv[2]))
cmd = [HOME / ".local/share/pipx/venvs/nomadnet/bin/python",
       HOME / ".local/lib/mainelan/rns_fetch.py", "--rnsconfig", temp,
       "--timeout", "15", NODE, "/page/index.mu", "/page/nodes.mu"]
try:
    result = subprocess.run(cmd, capture_output=True, timeout=70)
except subprocess.TimeoutExpired:
    sys.exit("Public gateway check timed out")
for line in result.stdout.splitlines():
    if line.startswith((b"link: up in ", b"=== /page/index.mu (", b"=== /page/nodes.mu (")):
        print(line.decode(errors="replace"))
if result.returncode or any(s not in result.stdout for s in (b"MaineLAN Gateway", b"Node directory")):
    sys.exit("Public gateway page or directory check failed")
print("Public gateway and directory reached")
PY
