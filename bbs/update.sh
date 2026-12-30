#!/usr/bin/env bash
# Send the current screens, web pages, stories and guides to the BBS. Callers can stay connected.
# Set BBS_HOST in ~/.config/mainelan/config.
set -euo pipefail
cd "$(dirname "$0")"
source "$HOME/.config/mainelan/config"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cp -r configure.py art.py ripscrip.py holidays.py holidays.toml art screens mods web "$tmp"
python3 pages.py "$tmp/pages"
tar -C "$tmp" -cf - . | ssh -oBatchMode=yes "$BBS_HOST" 'set -eu
    cd /; d=$(mktemp -d); trap "rm -rf $d" EXIT
    tar -xf - -C "$d"; chmod -R a+rX "$d"
    sudo -u sbbs python3 "$d/configure.py" /sbbs --screens'
