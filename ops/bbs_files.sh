#!/usr/bin/env bash
# Look for newer BBS software now, in place of waiting for the weekly timer. It says what changed through ntfy too.
set -euo pipefail
set -a
source "$HOME/.config/mainelan/config"
set +a
exec python3 -B "$(dirname "$0")/bbs_files.py"
