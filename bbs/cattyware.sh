#!/usr/bin/env bash
# Install five CattyWare games from the 1990s: BBS Backgammon, BBS Poker, BBS Yahtzee, Xeno-Quest and
# Space Quest 2112.
# Run as root in the VM with the BBS stopped, then run configure.py. Games already installed keep their players.
# Christine Neubauer's games are free to pass on unmodified. The registration codes come with the downloads:
# https://x-bit.org/info/catty/cattyware.html and https://github.com/xbit44/cattyware
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
xtrn=/sbbs/repo/xtrn
COMMIT=3db1678fddabc8a3b83567919af67650410579b9
SOURCE=https://raw.githubusercontent.com/xbit44/cattyware/$COMMIT

work=$(mktemp -d /sbbs/data/cattyware-install.XXXXXX)
build=$(mktemp -d /opt/poker-build.XXXXXX)
trap 'rm -rf "$work" "$build"' EXIT
chown sbbs:sbbs "$work"

# These talk to a modem themselves, so each folder has an external.bat that leaves out the FOSSIL driver.
# CONFIG is the code and the names it was made for, then the caller's DORINFO1.DEF, line by line.
config() {  # code, sysop, BBS, then any more lines
    printf '%s\r\n' "$1" 1 38400 "$2" "$3" 'D:' DORINFO1.DEF 7 8 5 12 '0 0' "${@:4}"
}
game() {  # folder, program, checksum, archive, files that hold other people's scores
    local dir=$xtrn/$1 program=$2
    if [ ! -e "$dir/$program" ]; then
        curl -fsSL "$SOURCE/all_compiled/$4" -o "$work/$1.zip"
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

# Poker comes only as Turbo Pascal source, so build it here with Free Pascal's compiler for DOS. The compiler
# isn't kept. https://www.freepascal.org/_new/docs/download/binary/i8086/msdos/
build_poker() {
    local fpc=fpc-3.2.2.x86_64-linux.cross.i8086-msdos.tar.xz units=./lib/fpc/3.2.2/units/msdos/80286-large file
    mkdir "$build/fpc" "$build/src"
    curl -fsSL "https://downloads.freepascal.org/fpc/dist/3.2.2/x86_64-linux/$fpc" -o "$build/$fpc"
    echo "fda88f39548993df9b7345110a6b90e7bd64018e42c1ab51723fa16705b7f671  $build/$fpc" | sha256sum -c --quiet
    tar -xJf "$build/$fpc" -C "$build/fpc" ./lib/fpc/3.2.2/ppcross8086 $units/rtl $units/rtl-console
    cat > "$build/sums" <<'SUMS'
764f4d3dc20ec20e5ff14ba30713c18679fe5f8c404624fbcb655ecfc7908813  poker/POKER.PAS
9cc96a579eae3a9ee98f3522f61813c2944b1f37083dfb96407efa17acc4d4c3  xeno-quest/BBSGAM.PAS
ac4fd87f7a0596ba41d9888a95ad3e833165d0485581f6488e9396f0703068fb  yahtzee/ANSI_X.PAS
e69a236b1607a71af0d0ae6515ee6b17f8a6f11e97bcde3a4d4f92a1c97994b4  yahtzee/BBSSCRN.PAS
ac3315d017d7c52d48ec156307a4992b602964cc777b26f00682b00ea4affa41  yahtzee/COMMROUT.PAS
d9d012a2612c59824c88d88c67dfa9ed2408da1afc681ab18287be8635790b9c  yahtzee/EMULATE.PAS
db334bd56b525e1a09ee1daf1dd0e6f927b14fb0a58e21434296227ad3a4cb81  yahtzee/NODES.PAS
414e4092981373b01f16721ae81392c7d6592442d35b6cbf6f778572479d5c43  poker/POKER.EMU
0e1c3869555845455d23e09af1c7f6904055fee6b26984e14b674bf1f359e6bf  poker/POKER.SCR
SUMS
    while read -r _ file; do
        curl -fsSL --create-dirs "$SOURCE/$file" -o "$build/src/$file"
    done < "$build/sums"
    (cd "$build/src" && sha256sum -c --quiet "$build/sums")
    # Free Pascal looks for names in lower case.
    for file in "$build"/src/*/*.PAS; do
        mv "$file" "$build/src/$(basename "$file" | tr A-Z a-z)"
    done
    # Free Pascal takes these two as assembler instead of bytes.
    sed -i 's/INLINE ( \$FA {CLI} );/assembler; asm cli end;/; s/INLINE ( \$FB {STI} );/assembler; asm sti end;/' "$build/src/commrout.pas"
    # A name with no space in it made the game read past the end of the name. The last line it shows named
    # the BBS its code was made for.
    sed -i "s/while FirstName\[I\]<>' ' do/while (I<=length(FirstName)) and (FirstName[I]<>' ') do/
        s/'Returning to '+XXX.Brec.BBSNAME/'Returning to the BBS'/" "$build/src/poker.pas"
    # This copy of bbsgam.pas is from a later game and makes names 21 letters long. Poker's score file needs 25.
    sed -i 's/Fname:=Copy(Fname,1,21)/Fname:=Copy(Fname,1,25)/' "$build/src/bbsgam.pas"
    [ "$(cat "$build"/src/{bbsgam,commrout,poker}.pas |
        grep -c "asm cli end\|asm sti end\|(I<=length(FirstName))\|to the BBS'\|Copy(Fname,1,25)")" = 5 ]
    chown -R nobody "$build/src"
    chmod 755 "$build"
    (cd "$build/src" && sudo -u nobody "$build/fpc/lib/fpc/3.2.2/ppcross8086" -n -Tmsdos -Mtp -WmLarge -Cp80286 -XX \
        -Fu"$build/fpc/$units/rtl" -Fu"$build/fpc/$units/rtl-console" -oPOKER.EXE poker.pas) >"$build/build.log" ||
        { tail "$build/build.log" >&2; return 1; }
}
if [ ! -e $xtrn/poker/POKER.EXE ]; then
    build_poker
    install -d -o sbbs -g sbbs -m 750 $xtrn/poker
    install -o sbbs -g sbbs -m 640 "$build"/src/POKER.EXE "$build"/src/poker/POKER.{EMU,SCR} $xtrn/poker/
fi
install -o sbbs -g sbbs -m 640 "$here"/games/cattyware/{external.bat,poker/*} $xtrn/poker/
config '5m92=dVhcc^6j;' 'Chris Neubauer' 'Virtual Reality' 0 0 | setting poker/POKER.CFG
door poker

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
install -d /opt/cattyware
echo "xbit44/cattyware $COMMIT main" > /opt/cattyware/release  # ops/bbs_watch.py reads this to look for changes.
