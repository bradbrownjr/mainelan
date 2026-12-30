# Operating MaineLAN

## Where things run

Public DNS points the apex to the home WAN address. The www CNAME follows the apex. On the LAN, Unbound sends both names to the firewall. OPNsense Caddy handles HTTPS and forwards the original host header to Unraid Caddy over HTTP. Unraid serves the static build and redirects www to the apex, preserving path and query. Hugo runs once per build. The old Hugo development container can stay stopped.

On Unraid the Caddy mount at `/var/www` contains the original `mainelan` directory, `.mainelan-releases/<commit>/` and a relative link named `mainelan-live`. The apex document root is `/var/www/mainelan-live`. Only a release’s public directory belongs under that link. Keep source, locks, status templates and snapshots outside the served tree. Retain the whole mount when backing up. Private paths, configuration backups and DNS recovery notes live on the development LXC in `~/mainelan-ops/deployment.md`.

## Publish

Use a trusted checkout on the development LXC with Git, Bash, Python 3 and SSH. The Unraid target needs Python 3.11, tar, Docker, the Hugo image named by `HUGO` in `ops/release.py`, and the mount and Caddy setup above. The publisher can run commands on the server. Review changes to scripts before using them. The build never downloads an image, so after changing `HUGO` run `docker pull` with the full pinned name on Unraid first.

Set the two SSH destinations in `~/.config/mainelan/config` with permissions 0600. Use plain assignments compatible with both Bash and systemd. The probe is a separate external machine with curl. Both hosts need noninteractive key access and verified host keys.

```sh
MAINELAN_HOST=unraid-ssh-alias
MAINELAN_PROBE=external-ssh-alias
```

Preview as described in the [README](../README.md). Check the page on a phone and desktop. Commit the intended changes, then run from the repository root.

```sh
python3 -m unittest discover -s tests
./deploy.sh --list
./deploy.sh --check
./deploy.sh
```

Record the previous release before publishing. The check builds HEAD on Unraid without switching. Publishing builds again from the committed website subtree. Both use a network-isolated container and fail on Hugo warnings, missing required output or malformed status placeholders. Publication and monitoring share a lock. The publisher atomically replaces the live link, compares Caddy responses with the release files and restores the prior link on a mismatch.

From an external host verify the homepage, status timestamp and www redirect. Inspect any page you changed as well.

```sh
curl -fsS https://mainelan.net/ | grep '<title>'
curl -fsS https://mainelan.net/status/ | grep 'Last check'
curl -fsSI 'https://www.mainelan.net/reticulum/?check=1'
```

The redirect should point to the same path and query at https://mainelan.net. A content deployment does not modify DNS, certificates or firewall rules. Releases are retained for rollback. Review disk usage periodically.

## Roll back

Run `./deploy.sh --list` after a failure or an interrupted SSH session. Select the full commit printed by that command and run `./deploy.sh --rollback COMMIT`. This also reactivates a previously built version without rebuilding it. Recheck the public endpoints. The special target `legacy` restores the original website from before monitoring, so /status/ will be absent until you switch forward. If the live link itself is missing, restore it on Unraid to the original sibling directory or a known good release’s public directory before running the script.

## Monitoring

The development LXC runs a five-minute systemd user timer. The external probe fetches the public homepage and the BBS home page over HTTPS. It leaves SSH alone, since that call would look like someone on the BBS. An isolated Reticulum client on the LXC fetches only the gateway homepage without identifying. The gateway result measures local reachability. Gopher and Gemini checks load the local menu and capsule. I2P has no check. Ours went out through the same router that hosts the eepsite, so it only tested itself, and its requests used up the tunnel’s daily limit for one caller. The website’s own status page leaves out the website check, since nobody can read that page while the site is down. The other editions show it.

Only the most recent timestamp and five states are stored in the release area. The monitor writes static HTML by atomic rename. A preview without the monitor displays pending values. Treat results older than 15 minutes as unknown. If the timestamp stops advancing, check the LXC, SSH connectivity and the user service first.

