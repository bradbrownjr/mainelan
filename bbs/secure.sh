#!/usr/bin/env bash
# Host the browser terminal on the BBS and limit what the VM can connect to. Run as root in the VM.
# install.sh runs this. It can be run again. Then run configure.py, which points the pages here.
set -euo pipefail
DEBIAN_FRONTEND=noninteractive apt-get install -y -q bubblewrap nftables >/dev/null

# fTelnet, unmodified: https://github.com/rickparrish/fTelnet (AGPL-3.0)
FTELNET=5eb2c5183ab7c7768269a7d3fc8a66a634570289
SCRIPT_SHA=8f5a7fbd3427846cf453adc17391936858183087270d78ddebc863ee8e37db6e
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
curl -fsSL "https://codeload.github.com/rickparrish/fTelnet/tar.gz/$FTELNET" | tar -xz -C "$tmp" --strip-components=1
echo "$SCRIPT_SHA  $tmp/release/ftelnet.norip.noxfer.min.js" | sha256sum -c --quiet
web=/sbbs/webv4/root/ftelnet
install -d "$web"
cp -r "$tmp"/release/{ftelnet.css,ftelnet.norip.noxfer.min.js,fonts,keyboard} "$tmp/LICENSE" "$web/"
chown -R root:root "$web"
chmod -R u=rwX,go=rX "$web"

# DOS games run in a sandbox that shows them only their own folder. configure.py turns it on.
install -D -o root -g root -m 755 "$(dirname "$0")/dosjail.sh" /opt/mainelan/dosjail.sh
# ops/bbs_watch.py reads this to look for newer ones.
echo "rickparrish/fTelnet $FTELNET master" > /opt/mainelan/release

# The BBS runs as sbbs. It can reach other boards on the Internet by FTP, IRC, Finger, active users and
# instant messages, and the MUDs in the games menu, but nothing on private networks. Web ports stay shut, so
# callers can't use the BBS to reach the home's public address as if they were at home. DOS games have no
# network at all.
# The rest of the VM can reach the Internet for updates, and only DNS on private networks.
dns=$(resolvectl dns | grep -oE '([0-9]{1,3}\.){3}[0-9]{1,3}' | sort -u | paste -sd, -)
[ -n "$dns" ]
cat > "$tmp/nftables.conf" <<RULES
#!/usr/sbin/nft -f
# Written by bbs/secure.sh in the mainelan repository.
flush ruleset
table inet mainelan {
    ct helper ftp { type "ftp" protocol tcp; }
    chain output {
        type filter hook output priority filter; policy accept;
        oif lo accept
        ct state established,related accept
        meta l4proto ipv6-icmp accept
        meta skuid sbbs meta nfproto ipv6 counter reject
        meta skuid sbbs ip daddr { 10.0.0.0/8, 100.64.0.0/10, 169.254.0.0/16, 172.16.0.0/12, 192.168.0.0/16, 224.0.0.0/4 } counter reject
        # The helper lets in the data connections that belong to an FTP session.
        meta skuid sbbs tcp dport 21 ct helper set "ftp" accept
        meta skuid sbbs tcp dport { 18, 79, 6667 } accept
        meta skuid sbbs udp dport 11 accept
        # The MUDs in configure.py. The menu gives their addresses, so callers can't enter one.
        meta skuid sbbs tcp dport { 23, 2700, 3000, 3011, 4000, 4242, 9999 } accept
        meta skuid sbbs counter reject
        ip daddr { $dns } meta l4proto { tcp, udp } th dport 53 accept
        ip daddr { 10.0.0.0/8, 100.64.0.0/10, 169.254.0.0/16, 172.16.0.0/12, 192.168.0.0/16, 224.0.0.0/4 } counter reject
        ip6 daddr { fc00::/7, fe80::/10, ff00::/8 } counter reject
    }
}
RULES
nft -c -f "$tmp/nftables.conf"
[ -e /etc/nftables.conf.stock ] || cp /etc/nftables.conf /etc/nftables.conf.stock
install -m 755 "$tmp/nftables.conf" /etc/nftables.conf
# Start tracking connections first, or the rules would cut off the SSH session running this.
nft 'table inet warmup { chain output { type filter hook output priority filter; ct state established accept; }; chain input { type filter hook input priority filter; ct state established accept; }; }'
for _ in 1 2 3; do echo "Starting connection tracking"; sleep 1; done
systemctl enable nftables
nft -f /etc/nftables.conf  # replaces all rules in one step
