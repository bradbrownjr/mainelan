#!/usr/bin/env bash
# Set up a Debian or Ubuntu computer to work on MaineLAN. It can be run again at any time.
# It never replaces a file that is already there.
set -euo pipefail
cd "$(dirname "$0")"
step() { printf '\n== %s\n' "$*"; }
ask() { local answer; read -rp "$1 [y/N] " answer; [[ $answer == [yY]* ]]; }
conf="$HOME/.config/mainelan"
key="$conf/recovery.agekey"
export PATH="$HOME/.local/bin:$PATH"

step "Programs"
missing=()
need() { command -v "$1" >/dev/null || missing+=("$2"); }
need git git; need ssh openssh-client; need curl curl; need openssl openssl; need nano nano
need lynx lynx; need amfora amfora; need age age; need pipx pipx; need gh gh
python3 -c 'import yaml' 2>/dev/null || missing+=(python3-yaml)
python3 -c 'import markdown_it' 2>/dev/null || missing+=(python3-markdown-it)
if (( ${#missing[@]} )); then
    echo "Missing: ${missing[*]}"
    if ask "Install them with sudo apt?"; then
        sudo apt-get update -q
        sudo apt-get install -y "${missing[@]}"
    fi
else
    echo "All here."
fi
if ! command -v nomadnet >/dev/null && ask "Install NomadNet? It checks and opens the gateway."; then
    pipx install nomadnet
fi

step "SSH key"
if [[ ! -f ~/.ssh/id_ed25519 ]]; then
    ssh-keygen -t ed25519 -f ~/.ssh/id_ed25519
fi
echo "Each server has to accept this computer's public key:"
cat ~/.ssh/id_ed25519.pub
echo "On Unraid, open Users, choose root and add it under SSH authorized keys."

step "Unraid"
host=$(sed -n 's/^MAINELAN_HOST=//p' "$conf/config" 2>/dev/null || true)
[[ -n $host ]] || read -rp "Unraid login, such as root@ADDRESS: " host
until ssh -oConnectTimeout=10 -- "$host" true; do
    ask "No connection. Try again?" || exit 1
done
echo "Connected."

step "Recovery key"
if [[ ! -f $key ]]; then
    mkdir -p "$conf"; chmod 700 "$conf"
    echo "Paste the line that starts with AGE-SECRET-KEY from your password manager. It won't show."
    read -rsp "Key: " secret; echo
    (umask 077; printf '%s\n' "$secret" > "$key.new")
    unset secret
    if ! age-keygen -y "$key.new" >/dev/null; then
        rm -f "$key.new"
        echo "That isn't a complete recovery key. Run this again."
        exit 1
    fi
    mv "$key.new" "$key"
fi
echo "The recovery key is in place."

step "Private settings"
python3 ops/computer.py restore "$host"
if [[ -s $conf/ssh-hosts ]] && ! grep -qF "$(head -1 "$conf/ssh-hosts")" ~/.ssh/config 2>/dev/null; then
    (umask 077; { echo; cat "$conf/ssh-hosts"; } >> ~/.ssh/config)
    echo "Added the outside server to ~/.ssh/config"
fi

step "Gateway repository"
set -a; source "$conf/config"; set +a
apps="${RNS_APPS_DIR:-../rns-apps}"
[[ -d $apps ]] || git clone https://github.com/bradbrownjr/rns-apps.git "$apps"
echo "It is in $(cd "$apps" && pwd)"

step "Checks"
python3 -m unittest discover -s tests >/dev/null 2>&1 && echo "The tests pass." || echo "The tests fail. Run: python3 -m unittest discover -s tests"
for name in MAINELAN_HOST MAINELAN_PROBE BBS_HOST; do
    [[ -n ${!name:-} ]] || continue
    if ssh -oBatchMode=yes -oStrictHostKeyChecking=accept-new -oConnectTimeout=10 -- "${!name}" true 2>/dev/null; then
        echo "$name: connected"
    else
        echo "$name: no connection. Add the public key above to that server, or start it."
    fi
done
git config --global user.name >/dev/null || echo "Set your Git name and email with git config --global."
gh auth status >/dev/null 2>&1 || echo "Sign in to GitHub so you can publish: gh auth login && gh auth setup-git"

step "Scheduled jobs"
echo "One computer keeps the status page and the website's DNS address up to date."
echo "Say no if the old computer is still running, so two of them don't do the same job."
if ask "Should this computer take over those jobs?"; then
    ./ops/install-monitor.sh
    mkdir -p ~/.config/systemd/user
    cp ~/mainelan-ops/mainelan-dns.{service,timer} ~/.config/systemd/user/
    systemctl --user daemon-reload
    systemctl --user enable --now mainelan-dns.timer
    sudo loginctl enable-linger "$USER"
    systemctl --user list-timers 'mainelan*' --no-pager
fi

step "Done"
echo "Run ./publish.py to open the menu."