```sh
systemctl --user list-timers 'mainelan*'
systemctl --user start mainelan-status.service
journalctl --user -u mainelan-status.service -n 10
```

To install or update the monitor, run `./ops/install-monitor.sh` after reviewing the scripts. It copies runtime files and the sibling rns-apps fetch utility outside the checkout, installs the units and starts a check immediately. Set RNS_FETCH to override the utility path. The client uses the NomadNet pipx environment. Keep the user manager running across logout with lingering. Repeat installation after updating the monitor or its remote release code. Stop the schedule with `systemctl --user disable --now mainelan-status.timer`.

The mainelan-backup user timer runs `bbs/backup.sh` every night through `ops/bbs_nightly.sh`, then `ops/prune.py` clears out old BBS backups. [The sysop guide](sysop.md) says when and how many are kept. See the last run with `journalctl --user -u mainelan-backup`. Run `./ops/install-monitor.sh` again after changing those files, `bbs/backup.sh` or `bbs/idle.sh`. Service and settings backups are still made by hand.

The mainelan-bbs user timer checks the BBS from inside its VM every five minutes and sends private messages to `NTFY_URL` in `~/.config/mainelan/config`. It sends counts of new members and posts, and says when the BBS stops answering. Once a day it also asks GitHub for new versions of what the BBS runs. It also reminds you once a month when a holiday is running out of dates. The mainelan-files timer updates the software people can download from the BBS every Sunday, as [bbs/README.md](../bbs/README.md) explains. [The sysop guide](sysop.md) covers what to do. Run `./ops/install-monitor.sh` again after changing `ops/bbs_watch.py`, `ops/bbs_files.py` or `bbs/sysop.js`.

```sh
journalctl --user -u mainelan-bbs.service -n 10
```

## DNS and certificates

The independent mainelan-dns user timer checks the existing dynamic address every five minutes. It stops writing if the managed address differs from its saved state. Keep the FTP and mail addresses independent of the web address. For discrepancies, compare both authoritative nameservers from outside the LAN, then check internal A, MX and TXT answers separately. Preserve the domain-specific typetransparent Unbound configuration during recovery.

OPNsense ACME renews the two-name certificate through cPanel DNS validation and reloads Caddy. Check DNS propagation and the ACME log before retrying a failed renewal. Verify the served certificate externally.

```sh
openssl s_client -connect mainelan.net:443 -servername mainelan.net </dev/null 2>/dev/null |
  openssl x509 -noout -issuer -dates -ext subjectAltName
```

## Assistant skill

The shared source is [skills/mainelan/SKILL.md](../skills/mainelan/SKILL.md). After edits, validate the skill and refresh the local copies in ~/.agents/skills/mainelan, ~/.claude/skills/mainelan and ~/.hermes/skills/mainelan. Include agents/openai.yaml in the Codex copy. Restart clients that cache the skill list.

[skills/mainelan-bbs/SKILL.md](../skills/mainelan-bbs/SKILL.md) covers the BBS and its door games. It is for Hermes, and its copy goes in ~/.hermes/skills/mainelan-bbs.

### Check the public Reticulum route

Run `./ops/check-gateway.sh` from the development LXC after installing the monitor. The external SSH host must permit local port forwarding. The command opens a temporary loopback listener and the external host resolves and connects to gateway.mainelan.net on TCP 4242. An isolated client fetches the gateway home page and NODES through that route. The check prints timings, discards the page bodies and closes the tunnel. It has no effect on the public status display.

For a routing review, compare aggregate announcement rates with the number of fresh paths selected per uplink at multiple times. Neither measure proves a page can be loaded. Keep peer details and raw path tables out of logs. Arrange permission with other operators before scheduling their pages for checks.

## I2P edition

The I2P Compose project runs the mainelan-eepsite companion alongside the existing router. It shares the router’s network namespace and serves a dedicated read-only directory on loopback port 18098. The MaineLAN HTTP tunnel starts with the router. Keep the router’s persistent configuration, tunnel settings and private destination key together in protected backups. Losing the key changes the public Base32 address.

