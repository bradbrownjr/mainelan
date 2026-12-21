#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ -f ~/.config/mainelan/config ]]; then
    source ~/.config/mainelan/config
fi
export MAINELAN_HOST="${MAINELAN_HOST:?Set MAINELAN_HOST in ~/.config/mainelan/config}"
case "${1:-publish}" in
    publish|--check)
        git diff --quiet HEAD -- website && [[ -z $(git ls-files --others --exclude-standard website) ]] ||
            { echo "Commit website changes before building HEAD." >&2; exit 1; }
        rev=$(git rev-parse HEAD)
        git archive "$rev:website" | python3 ops/remote.py "${1:-publish}" "$rev"
        ;;
    --list|--rollback) python3 ops/remote.py "$@" </dev/null ;;
    *) echo 'Usage: ./deploy.sh [--check | --list | --rollback RELEASE]' >&2; exit 2 ;;
esac
