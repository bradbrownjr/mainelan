# Temporary code

## Local patches to Synchronet

- **What:** `local_fixes()` in `bbs/configure.py` and the patches in `bbs/local/`, which Git leaves out.
- **Why it still exists:** Synchronet doesn't have these changes yet.
- **Remove when:** each change is in the version named in `bbs/install.sh`. Delete its patch, and the function with the last one.
- **Added:** 2026-12-24

## Cleanup after Synchronet v3.21e

- **What:** `drop_old_fixes()` in `bbs/configure.py`.
- **Why it still exists:** backups made before the move to v3.22a hold our own `mods/websocketservice.js`, which would replace the new version's.
- **Remove when:** no backup older than the v3.22a upgrade is kept.
- **Added:** 2026-12-24
