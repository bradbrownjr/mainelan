#!/usr/bin/env bash
set -euo pipefail
umask 077
cd "$(dirname "$0")"
source "$HOME/.config/mainelan/config"
key="$HOME/.config/mainelan/recovery.agekey"
mkdir -p "$HOME/.local/state/mainelan"
if [[ ! -f "$key" ]]; then
    age-keygen -o "$key" 2>/dev/null
fi
recipient=$(age-keygen -y "$key")
name="mainelan-$(date -u +%Y%m%dT%H%M%SZ).tar.gz.age"
tmp=$(mktemp -d "$HOME/.local/state/mainelan/backup.XXXXXXXX")
trap 'rm -f "$tmp/archive.age"; rmdir "$tmp"' EXIT
ssh -oBatchMode=yes "$MAINELAN_HOST" python3 - collect < recovery.py |
    age -r "$recipient" -o "$tmp/archive.age"
age -d -i "$key" "$tmp/archive.age" | python3 recovery.py verify
dest=/mnt/user/backups/MaineLAN
ssh -oBatchMode=yes "$MAINELAN_HOST" "set -eu; umask 077; test ! -L $dest; mkdir -p $dest; test ! -e $dest/$name; cat >$dest/$name.part; mv $dest/$name.part $dest/$name" < "$tmp/archive.age"
ssh -oBatchMode=yes "$MAINELAN_HOST" "cat $dest/$name" | cmp - "$tmp/archive.age"
echo "Verified encrypted backup $name"
