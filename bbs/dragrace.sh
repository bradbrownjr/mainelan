#!/usr/bin/env bash
# Install BBS Drag Racing. Run as root in the VM with the BBS stopped.
# The program goes in /opt/dragrace, where the BBS can't change it. Racers are in /sbbs/data/dragrace.
# The site keeps only the newest version at this address and has no list of releases, so nothing tells us
# about a new one. If the check below fails, look at the site, take a backup, then change VERSION and SHA.
# Setup: https://www.bbswordle.com/bbsrace/
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
VERSION=2.40
SHA=6f938b38e75ccdd43acd28e3fc524a81b55a99bd5fe6ac5fdc20ae93ed6c13ff
data=/sbbs/data/dragrace

work=$(mktemp -d /opt/dragrace-install.XXXXXX)
trap 'rm -rf "$work"' EXIT
curl -fsSL https://www.bbswordle.com/releases/dr/drlinux.zip -o "$work/game.zip"
echo "$SHA  $work/game.zip" | sha256sum -c --quiet
unzip -q "$work/game.zip" -d "$work/out"
echo "$VERSION" > "$work/out/version"
chown -R root:root "$work/out"
chmod -R u=rwX,go=rX "$work/out"
chmod 755 "$work/out/bbsrace"

install -d -o sbbs -g sbbs -m 750 $data /sbbs/repo/xtrn/dragrace
# The game reads its settings from the folder where it keeps its racers. 100 is the speed.
[ -e $data/BBSRace.CFG ] || printf '%s\r\n' "MaineLAN" "MaineLAN" 100 0 60 0 0 1 1 |
    install -o sbbs -g sbbs -m 640 /dev/stdin $data/BBSRace.CFG
rm -rf /opt/dragrace
mv "$work/out" /opt/dragrace
install -o sbbs -g sbbs -m 750 "$here"/games/dragrace/{play.sh,install-xtrn.ini} /sbbs/repo/xtrn/dragrace/
cd /
listed() { grep -q '^\[prog:GAMES:DRAGRACE\]' /sbbs/ctrl/xtrn.ini; }
listed || sudo -u sbbs /sbbs/exec/jsexec -n -c /sbbs/ctrl install-xtrn.js ../xtrn/dragrace -auto </dev/null
listed  # The installer doesn't always say when it fails.
