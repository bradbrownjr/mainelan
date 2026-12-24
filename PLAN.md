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
- [ ] Adapt the Lakeside Maine pine, house, and water mark for ASCII, ANSI, RIP, and Micron.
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

The BBS is open at [bbs.mainelan.net](https://bbs.mainelan.net/) and over SSH on port 1978. It runs on a Debian VM and hasn't been announced yet. [bbs/README.md](bbs/README.md) covers its setup.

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
- [ ] Register Barren Realms Elite or remove it by February 21, 2027.

Opening to the public:

- [x] Run each DOS game in a sandbox where it can reach only its own folder and the caller's node folder.
- [x] Restore a BBS backup to a clean VM built with `install.sh`, and restart it.
- [x] Give the web pages the MaineLAN look and wording.
- [x] Explain where public posts appear before members contribute.
- [x] Open the website over HTTPS and the terminal over SSH, and test both from outside.
- [ ] Announce it on the website and add it to the status page.

Later: RIP graphics, and legacy Telnet as a separate decision.

### 5. Gopher and other BBS services

- [x] Publish the public guides, bulletin and status on Gophernicus. Verify the menu in a native client and the local edition over NomadNet.

- [ ] Test [Synchronet Gopher](https://github.com/SynchronetBBS/sbbs/blob/master/exec/gopherservice.js) alongside Gophernicus on a separate test port. Try welcome text, guides, bulletins, public messages, and downloads in a Gopher client and the rns-apps browser.
- [ ] Check direct requests as well as menu links. Exclude caller history, live user lists, private boards, and unnecessary system details from guest access.
- [ ] Prefer Synchronet if it covers the menu and privacy requirements with maintainable changes. Keep Gophernicus if a curated document hierarchy needs it. Save the existing menu and verify rollback before moving port 70.
- [ ] Evaluate [NNTP, IRC, and Hotline](https://github.com/SynchronetBBS/sbbs/blob/master/ctrl/services.ini) individually. Verify reading, posting, and file permissions with real clients before enabling each service publicly.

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

- [ ] Add Synchronet to the shared bulletin once the BBS is running.
- [x] Test that taking the BBS offline leaves the independent services usable.
- [ ] Add the BBS as a way to reach the operator once it opens. Publish no email address.
- [ ] Treat cross-network message forwarding and account linking as separate future decisions requiring explicit participant consent.
