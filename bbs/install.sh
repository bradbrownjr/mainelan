#!/usr/bin/env bash
# Install Synchronet and dosemu2 on a fresh Debian 13 VM. Run as root.
# Sources: wiki.synchro.net/install:nix and wiki.synchro.net/howto:dosemu
# An "sbbs" user must exist. Then run configure.py as that user with the BBS stopped.
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
# The December 25, 2026 daily build of v3.22a. upgrade.sh moves a running BBS to the commit named here.
COMMIT=219ad0a3bf229ee3b9ad7f2f0735a685b16e574f

apt-get update
apt-get install -y build-essential cmake perl zip unzip wget curl gpg git gdb libarchive-dev \
    libncurses-dev libnspr4-dev libmosquitto-dev libsystemd-dev libcap-dev libssl-dev \
    libsqlite3-dev python3 python-is-python3 pkg-config lrzsz gkermit unar sudo
install -d -o sbbs -g sbbs /sbbs
cd /sbbs
[ -d repo ] || sudo -u sbbs git clone -q https://gitlab.synchro.net/main/sbbs.git repo
sudo -u sbbs git -C repo checkout -q --detach $COMMIT
sudo -u sbbs cp repo/install/install-sbbs.mk .
sudo -u sbbs -H make -f install-sbbs.mk SYMLINK=1 NOCAP=1 NO_X=1 NO_GTK=1
cp /sbbs/repo/install/systemd/sbbs.service /etc/systemd/system/

curl -fsS 'https://keyserver.ubuntu.com/pks/lookup?op=get&search=0x6D9CD73B401A130336ED0A56EBE1B5DED2AD45D6' -o /root/k.asc
gpg --show-keys --with-colons /root/k.asc | grep -q '^fpr:::::::::6D9CD73B401A130336ED0A56EBE1B5DED2AD45D6:'
install -d -m 755 /etc/apt/keyrings
gpg --dearmor < /root/k.asc > /etc/apt/keyrings/dosemu2.gpg
chmod 644 /etc/apt/keyrings/dosemu2.gpg
printf 'Types: deb\nURIs: https://ppa.launchpadcontent.net/dosemu2/ppa/ubuntu\nSuites: noble\nComponents: main\nSigned-By: /etc/apt/keyrings/dosemu2.gpg\n' > /etc/apt/sources.list.d/dosemu2.sources
# Keep Debian's own packages ahead of the Ubuntu PPA.
printf 'Package: *\nPin: release o=LP-PPA-dosemu2\nPin-Priority: 100\n' > /etc/apt/preferences.d/dosemu2
apt-get update
apt-get install -y dosemu2
systemctl daemon-reload
"$(dirname "$0")/secure.sh"
