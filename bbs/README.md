# MaineLAN BBS

A Synchronet BBS in its own Debian 13 VM, open at [bbs.mainelan.net](https://bbs.mainelan.net/). [docs/sysop.md](../docs/sysop.md) covers looking after members and posts.

1. `install.sh` builds Synchronet and installs dosemu2 for DOS doors, then runs `secure.sh`. That installs the browser terminal ([fTelnet](https://github.com/rickparrish/fTelnet), AGPL-3.0, unmodified), the DOS sandbox and the VM's firewall.
2. `configure.py` applies the boards, sign-up questions, guest limits, service list and the screens in `screens/`. It needs the pages `pages.py` builds in a `pages` folder beside it. It lists the games in each section alphabetically. It keeps a `.stock` copy of each file it changes and can be run again.
3. `update.sh` sends the current screens, pages and web files to the BBS while it is running. Run it after changing a screen, a guide, a story or anything in `web/`.
4. `backup.sh` stops the BBS for a few seconds, then saves an encrypted copy beside the other MaineLAN recovery archives. `restore.sh` puts one on a new VM.
5. `upgrade.sh` moves the BBS to another version of Synchronet. See [Updating](#updating).

In a screen file, `{h}{w}` sets a color and `@NAME@` is filled in by Synchronet. The screens go in `/sbbs/mods/text`, which Synchronet reads before its own.

Callers with color and at least 80 columns see pictures as well. `art.py` adds them to the screens from the files in `art/`, where each letter is one pixel. Everyone else gets the screen without its picture. The pictures were made with an AI image tool, turned into 16-color pixels and edited by hand. Text between `@BAR:X@` and `@BAR@` is a choice the arrow keys can highlight, and X is its key.

Two kinds of terminal get drawings of the same scenes in place of the blocks. `ripscrip.py` draws them in RIPscrip, with a button for each menu choice, for terminals with RIP turned on. In SyncTERM that is a setting for each BBS in its list. `sixel.py` turns the same drawings into the sixel files in `art/sixel`, and `mods/picture.js` shows them. After changing a drawing, run `python3 bbs/sixel.py`, which needs Pillow. The drawings are original.

On about a hundred days a year, `mods/holiday.js` shows a screen after login: a picture, what the day is about and a short quote from Wikipedia. On other days it shows nothing. The days include Maine's commemorative days, from [Title 1, chapter 5](https://legislature.maine.gov/statutes/1/title1ch5sec0.html) of its laws. They're listed in `holidays.toml`, with their rules, quotes and picture credits. `holidays.py` works out the dates and lays out the screens. `python3 bbs/holidays.py 2027` prints a year. A week or month shows on its first day, or its next free day if something else is on. The Jewish holidays are worked out by arithmetic. Lunar New Year comes from the Hong Kong Observatory's tables, through 2046. Ramadan, both Eids, Diwali and Vesak come from calendars published only a few years ahead. `ops/bbs_watch.py` reads the calendar on the BBS and sends a reminder through ntfy once a month, starting 18 months before any day runs out of dates. A test also fails with a year to go.

Color terminals with 80 columns get the picture in blocks from `art/holidays/blocks`, including those with sixel. RIPscrip terminals get a finer one from `art/holidays/rip`. Others get only the words. `photo.py` made both from photos on Wikimedia Commons, and each one keeps the license named in `holidays.toml`. The three in `art/holidays/wide` began as drafts from an AI image tool.

**G** on the main menu opens the website's About page, bulletins and guides. `pages.py` builds them from `website/content`, and `mods/text_sec.js` shows them in place of Synchronet's text file section, with paging and search. What's new on the BBS is `whatsnew.md`. Add an entry there with each change callers would notice, newest first, and run `update.sh`.

`web/` holds the browser pages: a stylesheet, the header and footer, and the home page with the terminal. They go in Synchronet's override folders, so its own pages stay as they came. Synchronet's side column is off. The home page lists who is online and the last ten members to call.

Synchronet's own code stays as it came, except for one fix to Trade Wars 2. Everything else here is settings, content or files in its override folders, so an upgrade has nothing to redo. Offer code fixes to Synchronet instead of keeping them here.

Every caller reaches the BBS login prompt, where they enter a name, `New` or `Guest`. Guests can read the boards and see the lists of apps and games. Posting, chat, mail and starting an app or game need an account. `configure.py` adds that rule to every program, so run it with `--games` after adding one by hand.

Trade Wars 2, Minesweeper and HAM Test were added in the VM with `jsexec install-xtrn.js ../xtrn/NAME -auto`. `games.sh` adds LORD II, Thirstyville and Barren Realms Elite. Run it as root with the BBS stopped, run `configure.py`, then start the BBS.

Barren Realms Elite is a DOS game and comes from its author's site. It is shareware with a 60-day trial, installed December 23, 2026. By February 21, 2027 it has to be registered for $15 or removed. `docs/register.doc` in its folder explains how. Reset it once before anyone plays, which also erases its players:

```sh
sudo -u sbbs env HOME=/sbbs/ctrl TERM=xterm /usr/libexec/dosemu2/dosemu2.bin -q -t \
    -f/sbbs/ctrl/dosemu.conf -K/sbbs/xtrn/bre -E'BRE.EXE RESET'
```

Press Enter to confirm, then Escape to accept the rules. One caller can play at a time. A caller who quits keeps their turns, but one who hangs up loses the turns from that visit and can play them again.

`lordts.sh` installs [LORD.ts](https://github.com/talisto/LORD.ts), which replaces Synchronet's Legend of the Red Dragon. It has the original ANSI and RIP art and more places to visit, plus The Grab Bag and Pickle's Magic Garden from the `igm` folder in the sibling rns-lord repository. The game's clean mode is on. Copy that folder and `bbs/` to the VM, stop the BBS and run `bash lordts.sh /path/to/igm` as root, then `configure.py`. The program goes in `/opt/lordts`, which the BBS can't change and `backup.sh` skips. Its players are in `/sbbs/data/lordts`, which is backed up. Run it again to update the program or put it back.

`nethack.sh` builds [NetHack](https://www.nethack.org/) 5.0.1 from its source in about a minute. Copy `bbs/` to the VM, stop the BBS and run it as root. The program goes in `/opt/nethack`, which the BBS can't change and `backup.sh` skips. Games and scores are in `/sbbs/data/nethack`, which is backed up. Callers have one game each under their BBS name and can't reach a shell, debug mode or another caller's game. A dropped call saves the game, except in the tutorial, which NetHack never saves. Run it again to update, after checking NetHack's release notes for whether old saved games still open.

`golf.sh` installs [BBS Golf](https://github.com/xbit44/BBSGolf32) and `usurper.sh` installs [Usurper Reborn](https://github.com/binary-knight/usurper-reborn), both from their authors' releases. Copy `bbs/` to the VM, stop the BBS and run them as root. The programs go in `/opt/bbsgolf` and `/opt/usurper`, which the BBS can't change and `backup.sh` skips. Players are in `/sbbs/data`, which is backed up. Each game runs in its own bubblewrap sandbox with no network. A dropped call keeps every golf stroke. Eight callers can play Usurper Reborn at once, since each takes about 200 MB of memory. In that game the sysop sees `%` for its own console, whose update command doesn't work here. The first start creates its world, which takes about a minute. Later ones take about 15 seconds.

To update either one, change `TAG` and `SHA` in its script to the new release's and run `bbs/doors.sh install golf` or `usurper` from the development machine. It takes a backup first and stops the BBS while the script runs. GitHub shows the checksum beside each download. New versions can convert the saved games, so going back means restoring the backup.

`dragrace.sh` installs [BBS Drag Racing](https://www.bbswordle.com/bbsrace/), a freeware 2025 update of the 1993 CattyWare game. The program goes in `/opt/dragrace` and its racers are in `/sbbs/data/dragrace`. The author's site has no list of releases, so the daily check can't see a new version. If the installer's checksum fails, there is one.

`stradio.sh` installs [SyncTERM Radio](https://github.com/RealDeuce/stradio), which plays music in the background while callers use the BBS. It is under Apps & Games, in Applications. It needs a test version of SyncTERM 2.0 from late December 2026 or newer, and tells other callers so. The program and its four stations go in `/opt/stradio`, and each caller's choice is in `/sbbs/data/stradio`. The music is public domain or, for Silver Screen, by Tanner Helland under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Each station's credits are sent with it. The first time a caller picks a station, its tracks are sent to them, up to about 3 MB.

It also carries our own station, Down East, from `games/stradio/downeast`: "Simple Gifts", written at the Shaker village in Alfred, Maine, a march by R. B. Hall of Waterville, and two songs by George F. Root of Massachusetts. `simple_gifts.py` writes the first one. The others are public-domain editions from the [Mutopia Project](https://www.mutopiaproject.org/). To add a track, put the file there, list it in `station.txt` and `CREDITS.txt`, and install the radio again.

`wordle.sh` installs [BBS Tournament Wordle](https://bbswordle.com/), freeware from the developer who updated BBS Drag Racing. Everyone gets the same word each day, and the words differ from other boards'. The program goes in `/opt/wordle`. Words and scores are in `/sbbs/data/wordle`.

`anetprism.sh` installs [ANetPRISM](https://github.com/anetonline/ANetPRISM), a gem-matching adventure with a daily puzzle. It has graphics, mouse play and music in SyncTERM. The program goes in `/opt/anetprism` and players are in `/sbbs/data/anetprism`. It runs with no network, so its shared scores and chat with other boards are off.

`cattyware.sh` installs five DOS games from the early 1990s by [CattyWare](https://github.com/xbit44/cattyware): BBS Backgammon, BBS Poker, BBS Yahtzee, Xeno-Quest and Space Quest 2112. They come with registration codes made out to "freeware", "32-BIT BBS" and the author's own Virtual Reality BBS, which the games show on their title screens. One caller at a time can play each one. Players are in the games' own folders in `/sbbs/xtrn`, and installing again keeps them. The first install creates a new universe for Space Quest 2112, which takes about 40 seconds. Its planets are restocked once a day, before the first game.

Poker is published only as Turbo Pascal source, so the script builds it with [Free Pascal](https://www.freepascal.org/)'s DOS compiler, a 168 MB download it deletes afterward. A few small edits let it compile, make it read names and scores correctly, and take another BBS's name off the goodbye line. The instructions page is ours, since the original wasn't published.

Install or update any of these with `bbs/doors.sh install` and `dragrace`, `stradio`, `wordle`, `anetprism` or `cattyware`.

The MaineLAN Games section holds the games written for this BBS, and its header says they're pre-release and get reset. `OURS` in `configure.py` lists them. The first is Hahd Tellin, from the hahd-tellin repository beside this one. `bbs/doors.sh install tellin` sends what is committed there on `main`, and running it again updates the game. The program goes in `/opt/tellin`, with the commit it came from in `version`. Its world is in `/sbbs/data/tellin`. To start the game over, stop the BBS and delete `world.db` there. The second is Can't Get Theya, from the cant-get-theya repository. `bbs/doors.sh install theya` sends its `main` branch to `/opt/theya` and `/sbbs/data/theya`. To add another game, list it in `ours.sh`, `doors.sh`, `restore.sh` and `OURS`, and copy `tellin.sh`.

The MUDs section connects callers to text worlds on other computers by Telnet, through Synchronet's own `telgate.js`. `MUDS` in `configure.py` lists them. A new one may also need its port opened in `secure.sh`, and `tests/test_bbs.py` checks that the two agree. Run `secure.sh` as root, then `configure.py --games` and restart the BBS. Leave out worlds with adult themes.

`adventures.sh` installs Zork I, II and III, which Microsoft released under the MIT License, in their own Text Adventures section. Run it as root with the BBS stopped, then `configure.py`. Callers type `SAVE` before they leave. To add another game, put its story file (`.z3`, `.z5` or `.z8`) in `/sbbs/data/adventures/stories` and run `configure.py` again. The file name becomes the title: `my_story.z5` is listed as My Story. Keep story files without a free license out of this repository.

After installing Trade Wars 2, run `configure.py` again, which fixes two faults in its daily upkeep. Then start the BBS and create the game's universe: in `/sbbs/xtrn/tw2`, run `jsexec twint500.js` as the sbbs user, press Escape and choose Yes to reset the game.

The BBS can reach other boards on the Internet by FTP, IRC, Finger, active users and instant messages, and the MUDs in the Apps & Games menu. It can't reach the home network, websites or mail servers. DOS games can't connect to anything. The rest of the VM can reach the Internet for updates, and only DNS on private networks. `secure.sh` sets these rules.

DOS games also run inside `dosjail.sh`, a [bubblewrap](https://github.com/containers/bubblewrap) sandbox. Each game sees its own folder and the caller's node folder. The drives for Synchronet's settings, user data and programs are empty, and there is no network. `secure.sh` installs it in `/opt/mainelan`, where the BBS can't change it.

The website is behind an HTTPS proxy, which must send the PROXY protocol header (version 2) to port 80 and pass `/terminal` to port 1123. The BBS drops web connections without that header. Ten wrong passwords block that caller's address for an hour, on the web, the browser terminal and SSH. Blocked addresses are in `/sbbs/text/ip.can`.

The Apps & Games page only lists them. Synchronet's own page logs in by writing the member's password into the page.

The system password in `ctrl/main.ini` also locks the SSH and TLS keys. To change it, stop the BBS and use Synchronet's own setup program, `sudo -u sbbs env SBBSCTRL=/sbbs/ctrl /sbbs/exec/scfg`, which locks the keys again with the new password. Callers see no warning, because the SSH key itself stays the same. Don't edit the password in `main.ini` by hand: the keys won't open, and SSH stays off.

Before stopping or restarting the BBS, run `ssh "$BBS_HOST" 'sudo bash -s' < bbs/idle.sh`. It says who is on, or that the last caller's games may not be saved yet. The backup runs it by itself and won't stop the BBS under a caller.

Twenty-four callers can be on at once, and an idle caller is disconnected after an hour. `LINES` in `configure.py` sets the number.

SSH, the website and the browser terminal are on. Callers use `ssh -p 1978 bbs.mainelan.net`, which the firewall forwards to port 2222. Telnet (port 23) is for the browser terminal and old computers on the home network, and the firewall doesn't forward it. Rlogin is off, and no outside message network is connected.

These also run, and the firewall forwards them:

| Service | Port |
|---|---|
| Gopher | 7070 |
| News | 119, and 563 with TLS |
| FTP | 21, and 30000 to 30019 for transfers |
| IRC | 6667, and 6697 with TLS |
| Hotline | 5500, and 5501 for transfers |
| Finger and active users | 79 and 11. Port 11 also over UDP |
| Instant messages | 18 |
| Quote of the day | 17 |

**R** on the Chat menu joins `#MaineLAN` on the same IRC server that outside callers use. The group chat on **J** and Hotline's chat are separate. Internet mail and FidoNet are off.

## Files

**T** on the main menu opens Files to share. Downloads are free, for guests too, and also work from the web page and by FTP. `FILES` in `configure.py` lists the categories. After adding one, run `configure.py --games` with the BBS stopped, then put its files in `/sbbs/data/dirs/` and the category's name in small letters. `jsexec addfiles.js CODE` lists them.

Members share files with **U**. `mods/share.js` puts each one in a waiting folder that only the sysop can open. A file can be up to 100 MB, and 50 can wait at once. Guests can't upload, and nobody can by FTP. ntfy says when one is waiting, and [the sysop guide](../docs/sysop.md) says how to approve it. Approved files go in From Members. The backup includes both folders.

`ops/bbs_files.py` keeps the BBS Software category current. Every Sunday it looks for:

- the newest SyncTERM builds that [syncterm.bbsdev.net](https://syncterm.bbsdev.net/) links to, and their source
- the newest Synchronet release, for Windows and Linux
- the Synchronet source this BBS runs, which changes after an upgrade

It checks each file before replacing the old one and tells you through ntfy. SyncTERM and Synchronet publish no checksums for most of these, so it checks that the whole archive arrived and opens. The signed Mac version does have a checksum. Run it now with `./ops/bbs_files.sh`. The backup leaves these files out, so run that after a restore too.

## Updating

`ops/bbs_watch.py` looks for new versions once a day and sends them to ntfy, with a list of what changed in Synchronet. It reads what is installed from the `release` files the scripts leave in `/opt`, so a new game is watched once its script writes one. `bbs/doors.sh versions` makes the same check at any time. Nothing updates by itself except Debian's own packages.

`COMMIT` in `install.sh` names the version, taken from Synchronet's [daily Linux builds](https://github.com/SynchronetBBS/sbbs/tree/dailybuild_linux-x64). Read [what's new](https://github.com/SynchronetBBS/sbbs/blob/master/docs/v322_new.md) and try a new version on a copy of the BBS first. Then change `COMMIT`, copy `bbs/` to the VM with its `pages` folder and run these there as root:

```sh
bash bbs/upgrade.sh build    # callers can stay on
bash bbs/upgrade.sh switch   # stops the BBS briefly, once nobody is on
```

Take a backup before `switch`. If something is wrong afterward, `bash bbs/upgrade.sh back` returns to the version before, but loses anything callers did since. `/sbbs-before` holds that one version. The next `switch` replaces it once the BBS is running.

After each upgrade, go through `synchronet-concerns.md` in the private operations notes. Mark what the new version fixed, and add any new flaw or data leak found in it. `configure.py` stops if a settings file has changed in a way it doesn't expect.

## Restore

The backup holds the settings, members, messages, files and games in progress. It leaves out the programs, which `install.sh` and the game scripts build again.

1. Make a Debian 13 VM with a sudo user for you and a user named `sbbs`. Turn the old VM off if the new one takes over its address.
2. Copy `bbs/` to it and run `sudo bash bbs/install.sh`. It compiles Synchronet, which takes about 20 minutes.
3. From here, run `bbs/restore.sh bradb@new-vm bbs-DATE.tar.gz.age`. It needs the recovery key and the rns-lord, hahd-tellin and cant-get-theya repositories beside this one.
4. Set `BBS_HOST` to the new VM in `~/.config/mainelan/config` and run `bbs/update.sh`.

The last practice restore was on December 26, 2026, on a private copy inside the BBS VM. The members, posts and games in progress came back, the game programs were rebuilt in about three minutes, and the games tried all opened. It used the Synchronet already compiled there, so step 2 wasn't tested. Hahd Tellin came later. On December 28 it was practiced on that game's test BBS with the same backup steps: the members could log in, and the game went on where it had stopped. The live backup opened with the recovery key and has the game's folder in it. `restore.sh` itself hasn't been run since the game was added. A script that puts a new game in `/opt` also needs a line in `restore.sh`, and `tests/test_backup.py` fails without it.
