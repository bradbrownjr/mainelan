#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [[ -f ~/.config/mainelan/config ]]; then
    set -a
    source ~/.config/mainelan/config
    set +a
fi
export MAINELAN_HOST="${MAINELAN_HOST:?Set MAINELAN_HOST in ~/.config/mainelan/config}"
case "${1:-publish}" in
    publish|--check)
        git diff --quiet HEAD -- website && [[ -z $(git ls-files --others --exclude-standard website) ]] ||
            { echo "Commit website changes before building HEAD." >&2; exit 1; }
        rev=$(git rev-parse HEAD)
        git archive "$rev:website" | python3 ops/remote.py "${1:-publish}" "$rev"
        ;;
    --all|--check-all)
        sources=(website identity publications.py eepsite gemini gopher ops bbs/holidays.py bbs/holidays.toml)
        git diff --quiet HEAD -- "${sources[@]}" && [[ -z $(git ls-files --others --exclude-standard "${sources[@]}") ]] ||
            { echo "Commit public sources and tools first." >&2; exit 1; }
        rev=$(git rev-parse HEAD)
        python3 ops/bundle.py "$rev" | python3 ops/remote.py "$1" "$rev"
        if [[ $1 == --all ]]; then
            python3 ops/check_release.py "$rev"
        fi
        ;;
    --verify) python3 ops/check_release.py "$(git rev-parse HEAD)" ;;
    --list|--rollback|--undo-all) python3 ops/remote.py "$@" </dev/null ;;
    *) echo 'Usage: ./deploy.sh [--check | --list | --rollback RELEASE | --check-all | --all | --verify | --undo-all RELEASE]' >&2; exit 2 ;;
esac
