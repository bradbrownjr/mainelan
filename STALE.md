# Stale code: deferred cleanup

Intentional technical debt and leftovers kept on purpose, each with a condition
for removing it.

## Leftover test files in /tmp

**What:** on the development machine only, nothing in this repo:

- `/tmp/claude-1000/s/037766576953/scratchpad/`: `fpc`, `usurper`, `vt` and `rip`, builds and tests
  for BBS doors, about 12,000 files.
- `/tmp/claude-1000/s/838863620187/scratchpad/`: `new`, `nh`, `art`, `py` and `v`, BBS test copies
  and Python environments, about 8,000 files.
- `/tmp/claude-1000/s/254013905837/scratchpad/lordts`: a copy of the public LORD.ts source,
  about 600 files.

**Why it still exists:** left by earlier work sessions and found on 2026-12-30, after
`/tmp` ran out of room for more files. Nobody has checked the contents in full.

**Unsaved changes:** `new` is a copy of the Synchronet source with 10 changed or added
files: the web forum, mail and user list pages, `text/ip.can` and `webv4/root/ftelnet`.
Compare them with `bbs/` here and with the BBS itself before deleting that folder.
**Do this first:** the folder dates from 2026-12-24, so the 10-day cleanup could start
deleting it around 2027-01-03. Nobody has checked whether these changes are saved
anywhere else.

**Before removing:** follow "Housekeeping" in the global `CLAUDE.md`. Look inside
each folder for unsaved work and anything worth keeping, check that no program or
open session uses it, and ask Brad about anything unclear.

**Remove when:** now, once those checks pass. Delete this entry when none of the paths
above exist. The system also deletes `/tmp` files that go unused for 10 days, so some
may already be gone.

**Added:** 2026-12-30.
