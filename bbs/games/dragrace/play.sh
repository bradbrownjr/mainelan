#!/usr/bin/env bash
# Start BBS Drag Racing for one caller. $1 is the DOOR32.SYS file Synchronet wrote.
# The sandbox shows the game only its program, its own data and that file, with no network.
umask 077
data=/sbbs/data/dragrace
# The BBS doesn't ask for real names. Give the game the BBS name in its place.
drop=$(dirname "$1")/dragrace.sys
awk 'NR == FNR { line[FNR] = $0; next } FNR == 6 { $0 = line[7] } { print }' "$1" "$1" > "$drop"
# The BBS holds the right to use low ports, which bubblewrap refuses to start with.
exec setpriv --ambient-caps -all --inh-caps -all \
    bwrap --unshare-all --die-with-parent --clearenv --setenv TZ America/New_York --setenv TERM ansi \
    --ro-bind /usr /usr --symlink usr/lib /lib --symlink usr/lib64 /lib64 \
    --proc /proc --dev /dev --tmpfs /tmp \
    --ro-bind /opt/dragrace /opt/dragrace --bind $data $data --ro-bind "$drop" /door32.sys \
    --chdir $data /opt/dragrace/bbsrace -D/door32.sys 2>>$data/door.log