Use the [private build instructions](../eepsite/README.md) for updates. Use the combined release for shared guides. Website-only releases leave the eepsite untouched. The monitoring service also writes the existing results into the I2P status template. Check the companion after any router replacement and verify the public guide’s address through a separate I2P client. Do not add a public port, DNS entry or public proxy route for this listener.

## Combined publishing

`./publish.py` in the repository root is a menu for everyday updates. It writes and edits pages, runs the tests, commits, pushes, publishes to every service including the BBS, adds and edits directory listings, opens our pages on each network, runs the backups, looks after the BBS (shared files, members, posts, sign-ups, blocked addresses and its setup program) and undoes a release. It reads server names from `~/.config/mainelan/config`, and `ops/config.example` shows the format. The steps below are what it runs.

Write one public story per file in `website/content/bulletins/`. Follow the existing story’s three front matter fields and date format. Use lowercase alphanumeric slugs with hyphens, short paragraphs and simple Markdown. Keep private drafts and destination lists outside the checkout. The publisher rejects future stories and unsupported markup. Check ASCII conversion before committing.

From a clean checkout with the eepsite Python dependencies installed, run the following after committing the intended release.

```sh
python3 -m unittest discover -s tests
./ops/install-monitor.sh
./deploy.sh --list
./deploy.sh --check-all
./deploy.sh --all
```

Install the monitor before a release that changes `ops/monitor.py`, `ops/release.py` or the list of checks. An older monitor leaves new checks pending.

The combined workflow builds committed sources, validates the Hugo output and feeds, saves a rollback copy, updates allowlisted files and then switches the website. The gateway reads artwork and native articles from its local mirror. `--all` ends by fetching every shared page over Gopher, Gemini and I2P and comparing it with the commit. The I2P part uses the operator’s MAINELAN_I2P_PROXY and MAINELAN_EEPSITE values. Run that check again with `./deploy.sh --verify`. Check the newest story in NomadNet by hand. The website-only workflow remains available for changes confined to Hugo.

Use `./deploy.sh --undo-all FULL_COMMIT` with the currently live combined revision to restore its immediately preceding website and companion files. A failed activation restores companion content automatically, and the same commit can then be released again. A power loss or interrupted transfer during activation can require manual recovery from the edition rollback folder. Images and private directories are independently managed. When an image changes, copy it to the I2P and Gemini content folders by hand. Never restore a sample directory over live listings.

Gopher and Gemini each keep their native directory under their own content root. The release adds a local link only when that directory exists. Use plain Gemtext in `directory.gmi` and a Gophernicus map in `directory/gophermap`. Review recommendations manually. The I2P directory stays on I2P, and the gateway maintains NODES. Never copy individual listings to the shared publication. Monitoring is limited to MaineLAN services.

## A new development computer

Run `./setup.sh` from a fresh clone on Debian or Ubuntu. It installs the programs, makes an SSH key, asks for the recovery key, restores the private settings and checks each server. It never replaces an existing file. SSH keys are not in the backup, so add the new public key to each server. Let it take over the scheduled jobs only when the old computer has stopped running them.

`python3 ops/computer.py backup HOST` saves those settings, encrypted with the recovery key, beside the other archives. The menu’s **Back everything up** runs it with the service and BBS backups.

## Recovery copy

Run `ops/backup.sh` from the development machine with age and age-keygen installed. The script streams selected service files, including keys and a consistent SQLite backup, into an encrypted archive. It decrypts and verifies the archive locally, checks SQLite integrity and compares the encrypted copy on the server. It does not stop services. The files span multiple live services and are not a single point-in-time snapshot.

Protect `~/.config/mainelan/recovery.agekey` separately from the encrypted archives. Keep an offline copy of the key. Losing it makes the corresponding archives unusable. This on-demand backup does not replace off-site storage or a complete server backup. Keep the existing key across releases. Restore first into an isolated directory, confirm permissions and identities, and stop affected services before restoring production files. Do not run duplicate network identities. Do not put keys or decrypted files in Git.
