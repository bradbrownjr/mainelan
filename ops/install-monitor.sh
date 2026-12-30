#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
fetch="${RNS_FETCH:-../../rns-apps/tools/rns_fetch.py}"
test -f "$fetch"
test -f ~/.config/mainelan/config
test -x ~/.local/share/pipx/venvs/nomadnet/bin/python
mkdir -p ~/.local/lib/mainelan ~/.config/systemd/user
install -m 600 monitor.py remote.py release.py ~/.local/lib/mainelan/
install -m 600 "$fetch" ~/.local/lib/mainelan/rns_fetch.py
install -m 600 mainelan-status.{timer,service} ~/.config/systemd/user/
install -m 600 bbs_watch.py bbs_files.py ~/.local/lib/mainelan/
install -m 600 ../bbs/sysop.js ~/.local/lib/mainelan/bbs_sysop.js
install -m 600 mainelan-bbs.{timer,service} ~/.config/systemd/user/
install -m 600 bbs_nightly.sh prune.py ../bbs/idle.sh ~/.local/lib/mainelan/
install -m 600 ../bbs/backup.sh ~/.local/lib/mainelan/bbs_backup.sh
install -m 600 mainelan-backup.{timer,service} mainelan-files.{timer,service} ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now mainelan-status.timer
systemctl --user start mainelan-status.service
if grep -q '^BBS_HOST=.' ~/.config/mainelan/config; then
    systemctl --user enable --now mainelan-bbs.timer mainelan-backup.timer mainelan-files.timer
fi
