#!/usr/bin/env bash
# Start ANetPRISM for one caller. $1 is the DOOR32.SYS file Synchronet wrote.
# The sandbox shows the game only its program, its own data and that file, with no network.
umask 077
data=/sbbs/data/anetprism
# The BBS doesn't ask for real names. Give the game the BBS name in its place.
drop=$(dirname "$1")/anetprism.sys
awk 'NR == FNR { line[FNR] = $0; next } FNR == 6 { $0 = line[7] } { print }' "$1" "$1" > "$drop"
# The game keeps its players beside its program, so show the program there.
# The BBS holds the right to use low ports, which bubblewrap refuses to start with.
exec setpriv --ambient-caps -all --inh-caps -all \
    bwrap --unshare-all --die-with-parent --clearenv --setenv LC_ALL C --setenv TERM ansi \
    --proc /proc --dev /dev --tmpfs /tmp \
    --bind $data /game --ro-bind /opt/anetprism/anetprism /game/anetprism --ro-bind "$drop" /door32.sys \
    --chdir /game /game/anetprism -D /door32.sys 2>>$data/door.log
