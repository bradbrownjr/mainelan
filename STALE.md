# Temporary code

## Cleanup after Synchronet v3.21e

- **What:** `drop_old_fixes()` in `bbs/configure.py`.
- **Why it still exists:** backups made before the move to v3.22a hold our own `mods/websocketservice.js`, which would replace the new version's.
- **Remove when:** no backup older than the v3.22a upgrade is kept.
- **Added:** 2026-12-24
