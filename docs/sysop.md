# Looking after the BBS

**Look after the BBS** in the `./publish.py` menu does everything on this page except backups, and lets you pick from lists. The commands below do the same from the MaineLAN checkout on the development machine. Callers can stay on the BBS.

## Hear about it

The BBS is checked every five minutes. The MaineLAN channel on ntfy gets:

- how many new members and posts there are, without names or text
- an urgent message when the BBS, SSH, the web pages or the browser terminal is down for two checks in a row, and another when it's back
- what changed in Synchronet, once a day when anything did. It lists the changes for parts we use and counts the rest
- new versions of the games and the programs they need, at most once a day. BBS Golf, Usurper Reborn, SyncTERM Radio, ANetPRISM, BBS Tournament Wordle, NetHack and Node.js are mentioned once for each release. LORD.ts, fTelnet and dosemu2 change more often, so they are mentioned at most once a month. BBS Drag Racing and the CattyWare games aren't checked. The first has no list of releases, and the others are from the 1990s. [bbs/README.md](../bbs/README.md#updating) covers updating
- a change to the plans for the new Trade Wars 2002, checked once a day

## See who and what is new

```sh
bbs/sysop.sh members
bbs/sysop.sh posts
```

`posts` shows the last 30, with the board and number that `delete-post` needs. To read them, use the website or call in.

## Remove a post or a member

```sh
bbs/sysop.sh delete-post retro 12
bbs/sysop.sh delete-member "Their Name" --posts
```

With `--posts`, everything they posted goes too, along with the private mail they sent. Without it, only the account goes. Neither can be undone except from a backup. A removed member can sign up again.

## Files members share

```sh
bbs/sysop.sh uploads
bbs/sysop.sh fetch radio.zip ~/Downloads
bbs/sysop.sh approve radio.zip
bbs/sysop.sh reject radio.zip
```

Members press **U** under Files. Nobody else can see a file until you approve it, which puts it in From Members with the member's name on it. `uploads` lists what is waiting, with a link that shows whether VirusTotal has seen the same file. A new file won't be there, which doesn't mean it's safe. `fetch` copies one to this computer to look at. `reject` deletes it for good, and the member isn't told.

## Stop new sign-ups

```sh
bbs/sysop.sh signups off
bbs/sysop.sh signups on
```

Members can still log in. The change takes effect once nobody is on.

## Blocked addresses

Ten wrong passwords block an address for an hour.

```sh
bbs/sysop.sh blocked
bbs/sysop.sh unblock 192.0.2.10
```

## Backups

```sh
bbs/backup.sh
```

This runs by itself every night at 4:30 a.m. Eastern, and `doors.sh` runs it before each install. If the BBS is in use it tries again every 20 minutes until about 8:30, then alerts you if it still can't. It stops the BBS for a few seconds and saves an encrypted copy. The newest 14 are kept, plus the newest from each of the last 14 days that have one. They are all on the Unraid server's array, on a different disk from the BBS, with no copy elsewhere yet. [bbs/README.md](../bbs/README.md) covers restoring one, updating Synchronet and everything else.
