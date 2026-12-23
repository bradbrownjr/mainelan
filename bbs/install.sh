#!/usr/bin/env bash
# Install Synchronet v3.21e and dosemu2 on a fresh Debian 13 VM. Run as root.
# Sources: wiki.synchro.net/install:nix and wiki.synchro.net/howto:dosemu
# An "sbbs" user must exist. Then run configure.py as that user with the BBS stopped.
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
TAG=sbbs321e
# v3.21e predates dosemu2 support, so take these three files from this commit.
DOS=b1910e78c68dfb7249191878ad0a2d4b31c656e2
RAW=https://gitlab.synchro.net/main/sbbs/-/raw

apt-get update
apt-get install -y build-essential perl zip unzip wget curl gpg git gdb libarchive-dev \
    libncurses-dev libnspr4-dev libmosquitto-dev libsystemd-dev libcap-dev libssl-dev \
    libsqlite3-dev python3 python-is-python3 pkg-config lrzsz gkermit unar sudo
install -d -o sbbs -g sbbs /sbbs
cd /sbbs
sudo -u sbbs wget -qN $RAW/master/install/install-sbbs.mk
sudo -u sbbs -H make -f install-sbbs.mk SYMLINK=1 NOCAP=1 NO_X=1 TAG=$TAG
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
for file in dosemu.ini external.bat; do
    sudo -u sbbs curl -fsSL $RAW/$DOS/ctrl/$file -o /sbbs/exec/$file
done
sudo -u sbbs curl -fsSL $RAW/$DOS/ctrl/dosemu.conf -o /sbbs/ctrl/dosemu.conf
systemctl daemon-reload
"$(dirname "$0")/secure.sh"
