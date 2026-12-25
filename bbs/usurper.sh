#!/usr/bin/env bash
# Install Usurper Reborn. Run as root in the VM with the BBS stopped.
# The program goes in /opt/usurper, where the BBS can't change it. Players are in /sbbs/data/usurper.
# To update, take a backup, change TAG and SHA to the new release's and run it again.
# Setup: https://github.com/binary-knight/usurper-reborn/blob/main/DOCS/BBS_DOOR_SETUP.md
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
REPO=binary-knight/usurper-reborn
TAG=v1.3.22
SHA=ebd2109790f54b8d9ec81216583310fd77c3826b064a8787f47ad0e7ca79c6d7
data=/sbbs/data/usurper

work=$(mktemp -d /opt/usurper-install.XXXXXX)
trap 'rm -rf "$work"' EXIT
curl -fsSL "https://github.com/$REPO/releases/download/$TAG/UsurperReborn-$TAG-Linux-x64.zip" -o "$work/game.zip"
echo "$SHA  $work/game.zip" | sha256sum -c --quiet
unzip -q "$work/game.zip" -d "$work/out"
# The source and debug symbols aren't needed to play, and the updater would bypass the check above.
rm "$work"/out/{usurper-reborn-source.zip,UsurperReborn.pdb,updatecheck.sh}
ln -s $data/logs $data/bug_reports "$work/out/"
echo "$REPO $TAG" > "$work/out/release"  # ops/bbs_watch.py reads this to look for newer ones.
chown -R root:root "$work/out"
chmod -R u=rwX,go=rX "$work/out"
chmod 755 "$work/out/UsurperReborn"

install -d -o sbbs -g sbbs -m 750 $data $data/{logs,bug_reports,lines} /sbbs/repo/xtrn/usurper
# The game keeps its settings with its players. Its online menu calls the author's server, which the
# sandbox blocks, so take it off. Settings changed later in the game stay.
sudo -u sbbs python3 - $data/usurper.db <<'PY'
import sqlite3, sys
db = sqlite3.connect(sys.argv[1])
db.execute("""CREATE TABLE IF NOT EXISTS server_config (key TEXT PRIMARY KEY, value TEXT NOT NULL,
    updated_at TEXT DEFAULT (datetime('now')), updated_by TEXT)""")
db.executemany("INSERT OR IGNORE INTO server_config (key, value) VALUES (?, ?)",
               [("disable_online_play", "true"), ("motd", "Everyone on MaineLAN shares this world.")])
db.commit()
PY
rm -rf /opt/usurper
mv "$work/out" /opt/usurper
install -o sbbs -g sbbs -m 750 "$here"/games/usurper/{play.sh,install-xtrn.ini} /sbbs/repo/xtrn/usurper/
cd /
listed() { grep -q '^\[prog:GAMES:USURPER\]' /sbbs/ctrl/xtrn.ini; }
listed || sudo -u sbbs /sbbs/exec/jsexec -n -c /sbbs/ctrl install-xtrn.js ../xtrn/usurper -auto </dev/null
listed  # The installer doesn't always say when it fails.
