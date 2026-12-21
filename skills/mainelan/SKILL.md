---
name: mainelan
description: Maintain MaineLAN’s public Hugo website, publish or roll back Unraid releases, and diagnose website, DNS or NomadNet status checks. For interactive NomadNet page changes use rns-apps.
---

# MaineLAN

On Brad’s development LXC the checkout is at `/mnt/user/users/Brad/Documents/GitHub/mainelan`. From the rns-apps checkout use `../mainelan`. Read AGENTS.md and docs/operations.md there. The private machine notes are in `~/mainelan-ops/deployment.md`. Keep credentials and host settings out of responses and commits.

- Content lives under website/content. The concepts directory holds earlier studies. Only committed website files enter a release.
- For a publishing request, check the diff and run the release tests. Record the active version with `./deploy.sh --list`, validate with `./deploy.sh --check`, then use `./deploy.sh`. Verify the public URL, redirects and /status/ from outside the LAN. On failure, inspect the active version before using the documented rollback.
- For stale status, check the mainelan-status user timer and service on the LXC. Distinguish an unavailable monitor from a failed page fetch. Keep checks limited to MaineLAN’s own pages.
- Public DNS follows the existing dynamic A record through mainelan-dns.timer. Check authoritative answers from outside the LAN. Inspect Unbound separately. A content release requires no DNS or proxy change.
