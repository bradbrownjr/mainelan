# MaineLAN project plan

[Project overview](README.md)

## What should work for a first-time visitor?

A visitor starting at mainelan.net should be able to choose a network, set up a client, open a MaineLAN destination, and find somewhere else to go. If a page fails to load, the guide should help them tell which step failed.

Let people choose where to begin. Each edition should help readers find a community on their own network and explain how to explore others if they want to.

## Public and network-specific content

| Publish on the public Web, Gopher, and Gemini | Keep within the relevant network |
| --- | --- |
| Setup instructions and MaineLAN's own entry points | Individual NomadNet and eepsite listings |
| How to use the directories | Directory submissions, ratings, and subscriptions |
| General troubleshooting and service availability | Destination announcements and reachability history |

Keep private peer arrangements, network topology, account details, and visitor activity out of public reporting. Keep runtime data, keys, credentials, and operational configuration outside this repository.

Build public editions from an explicit set of public source files. A public announcement can be republished inside either network. The public build should have no access to either directory database. Check generated pages, feeds, sitemaps, search indexes, and downloads with fictional directory entries before launch.

## Service layout

These are proposed routes. Verify each service before advertising it.

| Entry point | Purpose | Implementation |
| --- | --- | --- |
| `mainelan.net` and `www.mainelan.net` | Guides, bulletins, and service information | Hugo on Unraid, served by Caddy behind OPNsense Caddy, with www redirecting to the apex |
| `gateway.mainelan.net` | Existing Reticulum connection | Reticulum transport and a separate NomadNet node running rns-apps |
| `bbs.mainelan.net` | Web forums, terminal sessions, files, and games | Synchronet in a dedicated VM on Unraid |
| `gopher.mainelan.net` | Public guides, bulletin and status | Gophernicus, with a future Synchronet trial |
| `news.mainelan.net`, `irc.mainelan.net`, `hotline.mainelan.net` | Newsreader, chat, and Hotline access | Optional Synchronet services on the same VM |
| MaineLAN eepsite | I2P directory and guides | Existing I2P router and a dedicated site root. Verify the Base32 address before announcing a friendly name |
| `gemini.mainelan.net` | Text editions of public articles and guides | Standalone Gemini server on Unraid |

Keep the website, Reticulum gateway, NomadNet node, and eepsite available during BBS maintenance. Use the web proxy for HTTP traffic and plan each additional protocol's listener separately.

## Roadmap

### 1. Foundation

- [x] Establish the public repository, purpose, and directory privacy rules.
- [x] Adapt the Lakeside Maine artwork for ASCII, ANSI and Micron.
- [x] Document build and deployment procedures for maintainers and shared assistant skills. Keep machine-specific settings local.
- [x] Automate validated releases and rollback. Monitor the public website and MaineLAN’s own NomadNet home page every five minutes.

### 2. Website and connection guides

- [x] Build a local Hugo preview with the Lakeside Maine palette and credited public-domain artwork.
- [x] Publish the responsive Hugo site on Unraid with connection guides, community information and a public status page.
- [x] Write a Reticulum quick start and test the TCP configuration against MaineLAN Gateway.
- [x] Load the gateway and directory in MeshChat and NomadNet through an external TCP relay.
- [x] Review cPanel DNS, dynamic addressing, mail dependencies including SPF, and certificate coverage before changing the apex. Preserve the existing gateway route.
- [x] Verify HTTPS, the www redirect, and the guide from outside the LAN before announcing the site.

### 3. Reticulum connectivity and discovery

