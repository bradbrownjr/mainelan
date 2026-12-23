#!/usr/bin/env bash
# Run one DOS game so it sees only its own folder and the caller's node folder.
# Synchronet starts this through exec/dosemu.ini, from the game's folder:
#   dosjail.sh CTRLDIR NODEDIR dosemu-command...
# Drives F:, G: and H: are still there but empty, and there is no network at all.
# bubblewrap: https://github.com/containers/bubblewrap
set -euo pipefail
ctrl=${1%/} node=${2%/}
shift 2
game=$(basename "$PWD")
[ "$(realpath /sbbs/xtrn)/$game" = "$(realpath "$PWD")" ] || exit 1

# The BBS holds the right to use low ports, which bubblewrap refuses to start with.
exec setpriv --ambient-caps -all --inh-caps -all \
    bwrap --unshare-all --die-with-parent \
    --ro-bind /usr /usr --symlink usr/bin /bin --symlink usr/sbin /sbin \
    --symlink usr/lib /lib --symlink usr/lib64 /lib64 \
    --ro-bind /etc/ld.so.cache /etc/ld.so.cache --ro-bind-try /etc/dosemu /etc/dosemu \
    --proc /proc --dev /dev --tmpfs /tmp \
    --dir "$ctrl" --dir /sbbs/data --dir /sbbs/exec \
    --ro-bind "$ctrl/dosemu.conf" "$ctrl/dosemu.conf" \
    --dir "$ctrl/.dosemu" --ro-bind /dev/null "$ctrl/.dosemu/disclaimer" \
    --bind "$node" "$node" --bind "$PWD" "/sbbs/xtrn/$game" \
    --chdir "/sbbs/xtrn/$game" "$@"
