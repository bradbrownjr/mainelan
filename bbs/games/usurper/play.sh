#!/usr/bin/env bash
# Start Usurper Reborn for one caller. $1 is the DOOR32.SYS file Synchronet wrote.
# The sandbox shows the game only its program, its own data and that file, with no network.
umask 077
data=/sbbs/data/usurper
# Each caller's game takes about 200 MB of memory, and the VM has 4 GB.
for line in 1 2 3 4 5 6 7 8; do
    exec 9>"$data/lines/$line"
    flock -n 9 && break
    line=
done
if [ -z "$line" ]; then
    printf '\r\n  Eight people are playing Usurper Reborn. Try again when someone leaves.\r\n'
    sleep 3
    exit
fi
printf '\r\n  Loading Usurper Reborn. This can take 15 seconds.\r\n'
# The BBS holds the right to use low ports, which bubblewrap refuses to start with.
exec setpriv --ambient-caps -all --inh-caps -all \
    bwrap --unshare-all --die-with-parent --clearenv --setenv TZ America/New_York --setenv HOME /tmp --setenv TERM pcansi \
    --ro-bind /usr /usr --symlink usr/lib /lib --symlink usr/lib64 /lib64 \
    --ro-bind /etc/ld.so.cache /etc/ld.so.cache \
    --proc /proc --dev /dev --tmpfs /tmp \
    --ro-bind /opt/usurper /opt/usurper --bind $data $data --ro-bind "$1" /door32.sys \
    --chdir $data /opt/usurper/UsurperReborn --door32 /door32.sys --db $data/usurper.db \
    --sysop-level 90 --idle-timeout 60 2>>$data/door.log
