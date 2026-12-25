#!/usr/bin/env bash
# Install NetHack. Run as root in the VM with the BBS stopped.
# The program goes in /opt/nethack, where the BBS can't change it. Games are in /sbbs/data/nethack.
# It can be run again to update the program. Read NetHack's release notes first: some releases
# can't open older saved games.
# Build settings: sys/unix/NewInstall.unx, include/unixconf.h and sys/unix/sysconf in NetHack.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
TAG=NetHack-5.0.1_Release
COMMIT=08eef34d844507c0da7366bb3d06edfd60bedc28

work=$(mktemp -d /opt/nethack-build.XXXXXX)
trap 'rm -rf "$work"' EXIT
git -c advice.detachedHead=false clone -q --depth 1 -b $TAG https://github.com/NetHack/NetHack "$work/src"
test "$(git -C "$work/src" rev-parse HEAD)" = $COMMIT
cd "$work/src"
# No shell, no suspending, no mail program, and games kept outside the program's folder.
sed -i 's|^#NHCFLAGS+=-DNOMAIL$|NHCFLAGS+=-DNOMAIL -DNOSHELL -DNOSUSPEND -DVAR_PLAYGROUND=\\"/sbbs/data/nethack\\"|' sys/unix/hints/linux.501
grep -q '^NHCFLAGS+=-DNOMAIL -DNOSHELL' sys/unix/hints/linux.501
# Callers can't rename their hero at the start, which would open someone else's saved game.
sed -i 's/iflags.renameallowed = TRUE;/iflags.renameallowed = FALSE;/' win/tty/wintty.c
grep -q 'renameallowed = FALSE' win/tty/wintty.c
chown -R nobody "$work"
(cd sys/unix && sudo -u nobody sh setup.sh hints/linux.501 >/dev/null)
build=(PREFIX=/opt/nethack HACKDIR=/opt/nethack INSTDIR="$work/out" VARDIR="$work/var" CHOWN=true CHGRP=true GAMEPERM=0755
    WANT_WIN_TTY=1 WANT_WIN_CURSES=1 WANT_DEFAULT=curses)  # The tty screen misreads arrow keys.
sudo -u nobody env HOME="$work" make -s -j"$(nproc)" "${build[@]}" all >"$work/build.log" 2>&1 || { tail -30 "$work/build.log"; exit 1; }
sudo -u nobody env HOME="$work" make -s "${build[@]}" install >"$work/install.log" 2>&1 || { tail -30 "$work/install.log"; exit 1; }
install -m 644 "$here/games/nethack/sysconf" "$work/out/sysconf"
# pcansi uses only the screen codes that every BBS terminal knows. Draw floors as dots, not blocks.
infocmp -x pcansi | sed 's/~\\376/~\\372/' > "$work/pcansi"
grep -q '~\\372' "$work/pcansi"
tic -x -o "$work/out/terminfo" "$work/pcansi"
echo "NetHack/NetHack $TAG" > "$work/out/release"  # ops/bbs_watch.py reads this to look for newer ones.
chown -R root:root "$work/out"
chmod 755 "$work/out"
rm -rf /opt/nethack
mv "$work/out" /opt/nethack

data=/sbbs/data/nethack
install -d -o sbbs -g sbbs -m 750 $data $data/save $data/players $data/names /sbbs/repo/xtrn/nethack
for file in perm record logfile xlogfile livelog; do
    [ -e $data/$file ] || install -o sbbs -g sbbs -m 640 /dev/null $data/$file
done
install -o sbbs -g sbbs -m 750 "$here"/games/nethack/{play.sh,install-xtrn.ini} /sbbs/repo/xtrn/nethack/
cd /
listed() { grep -q '^\[prog:GAMES:NETHACK\]' /sbbs/ctrl/xtrn.ini; }
listed || sudo -u sbbs /sbbs/exec/jsexec -n -c /sbbs/ctrl install-xtrn.js ../xtrn/nethack -auto </dev/null
listed  # The installer doesn't always say when it fails.
