#!/usr/bin/env bash
# Look after members and posts on the BBS from here. Callers can stay connected.
# Set BBS_HOST in ~/.config/mainelan/config.
set -euo pipefail
source "$HOME/.config/mainelan/config"
usage() {
    cat <<'TEXT'
bbs/sysop.sh members                         List members, newest first
bbs/sysop.sh posts                           List the last 30 posts
bbs/sysop.sh delete-post BOARD NUMBER        Delete a post from that list
bbs/sysop.sh delete-member "NAME" [--posts]  Delete an account, and its posts and mail
bbs/sysop.sh signups on|off                  Let new people join, or not
bbs/sysop.sh blocked                         List blocked addresses
bbs/sysop.sh unblock ADDRESS                 Let a blocked address try again
TEXT
    exit "${1:-0}"
}
bbs() { ssh -oBatchMode=yes "$BBS_HOST" "$@"; }

case "${1:-}" in
members | posts | delete-post | delete-member)
    [ "$1" != delete-post ] || [ $# = 3 ] || usage 1
    [ "$1" != delete-member ] || [ $# = 2 ] || [ $# = 3 ] || usage 1
    args=$(printf '%q ' "$@")
    bbs "f=\$(mktemp /tmp/sysop.XXXXXX.js); trap 'rm -f \$f' EXIT; cat > \$f; chmod a+r \$f
        cd /; sudo -u sbbs /sbbs/exec/jsexec -n -c /sbbs/ctrl \$f $args </dev/null" < "$(dirname "$0")/sysop.js"
    ;;
signups)
    [[ "${2:-}" =~ ^(on|off)$ ]] || usage 1
    bbs "sudo -u sbbs python3 - $2" <<'PY'
import re, sys
path = "/sbbs/ctrl/main.ini"
text = open(path, encoding="latin-1", newline="").read()
old = re.search(r"^settings=(0x[0-9a-f]+)", text, re.M)
value = int(old[1], 16)
value = value & ~1 if sys.argv[1] == "on" else value | 1  # SM_CLOSED in sbbsdefs.h
with open(path, "r+", encoding="latin-1", newline="") as file:
    file.write(text[:old.start(1)] + hex(value) + text[old.end(1):])
    file.truncate()
open("/sbbs/ctrl/recycle.term", "w").close()  # The terminal server reads it again once it's idle.
print("New people can join." if sys.argv[1] == "on" else "New people can't join until you turn sign-ups on.")
PY
    ;;
blocked) bbs "sudo grep -v '^;' /sbbs/text/ip.can || echo 'Nobody is blocked.'" ;;
unblock)
    [[ "${2:-}" =~ ^[0-9a-fA-F.:]+$ ]] || usage 1
    # The second file clears the growing delay after wrong passwords, for everyone.
    bbs "sudo awk -v a=$2 -F'\t' '\$1 == a { found = 1 } END { exit !found }' /sbbs/text/ip.can || { echo '$2 is not blocked.'; exit 1; }
        sudo sed -i '/^${2//./\\.}\t/d' /sbbs/text/ip.can; sudo -u sbbs touch /sbbs/ctrl/clear; echo 'Unblocked $2'"
    ;;
"" | help | --help) usage ;;
*) usage 1 ;;
esac
