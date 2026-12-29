#!/usr/bin/env bash
# Put a BBS backup on a new VM, after install.sh has run there.
#   restore.sh bradb@new-vm bbs-DATE.tar.gz.age
# The archive is one of the files backup.sh saves on the MaineLAN host.
# Turn the old VM off first if the new one takes over its address.
set -euo pipefail
host=${1:?user@new-vm} archive=${2:?archive name}
here=$(cd "$(dirname "$0")" && pwd)
source "$HOME/.config/mainelan/config"
key="$HOME/.config/mainelan/recovery.agekey"
to() { ssh -oBatchMode=yes "$host" "$@"; }
to 'test -x /sbbs/exec/sbbs && id sbbs >/dev/null' || { echo "Run install.sh on $host first." >&2; exit 1; }
# A new install has at most the guest account.
members=$(to 'sudo cat /sbbs/data/user/user.tab 2>/dev/null | wc -l')
if [ "$members" -gt 1 ]; then
    echo "$host already holds a BBS. Restore onto a new VM." >&2
    exit 1
fi

to 'sudo systemctl stop sbbs 2>/dev/null || true'
ssh -oBatchMode=yes "$MAINELAN_HOST" "cat '/mnt/user/backups/MaineLAN/$(basename "$archive")'" |
    age -d -i "$key" | to 'sudo tar -C / -xpzf -'
# The backup leaves out the programs in /opt, so build them again.
source=$(mktemp -d)
trap 'rm -rf "$source"' EXIT
"$here/ours.sh" tellin "$source/tellin-source"
"$here/ours.sh" theya "$source/theya-source"
tar -C "$here" --exclude=__pycache__ -cf - . -C "$here/../../rns-lord" igm -C "$source" tellin-source theya-source |
    to 'rm -rf ~/bbs; mkdir ~/bbs; tar -C ~/bbs -xf -'
to 'set -e; cd ~/bbs
    sudo bash secure.sh
    sudo bash lordts.sh ~/bbs/igm
    sudo bash nethack.sh
    sudo bash golf.sh
    sudo bash usurper.sh
    sudo bash adventures.sh
    sudo bash anetprism.sh
    sudo bash dragrace.sh
    sudo bash cattyware.sh
    sudo bash stradio.sh
    sudo bash wordle.sh
    sudo bash tellin.sh ~/bbs/tellin-source
    sudo bash theya.sh ~/bbs/theya-source
    sudo systemctl daemon-reload
    sudo systemctl enable --now sbbs'
echo "Restored. Run update.sh with BBS_HOST=$host to refresh the screens and pages."
