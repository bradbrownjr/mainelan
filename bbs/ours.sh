#!/usr/bin/env bash
# Copy a game written for MaineLAN out of its own repository, beside this one: ours.sh NAME FOLDER
# It takes what is committed on the branch below, without the tests. doors.sh and restore.sh send the folder to the VM.
set -euo pipefail
case "$1" in
tellin) repo=hahd-tellin branch=main ;;
theya) repo=cant-get-theya branch=simulator ;;
*) echo "No repository is listed for $1." >&2; exit 1 ;;
esac
repo=$(cd "$(dirname "$0")/../../$repo" && pwd)
mkdir -p "$2"
git -C "$repo" archive "$branch" kit "$1" tools/bbs ":!kit/tests" ":!$1/tests" | tar -xf - -C "$2"
git -C "$repo" rev-parse --short "$branch" > "$2/version"
