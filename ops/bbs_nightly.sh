#!/usr/bin/env bash
# Back up the BBS overnight, once nobody is on, and clear out old backups. Sends an alert if it can't.
# Runs from the mainelan-backup timer. install-monitor.sh puts it beside bbs_backup.sh and idle.sh.
set -euo pipefail
cd "$(dirname "$0")"
source "$HOME/.config/mainelan/config"
tries=${TRIES:-13} wait=${WAIT:-1200}  # Every 20 minutes for 4 hours.
for ((n = 1; ; n++)); do
    if said=$(bash bbs_backup.sh 2>&1); then
        break
    fi
    echo "$said"
    if ((n >= tries)); then
        # https://docs.ntfy.sh/publish/ lists these headers. The reason stays in the journal.
        curl -fsS -m 15 -o /dev/null -H "Title: BBS backup failed" -H "Priority: high" \
            -d "Last night's BBS backup didn't finish. Run bbs/backup.sh to see why." "$NTFY_URL"
        exit 1
    fi
    sleep "$wait"
done
echo "$said"
ssh -oBatchMode=yes "$MAINELAN_HOST" python3 - /mnt/user/backups/MaineLAN < prune.py
