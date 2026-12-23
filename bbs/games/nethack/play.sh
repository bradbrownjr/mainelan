#!/usr/bin/env bash
# Start NetHack for one caller. $1 is the DOOR32.SYS file Synchronet wrote.
# NetHack finds a saved game by the hero's name, so each caller gets a name nobody else has.
umask 027
data=/sbbs/data/nethack
mapfile -t caller < <(tr -d '\r' < "$1")
number=${caller[4]}
[[ $number =~ ^[0-9]+$ ]] || exit 1
name=${caller[6]//[^A-Za-z0-9]/_}
name=${name:0:20}
owner=$data/names/${name,,}
(set -o noclobber; echo "$number" > "$owner") 2>/dev/null
[ "$(cat "$owner")" = "$number" ] || name=${name}_$number
mkdir -p "$data/players/$number"
exec 9>"$data/players/$number/lock"
if ! flock -n 9; then
    printf '\r\n  You already have a NetHack game open on another line.\r\n'
    sleep 3
    exit
fi
# After a crash, turn the game's working files back into a saved game. NetHack's own question
# about this is easy to cancel by accident.
if [ -e "$data/$UID$name.0" ]; then
    /opt/nethack/recover -d "$data" "$UID$name" >/dev/null 2>&1
fi
exec env -i HOME="$data/players/$number" USER="$name" TERM=pcansi TERMINFO=/opt/nethack/terminfo ESCDELAY=250 PATH=/usr/bin:/bin /opt/nethack/nethack -u"$name"
