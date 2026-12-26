#!/usr/bin/env bash
# Install SyncTERM Radio. Run as root in the VM with the BBS stopped.
# The program and its music go in /opt/stradio, where the BBS can't change them. Each caller's choice of
# station is in /sbbs/data/stradio. To update, change TAG and SHA to the new release's and run it again.
# Setup: https://github.com/RealDeuce/stradio/blob/main/SYSOP.md
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
REPO=RealDeuce/stradio
TAG=v1.1
SHA=1e8b7997801ef53a28c585347482d07545da450d3cf415436aea8a37364fb70d
data=/sbbs/data/stradio

work=$(mktemp -d /opt/stradio-install.XXXXXX)
trap 'rm -rf "$work"' EXIT
curl -fsSL "https://github.com/$REPO/releases/download/$TAG/stradio-$TAG-linux-x64.tar.gz" -o "$work/radio.tar.gz"
echo "$SHA  $work/radio.tar.gz" | sha256sum -c --quiet
tar -xzf "$work/radio.tar.gz" -C "$work" --no-same-owner
cp -r "$here/games/stradio/downeast" "$work/stradio/stations/"  # Our own station.
echo "$REPO $TAG" > "$work/stradio/release"  # ops/bbs_watch.py reads this to look for newer ones.
chown -R root:root "$work/stradio"
chmod -R u=rwX,go=rX "$work/stradio"
chmod 755 "$work/stradio/stradio"

install -d -o sbbs -g sbbs -m 750 $data $data/users /sbbs/repo/xtrn/stradio
# The program looks for its music and saved choices beside its settings file.
ln -sfn /opt/stradio/stations $data/stations
ln -sfn /opt/stradio/screens $data/screens
ln -sfn /opt/stradio/stradio.ini $data/stradio.ini
rm -rf /opt/stradio
mv "$work/stradio" /opt/stradio
install -o sbbs -g sbbs -m 750 "$here"/games/stradio/{play.sh,install-xtrn.ini} /sbbs/repo/xtrn/stradio/
cd /
listed() { grep -q '^\[prog:MAIN:STRADIO\]' /sbbs/ctrl/xtrn.ini; }
listed || sudo -u sbbs /sbbs/exec/jsexec -n -c /sbbs/ctrl install-xtrn.js ../xtrn/stradio -auto </dev/null
listed  # The installer doesn't always say when it fails.
