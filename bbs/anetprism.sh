#!/usr/bin/env bash
# Install ANetPRISM. Run as root in the VM with the BBS stopped.
# The program goes in /opt/anetprism, where the BBS can't change it. Players are in /sbbs/data/anetprism.
# To update, read its UPGRADING.md, then change TAG and SHA to the new release's and run it again.
# Setup: https://github.com/anetonline/ANetPRISM/blob/main/docs/INSTALL.md
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
REPO=anetonline/ANetPRISM
TAG=v1.1.1
SHA=c6b5e42c5295987e56cd76d6cdd4b0b200b621e74a2e965cfb86f9aafb3c875e
data=/sbbs/data/anetprism

work=$(mktemp -d /opt/anetprism-install.XXXXXX)
trap 'rm -rf "$work"' EXIT
curl -fsSL "https://github.com/$REPO/releases/download/$TAG/anetprism_${TAG}_linux-x64-static.tar.gz" -o "$work/game.tar.gz"
echo "$SHA  $work/game.tar.gz" | sha256sum -c --quiet
mkdir "$work/out"
tar -xzf "$work/game.tar.gz" -C "$work/out" --strip-components=1 --no-same-owner
echo "$REPO $TAG" > "$work/out/release"  # ops/bbs_watch.py reads this to look for newer ones.
chown -R root:root "$work/out"
chmod -R u=rwX,go=rX "$work/out"
chmod 755 "$work/out/anetprism"

install -d -o sbbs -g sbbs -m 750 $data /sbbs/repo/xtrn/anetprism
rm -rf /opt/anetprism
mv "$work/out" /opt/anetprism
install -o sbbs -g sbbs -m 750 "$here"/games/anetprism/{play.sh,install-xtrn.ini} /sbbs/repo/xtrn/anetprism/
cd /
listed() { grep -q '^\[prog:GAMES:ANETPRSM\]' /sbbs/ctrl/xtrn.ini; }
listed || sudo -u sbbs /sbbs/exec/jsexec -n -c /sbbs/ctrl install-xtrn.js ../xtrn/anetprism -auto </dev/null
listed  # The installer doesn't always say when it fails.
