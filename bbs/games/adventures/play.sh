#!/usr/bin/env bash
# Start a text adventure for one caller: play.sh DOOR32.SYS story-file
# frotz -R keeps saved games and transcripts in the caller's own folder.
umask 027
data=/sbbs/data/adventures
mapfile -t caller < <(tr -d '\r' < "$1")
number=${caller[4]}
[[ $number =~ ^[0-9]+$ && $2 =~ ^[A-Za-z0-9_-]+\.z[1-8]$ && -f $data/stories/$2 ]] || exit 1
saves=$data/saves/$number
mkdir -p "$saves"
cd "$saves" || exit 1
printf '\r\n  Type SAVE before you leave, and RESTORE when you come back.\r\n\r\n  Press a key to start.'
stty raw -echo
read -rsn1 -t 120
stty sane
ulimit -f 2048  # 2 MB for one file
# pcansi uses only the screen codes that every BBS terminal knows.
exec env -i HOME="$saves" TERM=pcansi ESCDELAY=250 PATH=/usr/bin:/bin /usr/games/frotz -p -q -R "$saves" "$data/stories/$2"
