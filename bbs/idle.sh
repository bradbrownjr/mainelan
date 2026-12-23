#!/usr/bin/env bash
# Is it safe to stop the BBS? Run as root in the VM. Succeeds when nobody is on and the games have saved.
# From here: ssh "$BBS_HOST" 'sudo bash -s' < bbs/idle.sh
set -euo pipefail
nodes=$(sudo -u sbbs env SBBSCTRL=/sbbs/ctrl /sbbs/exec/node list)
grep -q '^Node' <<<"$nodes" || { echo "Couldn't read who is on the BBS." >&2; exit 1; }
if on=$(grep '^Node' <<<"$nodes" | grep -v 'Waiting for connection'); then
    printf 'The BBS is in use. Try again later.\n%s\n' "$on" >&2
    exit 1
fi
# Trade Wars 2 and Thirstyville save every 5 minutes. Stopping sooner loses the last caller's turns.
recent=$(journalctl -u sbbs --since "-330 seconds" --no-pager -o cat)
if grep -qE 'Node +[0-9]+ .*thread terminated' <<<"$recent"; then
    echo "Someone left in the last few minutes and their games may not be saved. Try again in 6 minutes." >&2
    exit 1
fi
echo "Nobody is on the BBS."
