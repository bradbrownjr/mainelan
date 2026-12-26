#!/usr/bin/env bash
# Install four CattyWare games from the 1990s: BBS Backgammon, BBS Yahtzee, Xeno-Quest and Space Quest 2112.
# Run as root in the VM with the BBS stopped, then run configure.py. Games already installed keep their players.
# Christine Neubauer's games are free to pass on unmodified. The registration codes come with the downloads:
# https://x-bit.org/info/catty/cattyware.html and https://github.com/xbit44/cattyware
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
xtrn=/sbbs/repo/xtrn
SOURCE=https://raw.githubusercontent.com/xbit44/cattyware/3db1678fddabc8a3b83567919af67650410579b9/all_compiled

work=$(mktemp -d /sbbs/data/cattyware-install.XXXXXX)
trap 'rm -rf "$work"' EXIT
chown sbbs:sbbs "$work"

# These talk to a modem themselves, so each folder has an external.bat that leaves out the FOSSIL driver.
# CONFIG is the code and the names it was made for, then the caller's DORINFO1.DEF, line by line.
config() {  # code, sysop, BBS, then any more lines
    printf '%s\r\n' "$1" 1 38400 "$2" "$3" 'D:' DORINFO1.DEF 7 8 5 12 '0 0' "${@:4}"
}
game() {  # folder, program, checksum, archive, files that hold other people's scores
    local dir=$xtrn/$1 program=$2
    if [ ! -e "$dir/$program" ]; then
        curl -fsSL "$SOURCE/$4" -o "$work/$1.zip"
        echo "$3  $work/$1.zip" | sha256sum -c --quiet
        mkdir "$work/$1"
        unzip -q "$work/$1.zip" -d "$work/$1"
        (cd "$work/$1" && rm -f SETUP.EXE start.bat R200FIX.COM "${@:5}")
        install -d -o sbbs -g sbbs -m 750 "$dir"
        install -o sbbs -g sbbs -m 640 "$work/$1"/* "$dir/"
        new=1
    else
        new=
    fi
    install -o sbbs -g sbbs -m 640 "$here"/games/cattyware/external.bat "$here/games/cattyware/$1"/* "$dir/"
}
setting() { install -o sbbs -g sbbs -m 640 /dev/stdin "$xtrn/$1"; }
door() {
    listed() { grep -qi "^\[prog:GAMES:$1\]" /sbbs/ctrl/xtrn.ini; }
    listed "$1" || (cd / && sudo -u sbbs /sbbs/exec/jsexec -n -c /sbbs/ctrl install-xtrn.js "../xtrn/$1" -auto </dev/null)
    listed "$1"  # The installer doesn't always say when it fails.
}

game backgam BBSBGM.EXE 68ded567c4457b0d731644536ed830ec9a64818bc3d9d0db1a6317ff795ea161 BBSBG252.ZIP BBSBGM.RNX TMP.FIL
# 1am for 0 hours: the sysop never takes a page to play.
config '>A<<64A<' freeware freeware 1am 0 0 0 | setting backgam/BBSBGM.CFG
door backgam

game yahtzee YAHTZEE.EXE 2d1e0aa73f79219c26b8c45c41507ef43f8f7d0d9cd9abfdc608401bbc65e50b bbyaht17.zip YAHTZEE.RNX
config 'h9ffC^9f' freeware freeware 0 0 | setting yahtzee/YAHTZEE.CFG
door yahtzee

game xenoq XQ.EXE 625df0e6bdaaa39ba61b1daaf5ca511ff193c216c7da14efba885642f67c8e2b xq165.zip XQ.HOF XQNEWS.DTA USER.MSG
config NfLL6DfL freeware freeware 0 0 | setting xenoq/XQ.CFG
door xenoq

game sq2112 SQ2112.EXE 189a3e24927cacad8532253a0a3e4991b666fc711a2484a2d07bd870ae6d089d Sq_v339.zip MY.BBS JUSTDIED.USR
config 'QH[S=^XNN' 'Rob McGee' '32-BIT BBS' 0 0 | setting sq2112/SQ2112.CFG
if [ "$new" ]; then  # A new universe for our players. It takes about 40 seconds.
    # GENESIS.EXE asks whether to go on, then waits for Enter at the end. It needs a terminal.
    (cd / && { for _ in 1 2 3 4 5; do sleep 3; printf y; done; for _ in {1..30}; do sleep 3; printf '\r'; done; } | timeout 110 script -qec "sudo -u sbbs \
        env TERM=xterm HOME=/sbbs/ctrl /usr/libexec/dosemu2/dosemu2.bin -q -t -f/sbbs/ctrl/dosemu.conf \
        -K$xtrn/sq2112 -EGENESIS.EXE -o$work/boot.log" /dev/null >"$work/genesis.log" 2>&1) || true
    if [ ! "$xtrn/sq2112/BLAKHOLE.NDX" -nt "$work/sq2112.zip" ]; then
        rm $xtrn/sq2112/SQ2112.EXE
        echo "GENESIS.EXE didn't finish." >&2
        exit 1
    fi
fi
door sq2112
