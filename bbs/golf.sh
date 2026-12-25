#!/usr/bin/env bash
# Install BBS Golf. Run as root in the VM with the BBS stopped.
# The program goes in /opt/bbsgolf, where the BBS can't change it. Golfers are in /sbbs/data/bbsgolf.
# To update, take a backup, change TAG and SHA to the new release's and run it again. A new version may
# convert the saved rounds, so going back to an older one means restoring that backup.
# Setup: SYSOP.txt in the release, https://github.com/xbit44/BBSGolf32
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
REPO=xbit44/BBSGolf32
TAG=v3.0b
SHA=321027efdfa95a5d0596ba44292dc76fd1eec63feda8384cea23fe558e8e6fa8
data=/sbbs/data/bbsgolf

work=$(mktemp -d /opt/bbsgolf-install.XXXXXX)
trap 'rm -rf "$work"' EXIT
curl -fsSL "https://github.com/$REPO/releases/download/$TAG/BBSGolf32-$TAG-linux-x64.tar.gz" -o "$work/golf.tar.gz"
echo "$SHA  $work/golf.tar.gz" | sha256sum -c --quiet
mkdir "$work/out"
tar -xzf "$work/golf.tar.gz" -C "$work/out" --no-same-owner
# Golfers are matched by their BBS account number, under their BBS name.
set_to() {
    sed -i "s|^$1=.*|$1=$2|" "$work/out/bbsgolf32.ini"
    grep -q "^$1=$2" "$work/out/bbsgolf32.ini"
}
set_to DataPath $data/players
set_to BackupPath $data/backups
set_to AllowNameChoice No
set_to AllowNameFallback No
set_to Wagers No
ln -s $data/logs "$work/out/logs"
echo "$REPO $TAG" > "$work/out/release"  # ops/bbs_watch.py reads this to look for newer ones.
chown -R root:root "$work/out"
chmod -R u=rwX,go=rX "$work/out"
chmod 755 "$work/out/bbsgolf32"

install -d -o sbbs -g sbbs -m 750 $data $data/players $data/logs /sbbs/repo/xtrn/golf
rm -rf /opt/bbsgolf
mv "$work/out" /opt/bbsgolf
install -o sbbs -g sbbs -m 750 "$here"/games/golf/{play.sh,install-xtrn.ini} /sbbs/repo/xtrn/golf/
cd /
# The check always fails on one point, since the BBS can't write to the program's folder. Look for the courses.
check=$(sudo -u sbbs /opt/bbsgolf/bbsgolf32 --check || true)
[ "$(grep -c '^PASS.* 18 holes' <<<"$check")" = 4 ] || { echo "$check" >&2; exit 1; }
listed() { grep -q '^\[prog:GAMES:GOLF\]' /sbbs/ctrl/xtrn.ini; }
listed || sudo -u sbbs /sbbs/exec/jsexec -n -c /sbbs/ctrl install-xtrn.js ../xtrn/golf -auto </dev/null
listed  # The installer doesn't always say when it fails.
