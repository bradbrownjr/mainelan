#!/usr/bin/env bash
# Install the text adventures. Run as root in the VM with the BBS stopped, then run configure.py.
# Microsoft released Zork I, II and III under the MIT License in November 2025.
# To add another game, put its story file in /sbbs/data/adventures/stories and run configure.py again.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
apt-get install -y -q frotz >/dev/null

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
get() {  # game, commit, checksum
    curl -fsSL "https://raw.githubusercontent.com/historicalsource/$1/$2/COMPILED/$1.z3" -o "$work/$1.z3"
    echo "$3  $work/$1.z3" | sha256sum -c --quiet
}
get zork1 97b7b3d68c075dd9af7da499c3e9690ada3471fd 37084966477dff679282de42974b2077156b1bd68fad92a65d4ea94d8eb64d79
get zork2 3da9661098809788a99cef00f00c865c6c204f96 3ae7d5558943e9721f3e4b273c8a7faec1a03a604e1ae4ee1cde472c21cb24ac
get zork3 3ec9ed412b5f3cafe65d83c727d07db1fe4a86a8 b637a242865d059890184164ce8dec28554cc80901dcbf26c740b2d1ed0d4eb8
curl -fsSL https://raw.githubusercontent.com/historicalsource/zork1/97b7b3d68c075dd9af7da499c3e9690ada3471fd/LICENSE -o "$work/LICENSE"

install -d -o sbbs -g sbbs -m 750 /sbbs/data/adventures /sbbs/data/adventures/saves /sbbs/repo/xtrn/adventures
install -d -o root -g sbbs -m 750 /sbbs/data/adventures/stories
install -o root -g sbbs -m 640 "$work"/* /sbbs/data/adventures/stories/
install -o sbbs -g sbbs -m 750 "$here"/games/adventures/play.sh /sbbs/repo/xtrn/adventures/
