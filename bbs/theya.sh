#!/usr/bin/env bash
# Install or update Can't Get Theya. Run as root in the VM with the BBS stopped, then run configure.py.
# $1 is a folder with kit/, theya/ and tools/bbs/ from the cant-get-theya repository. doors.sh sends one.
# The program goes in /opt/theya, where the BBS can't change it. The players' world is in /sbbs/data/theya.
# To start the game over, stop the BBS and delete world.db there.
set -euo pipefail
source=$(cd "$1" && pwd)

work=$(mktemp -d /opt/theya-install.XXXXXX)
trap 'rm -rf "$work"' EXIT
mkdir "$work/out"
cp -r "$source"/{kit,theya,version} "$work/out/"
# The game can't write here, so compile it now instead of at every call.
python3 -m compileall -q --invalidation-mode unchecked-hash "$work/out"
chown -R root:root "$work/out"
chmod -R u=rwX,go=rX "$work/out"

install -d -o sbbs -g sbbs -m 750 /sbbs/data/theya /sbbs/repo/xtrn/theya
rm -rf /opt/theya
mv "$work/out" /opt/theya
install -o sbbs -g sbbs -m 750 "$source"/tools/bbs/{play.sh,install-xtrn.ini} /sbbs/repo/xtrn/theya/
cd /
# configure.py moves it from Games to MaineLAN Games.
listed() { grep -qE '^\[prog:(GAMES|MAINELAN):THEYA\]' /sbbs/ctrl/xtrn.ini; }
listed || sudo -u sbbs /sbbs/exec/jsexec -n -c /sbbs/ctrl install-xtrn.js ../xtrn/theya -auto </dev/null
listed  # The installer doesn't always say when it fails.
