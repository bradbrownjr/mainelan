#!/usr/bin/env bash
# Encrypted backup of the BBS: settings, users, messages, files and door data.
# The BBS stops for the few seconds it takes to read a consistent copy, once nobody is on it.
# Set BBS_HOST (and MAINELAN_HOST) in ~/.config/mainelan/config.
set -euo pipefail
umask 077
source "$HOME/.config/mainelan/config"
ssh -oBatchMode=yes "$BBS_HOST" 'sudo bash -s' < "$(dirname "$0")/idle.sh"
key="$HOME/.config/mainelan/recovery.agekey"
recipient=$(age-keygen -y "$key")
name="bbs-$(date -u +%Y%m%dT%H%M%SZ).tar.gz.age"
mkdir -p "$HOME/.local/state/mainelan"
tmp=$(mktemp -d "$HOME/.local/state/mainelan/bbs.XXXXXXXX")
trap 'rm -f "$tmp/archive.age" "$tmp/list"; rmdir "$tmp"' EXIT
ssh -oBatchMode=yes "$BBS_HOST" 'sudo bash -c "
    trap \"systemctl start sbbs\" EXIT
    systemctl stop sbbs
    tar -C / -czf - --exclude=sbbs/repo/.git --exclude=sbbs/repo/src --exclude=sbbs/repo/3rdp \
        --exclude=sbbs/data/dirs/bbs \
        sbbs etc/systemd/system/sbbs.service
"' | age -r "$recipient" -o "$tmp/archive.age"
age -d -i "$key" "$tmp/archive.age" | tar -tzf - > "$tmp/list"
for need in sbbs/ctrl/main.ini sbbs/data/user/user.tab sbbs/ctrl/msgs.ini sbbs/repo/xtrn/lord/lord.js; do
    grep -qx "$need" "$tmp/list" || { echo "Missing $need" >&2; exit 1; }
done
dest=/mnt/user/backups/MaineLAN
ssh -oBatchMode=yes "$MAINELAN_HOST" "set -eu; umask 077; test ! -e $dest/$name; cat >$dest/$name.part; mv $dest/$name.part $dest/$name" < "$tmp/archive.age"
ssh -oBatchMode=yes "$MAINELAN_HOST" "cat $dest/$name" | cmp - "$tmp/archive.age"
echo "Verified $(wc -l < "$tmp/list") entries in $name"
