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
systemctl --user daemon-reload
systemctl --user enable --now mainelan-status.timer
systemctl --user start mainelan-status.service
