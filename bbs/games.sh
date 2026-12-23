#!/usr/bin/env bash
# Add games to the BBS. Run as root in the VM with the BBS stopped, then run configure.py.
# It can be run again. Games already installed keep their players.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
xtrn=/sbbs/repo/xtrn

door() {
    sudo -u sbbs /sbbs/exec/jsexec -n -c /sbbs/ctrl install-xtrn.js "../xtrn/$1" -auto </dev/null
}

# Both come with Synchronet. Thirstyville keeps its scores on this BBS, not the author's.
# Its installer would share them, so configure.py sets up the rest.
door lord2
door thirsty

# Barren Realms Elite is shareware with a 60-day trial, then $15: docs/register.doc in its folder.
# The archive may only be passed on unmodified, so take it from the author.
if [ ! -e $xtrn/bre/bre.exe ]; then
    BRE=40c9d78066add460176a326ebe9f01f3b39df4f70a7bc060ec8ecf09d875b3d5
    work=/sbbs/data/bre-install
    rm -rf $work
    install -d -o sbbs -g sbbs $work
    trap 'rm -rf $work' EXIT
    curl -fsSL 'https://johndaileysoftware.com/download/?id=220BRE&fileName=brev988.exe' -o $work/b.exe
    echo "$BRE  $work/b.exe" | sha256sum -c --quiet
    printf 'B.EXE -y\r\nBREDATA.EXE -y\r\nexitemu\r\n' > $work/go.bat
    chown sbbs:sbbs $work/*
    timeout 60 sudo -u sbbs env TERM=linux HOME=/sbbs/ctrl /usr/libexec/dosemu2/dosemu2.bin -q \
        -I'video { none }' -f/sbbs/ctrl/dosemu.conf -K$work -Ego.bat -o$work/boot.log </dev/null >$work/out.log
    grep -q 'John Dailey R#2890' $work/out.log  # the author's signature on the archive
    install -d -o sbbs -g sbbs -m 750 $xtrn/bre
    mv $work/game $work/docs $work/{bre.exe,bre.ovr,srdoor.exe,readme.1st} $xtrn/bre/
    echo "Reset Barren Realms Elite before anyone plays. See the README."
fi
install -o sbbs -g sbbs -m 640 "$here"/games/bre/* $xtrn/bre/
door bre