- [x] Check current uplink health and verify page loads through the public gateway.
- [ ] Compare reliability over time and review prospective peers with their operators.
- [x] In [rns-apps](https://github.com/bradbrownjr/rns-apps), distinguish **last heard** (node announcement) from **last reached** (a sysop’s explicit report after opening that page).
- [x] Keep reports inside NomadNet. Use ordinary visits without polling remote sites or tracking clicks. The five-minute service monitor covers only MaineLAN’s own services.

### 4. Synchronet community hub

The BBS is open at [bbs.mainelan.net](https://bbs.mainelan.net/) and over SSH on port 1978. It runs on a Debian VM. [bbs/README.md](bbs/README.md) covers its setup.

Working in the trial:

- [x] Post on the web and reply over SSH.
- [x] Use the browser terminal from the home page.
- [x] Hold eight calls at once, and sign back in after a dropped call, including one dropped during a game.
- [x] Let guests read the boards. Refuse their posts, mail and games.
- [x] Set up Trade Wars 2 and fix its daily upkeep.
- [x] Serve the browser terminal from the BBS, so its pages load nothing from outside sites.
- [x] Keep the BBS and its DOS games from connecting to anything outside the VM.
- [x] Run a real DOS game. Barren Realms Elite starts, saves, turns away a second caller and recovers from a dropped call.
- [x] Replace Synchronet's Legend of the Red Dragon with LORD.ts, with The Grab Bag and Pickle's Magic Garden converted for it.
- [x] Add NetHack 5.0.1 and a Text Adventures section with Zork I, II and III. A dropped call saves a NetHack game.
- [x] Add BBS Golf and Usurper Reborn, each in a sandbox with no network. A dropped call keeps the round or the hero.
- [x] Send the sysop a message when Synchronet, a game or a program they need has a new version.
- [x] Draw the BBS screens for terminals with RIPscrip or sixel graphics.
- [x] Add BBS Drag Racing, updated for Linux from the [CattyWare](https://github.com/xbit44/cattyware) original.
- [x] Add the CattyWare DOS games BBS Backgammon, BBS Yahtzee, Xeno-Quest and Space Quest 2112.
- [x] Build and add CattyWare's BBS Poker, which is published only as Turbo Pascal source.
- [x] Add BBS Tournament Wordle and ANetPRISM.
- [ ] Once the BBS has regular players, decide whether ANetPRISM joins the A-Net network, which shares scores and chat with other boards. That sends players' names there and needs one more address opened for the BBS.
- [x] Add a MUDs section that connects callers to 12 worlds on other computers.
- [x] Add a MaineLAN Games section for the games written here, starting with a pre-release of Hahd Tellin.
- [x] Add Down East, a radio station of music from Maine and New England.
- [x] Recommend SyncTERM in the guide to calling the BBS, on every network.
- [ ] Wait for the new version of [Trade Wars 2002](https://www.eisonline.com/tw-dev/). The daily check says when the owner's plans change. The current one, Trade Wars Game Server 2.20b, is a Windows program with its own window, so it's ruled out. The last DOS version, 3.09, may work in the sandbox but needs a registration for the full game. [Registering the game server](https://wiki.classictw.com/index.php?title=Special:TWGSReg) for $15 or more includes a code for it. Keep any changes to the game out of this repository, since modified copies may not be shared.
- [x] Keep the BBS computer light, with no screen. Don't add games that need Wine or a window.
- [x] Add [SyncTERM Radio](https://github.com/RealDeuce/stradio), background music for callers with a SyncTERM from late December 2026 or newer.
- [ ] Register Barren Realms Elite or remove it by February 21, 2027.

Opening to the public:

- [x] Run each DOS game in a sandbox where it can reach only its own folder and the caller's node folder.
- [x] Restore a BBS backup to a clean VM built with `install.sh`, and restart it.
- [x] Give the web pages the MaineLAN look and wording.
- [x] Explain where public posts appear before members contribute.
- [x] Open the website over HTTPS and the terminal over SSH, and test both from outside.
- [x] Announce it on every edition and add it to the status page.

Later: RIP graphics, and legacy Telnet as a separate decision.

### 5. Gopher and other BBS services

- [x] Publish the public guides, bulletin and status on Gophernicus. Verify the menu in a native client and the local edition over NomadNet.

- [x] Decide between Gophernicus and [Synchronet Gopher](https://github.com/SynchronetBBS/sbbs/blob/master/exec/gopherservice.js). Gophernicus stays. Synchronet's service shows anyone who is on and who called lately, and has no setting to leave that out.
- [x] Open Gopher, news, FTP, active users and quote of the day on the BBS, and test them from outside.
- [x] Open Finger, Hotline, IRC and instant messages, and put IRC on the BBS's Chat menu.

### 6. I2P

- [x] Build a self-contained eepsite with local assets, relative links, and an I2P-only directory.
- [x] Launch the eepsite, test all six files from a fresh I2P profile and publish the Base32 address in the connection guide.
- [ ] Offer an optional address book subscription inside I2P once operators have approved listings.

### 7. Gemini

- [x] Build the text edition from the shared public guides and bulletin. Check navigation and formatting locally in Amfora.
- [x] Publish `gemini://gemini.mainelan.net/` with Agate and verify it from the LAN and the public Internet.

### 8. Shared publishing and maintenance

- [x] Publish shared artwork, the community bulletin, feeds and service checks.
- [x] Build the Web, I2P, Gemini, Gopher and NomadNet editions from one commit. Preserve each network’s directories.
- [x] Create and verify an encrypted service recovery archive.

- [x] Add Synchronet to the shared bulletin once the BBS is running.
- [x] Test that taking the BBS offline leaves the independent services usable.
- [x] Say on the site that people can reach the operator through the BBS. Publish no email address.
- [x] Keep accounts separate on each service. Many people will only use one.
- [ ] Forward messages between networks only as a separate decision, with the writers' consent.
- [x] Back up the BBS every night.
- [x] Practice restoring the BBS from a backup. Do it again after big changes.
- [ ] Keep a copy of the backups somewhere other than the Unraid server, once there is a place for it.
