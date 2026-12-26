#!/usr/bin/env bash
# Install LORD.ts, the BBS's Legend of the Red Dragon. Run as root in the VM with the BBS stopped,
# then run configure.py, which takes the stock version off the menu.
# Give it a copy of rns-lord's igm folder: bash lordts.sh /path/to/igm
# The program goes in /opt/lordts, where the BBS can't change it. Players are in /sbbs/data/lordts.
# It can be run again to update the program. Players stay.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
NODE=v24.24.0
NODE_SHA=e18f625c59096773a08eabc889e41a9b44a265478ca3ad36441b66f8216dde17
LORD=2f8e38e  # talisto/LORD.ts, main on December 25, 2026
addons=$(cd "${1:?Give the path to a copy of the rns-lord igm folder}" && pwd)

work=$(mktemp -d /opt/lordts-build.XXXXXX)
trap 'rm -rf "$work"' EXIT
curl -fsSL https://nodejs.org/dist/$NODE/node-$NODE-linux-x64.tar.xz -o "$work/node.tar.xz"
echo "$NODE_SHA  $work/node.tar.xz" | sha256sum -c --quiet
mkdir "$work/node" "$work/home"
tar -xJf "$work/node.tar.xz" -C "$work/node" --strip-components=1
git clone -q https://github.com/talisto/LORD.ts "$work/game"
git -C "$work/game" checkout -q $LORD
# It asks each terminal about RIP graphics and waits 5 seconds when there is no answer.
sed -i 's/detectRip(5000)/detectRip(1500)/' "$work/game/door.ts"
grep -q 'detectRip(1500)' "$work/game/door.ts"
cp -r "$addons"/* "$work/game/igm/"
# npm runs the packages' own install steps, so keep them away from root.
chown -R nobody "$work"
chmod 755 "$work"
(cd "$work/game" && sudo -u nobody env HOME="$work/home" PATH="$work/node/bin:$PATH" npm ci --omit=dev --no-audit --no-fund)
rm -rf "$work/game/.git" "$work/game/node_modules/handlebars"  # The game doesn't use Handlebars.
chown -R root:root "$work/node" "$work/game"
install -d /opt/lordts
rm -rf /opt/lordts/node /opt/lordts/game
mv "$work/node" "$work/game" /opt/lordts/
# ops/bbs_watch.py reads this to look for newer ones.
printf 'talisto/LORD.ts %s main\nnodejs/node %s %s.\n' $LORD $NODE ${NODE%%.*} > /opt/lordts/release

install -d -o sbbs -g sbbs -m 750 /sbbs/data/lordts /sbbs/repo/xtrn/lordts
install -o sbbs -g sbbs -m 750 "$here"/games/lordts/* /sbbs/repo/xtrn/lordts/
sudo -u sbbs /sbbs/exec/jsexec -n -c /sbbs/ctrl install-xtrn.js ../xtrn/lordts -auto </dev/null
