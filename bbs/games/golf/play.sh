#!/usr/bin/env bash
# Start BBS Golf for one caller. $1 is the DOOR32.SYS file Synchronet wrote. The game talks to the
# caller over a socket Synchronet passes down, so it needs no network.
# The sandbox shows it only its program, its own data and that file.
umask 077
data=/sbbs/data/bbsgolf
# The BBS doesn't ask for real names, and the game refuses a file without one. Give it the BBS name.
drop=$(dirname "$1")/golf.sys
awk 'NR == FNR { line[FNR] = $0; next } FNR == 6 { $0 = line[7] } { print }' "$1" "$1" > "$drop"
# The BBS holds the right to use low ports, which bubblewrap refuses to start with.
exec setpriv --ambient-caps -all --inh-caps -all \
    bwrap --unshare-all --die-with-parent --clearenv --setenv TZ America/New_York \
    --ro-bind /usr /usr --symlink usr/lib /lib --symlink usr/lib64 /lib64 \
    --ro-bind /etc/ld.so.cache /etc/ld.so.cache \
    --proc /proc --dev /dev --tmpfs /tmp \
    --ro-bind /opt/bbsgolf /opt/bbsgolf --bind $data $data --ro-bind "$drop" /door32.sys \
    --chdir $data /opt/bbsgolf/bbsgolf32 --drop /door32.sys 2>>$data/door.log
