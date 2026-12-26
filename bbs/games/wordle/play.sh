#!/usr/bin/env bash
# Start BBS Tournament Wordle for one caller. $1 is the DOOR32.SYS file Synchronet wrote.
# The sandbox shows the game only its program, its own data and that file, with no network.
umask 077
data=/sbbs/data/wordle
# The BBS doesn't ask for real names. Give the game the BBS name in its place, without quotation marks,
# which would break its score database.
drop=$(dirname "$1")/wordle.sys
awk 'NR == FNR { line[FNR] = $0; next } FNR == 6 || FNR == 7 { $0 = line[7]; gsub(/"/, "") } { print }' "$1" "$1" > "$drop"
# Choose the month's words in one write. The game saves them one at a time, which takes about a minute when the
# disk is busy. It keeps any it finds.
python3 - $data/wordledb.db <<'PY' 2>>$data/door.log
import calendar, datetime, sqlite3, sys, zoneinfo
today = datetime.datetime.now(zoneinfo.ZoneInfo("America/New_York"))
days = calendar.monthrange(today.year, today.month)[1]
with sqlite3.connect(sys.argv[1], timeout=30) as db:
    for day in range(1, days + 1):
        db.execute("INSERT OR IGNORE INTO tblWordsByDate SELECT ?, strWord FROM tblWords ORDER BY RANDOM() LIMIT 1",
                   (f"{today:%Y-%m}-{day:02}",))
PY
# The BBS holds the right to use low ports, which bubblewrap refuses to start with.
exec setpriv --ambient-caps -all --inh-caps -all \
    bwrap --unshare-all --die-with-parent --clearenv --setenv TZ America/New_York --setenv TERM ansi \
    --ro-bind /usr /usr --symlink usr/lib /lib --symlink usr/lib64 /lib64 \
    --proc /proc --dev /dev --tmpfs /tmp \
    --ro-bind /opt/wordle /opt/wordle --bind $data $data --ro-bind "$drop" /door32.sys \
    --chdir $data /opt/wordle/bbswordle -D/door32.sys 2>>$data/door.log
