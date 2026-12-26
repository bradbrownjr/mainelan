# Working on MaineLAN

Read README.md, PLAN.md and docs/operations.md. This repository holds the public Hugo site. The interactive NomadNet apps live in the sibling rns-apps repository.

- Keep the Lakeside Maine design responsive. Use credited public-domain Maine art or photos, local assets, and readable HTML without scripts. Keep guides usable on slow connections. The BBS block-art screens may use AI-made pictures drawn to match the theme. Sixel and RIPscrip versions use real public-domain art of a similar scene, or simple drawings that match.
- Publish directions to MaineLAN’s own services. Keep third-party destination directories, activity and identities inside their respective networks. No visitor monitoring, raw check output, private endpoints or credentials in the public site or repository.
- Keep planned services visibly labeled until verified. Preserve the site’s independence from Synchronet and the gateway.
- Test the Hugo build, check small and large viewports, run the release tests and inspect staged files. Commit only task-related work. The deployment script builds committed website files.
- Leave Synchronet's code vanilla, apart from the Trade Wars 2 upkeep fix in `bbs/configure.py`. Use its settings and override folders, and offer code fixes upstream. At each BBS upgrade, review the private `~/mainelan-ops/synchronet-concerns.md` and keep unfixed flaws out of this repository.
- For an authorized release use the operations guide. Website changes do not require firewall, DNS or mail changes. Keep private operations notes outside Git.
- Follow the plain-wording guide (`~/.claude/commands/plain-wording.md`) for anything a visitor reads. Say the fact once and stop. Keep the home page friendly and general, and save network terms for the guides. `tests/test_wording.py` fails on banned words.
- The operator is named as Brad Brown Jr., KC1JMH. Publish no email address on any edition. Contact goes through the community.
- One Markdown page feeds five networks. Avoid “here” and “this website” in shared guides.
- Mark a PLAN.md item done only after it is live and checked.
