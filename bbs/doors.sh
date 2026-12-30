#!/usr/bin/env bash
# Install or update a door game from here, and see which versions the BBS runs.
# Set BBS_HOST and MAINELAN_HOST in ~/.config/mainelan/config.
set -euo pipefail
cd "$(dirname "$0")"
usage() {
    cat <<'TEXT'
bbs/doors.sh versions      List what the BBS runs, and anything newer. Sends nothing to ntfy
bbs/doors.sh idle          Say whether the BBS can be stopped now
bbs/doors.sh install NAME  Back up the BBS, stop it, run NAME.sh there and start it again
TEXT
    exit "${1:-0}"
}
source "$HOME/.config/mainelan/config"
export BBS_HOST

case "${1:-}" in
versions)
    # The same lookup ops/bbs_watch.py makes each day, with nothing remembered.
    PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$HOME/.local/lib/mainelan" python3 - <<'PY'
import sys, time
import bbs_watch
wrong, _, programs, _ = bbs_watch.look({})
print(*wrong, sep="\n", end="\n" if wrong else "")
if not programs:
    sys.exit("Couldn't read the versions.")
print("The BBS runs:", *(f"  {p[0]} {p[1]}" for p in programs), sep="\n")
for _, text, _ in bbs_watch.updates({}, programs, time.time()) or [(0, "Nothing newer found.", 0)]:
    print(text)
PY
    ;;
idle) ssh -oBatchMode=yes "$BBS_HOST" 'sudo bash -s' < idle.sh ;;
install)
    name=${2:-}
    [[ $# = 2 && $name =~ ^[a-z0-9]+$ ]] || usage 1
    [ -f "$name.sh" ] && { [ -d "games/$name" ] || [[ $name = tellin || $name = theya ]]; } ||
        { echo "There is no $name.sh with a games/$name folder." >&2; exit 1; }
    bash -n "$name.sh"
    extra=() argument=
    if [ "$name" = lordts ]; then
        extra=(-C "$PWD/../../rns-lord" igm) argument=igm
    elif [[ $name = tellin || $name = theya ]]; then
        source=$(mktemp -d)
        trap 'rm -rf "$source"' EXIT
        ./ours.sh "$name" "$source/$name-source"
        extra=(-C "$source" "$name-source") argument=$name-source
    fi
    ./backup.sh
    # The BBS starts again even if the install fails.
    tar --exclude=__pycache__ -cf - "$name.sh" idle.sh configure.py games "${extra[@]}" | ssh -oBatchMode=yes "$BBS_HOST" "set -eu
        d=\$(mktemp -d); trap 'rm -rf \"\$d\"' EXIT
        tar -xf - -C \"\$d\"; chmod -R a+rX \"\$d\"; cd \"\$d\"
        sudo bash idle.sh
        sudo bash -c 'trap \"systemctl start sbbs\" EXIT; systemctl stop sbbs; bash $name.sh $argument && sudo -u sbbs python3 configure.py /sbbs --games'
        sleep 5; systemctl is-active sbbs"
    echo "Installed $name."
    ;;
"" | help | --help) usage ;;
*) usage 1 ;;
esac
