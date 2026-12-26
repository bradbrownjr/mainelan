#!/usr/bin/env bash
# Start SyncTERM Radio for one caller: their account number, the BBSDEV.DRP file Synchronet wrote and the
# number of the caller's socket, which Synchronet passes down. So the program needs no network.
# The sandbox shows it only its program, the saved choices and that file.
umask 077
data=/sbbs/data/stradio
# Line 10 is the version of the terminal inside SyncTERM, or nothing. The music channel came with 2.2.
IFS=. read -r major minor _ < <(sed -n 10p "$2" | tr -cd '0-9.')
if ((10#0$major * 1000 + 10#0$minor < 2002)); then
    printf '\r\n  The radio needs a test version of SyncTERM 2.0, from late December 2026 or newer.\r\n\r\n' >&"$3"
    sleep 4
    exit
fi
# The BBS holds the right to use low ports, which bubblewrap refuses to start with.
exec setpriv --ambient-caps -all --inh-caps -all \
    bwrap --unshare-all --die-with-parent --clearenv --setenv BBSDEV_DRP /bbsdev.drp \
    --ro-bind /usr /usr --symlink usr/lib /lib --symlink usr/lib64 /lib64 \
    --ro-bind /etc/ld.so.cache /etc/ld.so.cache \
    --proc /proc --dev /dev --tmpfs /tmp \
    --ro-bind /opt/stradio /opt/stradio --bind $data $data --ro-bind "$2" /bbsdev.drp \
    --chdir $data /opt/stradio/stradio --user "$1" -D /bbsdev.drp -SOCKET "$3" 2>>$data/door.log
