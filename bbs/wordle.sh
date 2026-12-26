#!/usr/bin/env bash
# Install BBS Tournament Wordle. Run as root in the VM with the BBS stopped.
# The program goes in /opt/wordle, where the BBS can't change it. Words and scores are in /sbbs/data/wordle.
# To update, read the site's notes, then change VERSION, FILE and SHA. The words and scores stay.
# Freeware: https://bbswordle.com/downloads.html
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
VERSION=2025.7.24
FILE=ubuntu20250724.zip
SHA=f1966bb7b1a80982cbd43a50214d1ab3b5bbbcfff21e394ab44654cbd4ac8a9f
data=/sbbs/data/wordle

work=$(mktemp -d /opt/wordle-install.XXXXXX)
trap 'rm -rf "$work"' EXIT
curl -fsSL "https://bbswordle.com/releases/$FILE" -o "$work/game.zip"
echo "$SHA  $work/game.zip" | sha256sum -c --quiet
unzip -q "$work/game.zip" -d "$work/out"
echo "bbswordle.com/wordle $VERSION" > "$work/out/release"  # ops/bbs_watch.py reads this to look for newer ones.
# No version check, since the game has no network. Then the idle limit in seconds and the winner's message.
printf '%s\n' 0 420 "You found today's word!" > "$work/out/bbswordle.cfg"
chown -R root:root "$work/out"
chmod -R u=rwX,go=rX "$work/out"
chmod 755 "$work/out/bbswordle"

install -d -o sbbs -g sbbs -m 750 $data /sbbs/repo/xtrn/wordle
[ -e $data/wordledb.db ] || install -o sbbs -g sbbs -m 640 "$work/out/wordledb.db" $data/
for file in bbswordle.cfg box.ans menu.ans header.ans del_wordle.ans; do
    ln -sfn /opt/wordle/$file $data/$file
done
rm -rf /opt/wordle
mv "$work/out" /opt/wordle
install -o sbbs -g sbbs -m 750 "$here"/games/wordle/{play.sh,install-xtrn.ini} /sbbs/repo/xtrn/wordle/
cd /
listed() { grep -q '^\[prog:GAMES:WORDLE\]' /sbbs/ctrl/xtrn.ini; }
listed || sudo -u sbbs /sbbs/exec/jsexec -n -c /sbbs/ctrl install-xtrn.js ../xtrn/wordle -auto </dev/null
listed  # The installer doesn't always say when it fails.
