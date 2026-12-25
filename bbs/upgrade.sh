#!/usr/bin/env bash
# Move the BBS to the Synchronet commit named in install.sh. Run as root in the VM, from a copy of bbs/.
#   upgrade.sh build    Compile it in /sbbs-next. Callers can stay on.
#   upgrade.sh switch   Stop the BBS, keep the old copy in /sbbs-before, move to the new one and start.
#                       The copy from the upgrade before that is deleted once the BBS is running.
#   upgrade.sh back     Return to /sbbs-before. Loses anything callers did since the switch.
# Steps follow wiki.synchro.net/install:nix#updating. Take a backup before switching.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
COMMIT=$(sed -n 's/^COMMIT=//p' "$here/install.sh")
next=/sbbs-next before=/sbbs-before older=/sbbs-before-older
as() { (cd / && sudo -u sbbs "$@"); }

build() {
    DEBIAN_FRONTEND=noninteractive apt-get install -y -q cmake >/dev/null  # New since v3.21e.
    install -d "$next"
    # Root fetches the source because secure.sh keeps the sbbs user off the network.
    # Starting from the running copy's history leaves only the newest changes to download.
    if [ ! -d "$next/repo" ]; then
        install -d "$next/repo"
        cp -r /sbbs/repo/.git "$next/repo/"
    fi
    # Synchronet's GitHub mirror answers faster than its own server. The commit ID proves the content.
    git -c safe.directory="*" -C "$next/repo" fetch -q https://github.com/SynchronetBBS/sbbs.git "$COMMIT"
    git -c safe.directory="*" -C "$next/repo" checkout -q --force --detach "$COMMIT"
    cp "$next/repo/install/install-sbbs.mk" "$next/"
    chown -R sbbs:sbbs "$next"
    # It has to be compiled at the path it will run from, so this job alone sees /sbbs-next as /sbbs.
    systemd-run --quiet --wait --collect --pipe -p User=sbbs -p Nice=19 -p BindPaths="$next:/sbbs" \
        -p WorkingDirectory=/sbbs -E HOME=/tmp \
        make -f install-sbbs.mk SYMLINK=1 NOCAP=1 NO_X=1 NO_GTK=1
    test -x "$next/repo/src/sbbs3/gcc.linux.x64.exe.release/sbbs"
    echo "Built $(git -c safe.directory="*" -C "$next/repo" log -1 --format='%h from %cs')"
}

# Players, scores and added games live among Synchronet's own files. List them, from inside the old copy:
# everything Synchronet doesn't ship, and shipped files the BBS writes to. Files configure.py changes have
# a .stock copy, and it changes them again in the new version.
carried() {
    git -c safe.directory="*" ls-files -o |
        grep -vE '^(exec|src|3rdp)/|\.stock$|\.xjs\.ssjs$|/gcc\.linux\.' || true
    git -c safe.directory="*" diff --name-only | while read -r file; do
        [ -e "$file.stock" ] || echo "$file"
    done
}

switch() {
    test -x "$next/repo/src/sbbs3/gcc.linux.x64.exe.release/sbbs" || { echo "Run upgrade.sh build first." >&2; exit 1; }
    [ ! -e "$older" ] || { echo "The last switch didn't finish. Run upgrade.sh back first." >&2; exit 1; }
    bash "$here/idle.sh"
    systemctl stop sbbs
    [ ! -e "$before" ] || mv "$before" "$older"
    install -d -o sbbs -g sbbs -m 700 "$before"
    trap 'echo "The upgrade failed. Run upgrade.sh back." >&2' ERR
    cp -a /sbbs/ctrl /sbbs/data /sbbs/mods "$before/"
    # Settings files nobody changed move to the new version. The rest stay, and new ones are added.
    (cd "$next/repo/ctrl" && find . -type f) | while read -r file; do
        if [ ! -e "/sbbs/ctrl/$file" ] || cmp -s "/sbbs/ctrl/$file" "/sbbs/repo/ctrl/$file"; then
            as install -D -m 664 "$next/repo/ctrl/$file" "/sbbs/ctrl/$file"
        fi
    done
    (cd /sbbs/repo && carried > "$before/carried"
        # The folders go in the list too, so they keep their owner.
        while read -r file; do
            while [ "$file" != . ]; do echo "$file"; file=$(dirname "$file"); done
        done < "$before/carried" | sort -u | tar -cf - --no-recursion -T -) | tar -C "$next/repo" -xpf -
    mv /sbbs/repo "$before/repo"
    mv "$next/repo" /sbbs/repo
    cp /sbbs/repo/install/systemd/sbbs.service /etc/systemd/system/
    systemctl daemon-reload
    as /sbbs/exec/jsexec -n -c /sbbs/ctrl update.js -noavatars </dev/null
    install -d -o sbbs -g sbbs /sbbs/temp/configure
    cp -r "$here/." /sbbs/temp/configure/
    chown -R sbbs:sbbs /sbbs/temp/configure
    as python3 -B /sbbs/temp/configure/configure.py /sbbs
    rm -r /sbbs/temp/configure
    systemctl start sbbs
    sleep 10
    systemctl is-active --quiet sbbs
    trap - ERR
    rm -rf "$older"
    echo "Carried over $(wc -l < "$before/carried") files. The old version is in $before."
    echo "Now go through synchronet-concerns.md in the private operations notes."
}

back() {
    test -d "$before/repo" || { echo "There's no old version in $before." >&2; exit 1; }
    systemctl stop sbbs
    install -d "$next"
    for part in repo ctrl data mods; do
        [ ! -e "$next/$part" ] || rm -r "${next:?}/$part"
        mv "/sbbs/$part" "$next/$part"
        mv "$before/$part" "/sbbs/$part"
    done
    rm -r "$before"
    [ ! -e "$older" ] || mv "$older" "$before"
    cp /sbbs/repo/install/systemd/sbbs.service /etc/systemd/system/
    systemctl daemon-reload
    systemctl start sbbs
    echo "Back on the old version. The newer one is in $next."
}

case "${1:-}" in
build | switch | back) "$1" ;;
*) sed -n '2,7s/^# //p' "$0"; exit 1 ;;
esac
