#!/usr/bin/env python3
"""Menu for updating MaineLAN. Server names come from ~/.config/mainelan/config."""
from datetime import date
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
CONTENT = ROOT / "website/content"
CONFIG = Path.home() / ".config/mainelan/config"
# Publishing commits changes in these folders. Changes to code are left for a separate commit.
OURS = ("website/content/", "website/static/", "identity/", "bbs/screens/")


class Stop(Exception):
    """Something to tell the operator. Nothing more is done."""


def settings():
    if not CONFIG.exists():
        raise Stop(f"Copy ops/config.example to {CONFIG} and fill in your servers.")
    lines = (line.strip() for line in CONFIG.read_text().splitlines())
    pairs = (line.split("=", 1) for line in lines if line and not line.startswith("#"))
    found = {key: "".join(shlex.split(value)) for key, value in pairs}
    if not found.get("MAINELAN_HOST"):
        raise Stop(f"Set MAINELAN_HOST in {CONFIG}")
    return found


def run(*command, cwd=ROOT, **extra):
    return subprocess.run(command, cwd=cwd, env={**os.environ, **extra}).returncode == 0


def output(*command, cwd=ROOT):
    return subprocess.run(command, cwd=cwd, check=True, capture_output=True, text=True).stdout


def confirm(question):
    return input(f"{question} [y/N] ").strip().lower() in ("y", "yes")


def editor(path):
    subprocess.run([*shlex.split(os.environ.get("EDITOR") or "nano"), str(path)], check=True)


def choose(title, names):
    print(f"\n{title}\n")
    for number, name in enumerate(names, 1):
        print(f"  {number:2}  {name}")
    answer = input("\nNumber, or Enter to go back: ").strip()
    return int(answer) - 1 if answer.isdigit() and 0 < int(answer) <= len(names) else None


def changed(folder=ROOT):
    """Paths Git sees as changed or new."""
    rows = output("git", "status", "--porcelain", "-z", "--no-renames", "--untracked-files=all", cwd=folder)
    return [row[3:] for row in rows.split("\0") if row]


def tests(folder=ROOT):
    print("\nRunning the tests...")
    result = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"], cwd=folder,
                            capture_output=True, text=True)
    if result.returncode:
        raise Stop(result.stderr[-3000:] + "\nThe tests found a problem, so nothing was published.")
    print("Tests passed.")


def in_step(folder=ROOT):
    """Refuse to publish from a side branch or an out-of-date copy."""
    if output("git", "branch", "--show-current", cwd=folder).strip() != "main":
        raise Stop(f"{folder.name} is not on the main branch.")
    if not run("git", "fetch", "-q", "origin", "main", cwd=folder):
        raise Stop("Couldn't reach GitHub.")
    if output("git", "rev-list", "HEAD..origin/main", cwd=folder).strip():
        raise Stop(f"GitHub has newer work. In {folder.name}, run git pull and try again.")


def active():
    first = output("./deploy.sh", "--list").splitlines()[0]
    found = re.search(r"/([0-9a-f]{40})/public$", first)
    return found[1] if found else ""


def new_story():
    title = input("\nTitle: ").strip()
    summary = input("One sentence about it: ").strip()
    if not title or not summary:
        raise Stop("A story needs a title and a sentence about it.")
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower().replace("'", "").replace("’", "")).strip("-")
    path = CONTENT / "bulletins" / f"{slug}.md"
    if not slug or path.exists():
        raise Stop("Pick a different title. That one is already used or has no letters.")
    path.write_text(f"---\ntitle: {json.dumps(title, ensure_ascii=False)}\ndate: {date.today()}\n"
                    f"description: {json.dumps(summary, ensure_ascii=False)}\n---\n"
                    "Write the story here.\n\nBrad, KC1JMH\n", encoding="utf-8")
    editor(path)
    if "Write the story here." in path.read_text(encoding="utf-8"):
        path.unlink()
        print("No story was written, so the file was removed.")
    else:
        print(f"Saved {path.relative_to(ROOT)}. Choose Publish when you're ready.")


def edit_page():
    pages = sorted(CONTENT.rglob("*.md")) + sorted((ROOT / "bbs/screens").rglob("*.txt"))
    picked = choose("Which page?", [str(p.relative_to(ROOT)) for p in pages])
    if picked is not None:
        editor(pages[picked])


def waiting():
    files = changed()
    print("\nNot committed yet:\n  " + "\n  ".join(files) if files else "\nEverything is committed.")
    live, head = active(), output("git", "rev-parse", "HEAD").strip()
    if live == head:
        print("The live release is the latest commit.")
    else:
        print(f"\nCommitted since the live release ({live[:7] or 'unknown'}):")
        run("git", "--no-pager", "log", "--oneline", *([f"{live}..HEAD"] if live else ["-5"]))


def publish():
    config = settings()
    in_step()
    files = changed()
    other = [f for f in files if not f.startswith(OURS)]
    if other:
        raise Stop("Commit or put away these changes first. They aren't pages or screens:\n  " + "\n  ".join(other))
    tests()
    if files:
        run("git", "add", "--intent-to-add", "--", *files)
        run("git", "--no-pager", "diff", "--stat")
        if confirm("Show the full changes?"):
            run("git", "--no-pager", "diff")
        message = input("\nDescribe the change in a few words, or press Enter to stop: ").strip()
        if not message:
            run("git", "reset", "-q")
            raise Stop("Nothing was published. Your edits are still here.")
        if not (run("git", "add", "--", *files) and run("git", "commit", "-q", "-m", message)):
            raise Stop("Git couldn't save the change.")
    elif not confirm("There are no new edits. Publish the latest commit?"):
        return
    if not run("git", "push", "-q", "origin", "main"):
        raise Stop("The push to GitHub failed, so nothing was published.")
    problems = []
    if active() == output("git", "rev-parse", "HEAD").strip():
        print("\nThe website and text services already have this version.")
    else:
        print("\nPublishing the website, I2P, Gopher, Gemini and the gateway's bulletins...")
        if not run("./deploy.sh", "--all"):
            if active() != output("git", "rev-parse", "HEAD").strip():
                raise Stop("Publishing failed. The previous version is still live, and the BBS wasn't changed.")
            problems.append("The new version is live, but some pages couldn't be checked. See the list above.")
    if config.get("BBS_HOST"):
        print("\nUpdating the BBS...")
        if not run("bbs/update.sh"):
            problems.append("The BBS wasn't updated. Start its VM on Unraid, then publish again.")
    print("\n" + ("\n".join(problems) or "Done. Everything is live."))


def gateway():
    config = settings()
    folder = Path(config.get("RNS_APPS_DIR") or ROOT.parent / "rns-apps").resolve()
    if not (folder / "deploy.sh").is_file():
        raise Stop(f"Set RNS_APPS_DIR in {CONFIG}. There is no copy of rns-apps in {folder}")
    in_step(folder)
    sent = ("pages/", "lib/", "tools/", "data/", "docker/", "apps.json", "feeds.json", "deploy.sh", "tests/")
    files = [f for f in changed(folder) if f.startswith(sent)]
    if files:
        raise Stop(f"Commit these in {folder} first:\n  " + "\n  ".join(files))
    run("git", "--no-pager", "log", "--oneline", "-3", cwd=folder)
    if not confirm("Publish the gateway's pages as of the newest commit above?"):
        return
    tests(folder)
    if not run("git", "push", "-q", "origin", "main", cwd=folder):
        raise Stop("The push to GitHub failed, so nothing was published.")
    host = config.get("RNS_APPS_HOST") or config["MAINELAN_HOST"]
    if not run("./deploy.sh", cwd=folder, RNS_APPS_HOST=host):
        raise Stop("The gateway update failed. Check the gateway, then run this again.")
    print("The gateway's pages are live.")


def add_listing():
    from ops.directories import add, nomadnet
    kinds = ["i2p", "gopher", "gemini", "nomadnet"]
    picked = choose("Add a listing to which directory?", ["I2P", "Gopher", "Gemini", "NomadNet"])
    if picked is None:
        return
    config, kind = settings(), kinds[picked]
    host = config["MAINELAN_HOST"]
    example = ("example.i2p", "gopher://gopher.example.org/", "gemini://example.org/",
               "the 32-character node address")[picked]
    print("\nAsk the site's operator before you list it.")
    name = input("Name: ").strip()
    address = input(f"Address, such as {example}: ").strip()
    about = input("A few words about it: ").strip()
    if kind != "nomadnet":
        add(kind, host, name, address, about, confirm)
        return
    host = config.get("RNS_APPS_HOST") or host
    groups = nomadnet(host, action="categories")
    print("\n" + "\n".join(f"  {number:2}  {title}" for number, title in groups))
    chosen = [int(n) for n in re.findall(r"\d+", input("\nUp to three category numbers: "))]
    titles = [title for number, title in groups if number in chosen]
    print(f"\n{name}\n{address}\n{about}\nListed in: {', '.join(titles)}")
    if confirm("Add this to NODES on the gateway?"):
        done, note = nomadnet(host, action="add", name=name, address=address, about=about, categories=chosen)
        print("The listing is live." if done else note)


def directory():
    from ops.directories import edit
    kinds = ["i2p", "gopher", "gemini"]
    picked = choose("Edit which directory?", ["I2P", "Gopher", "Gemini", "NomadNet"])
    if picked == 3:
        print("\nTo change or remove a NomadNet listing, visit the gateway and open NODES with your sysop identity.")
    elif picked is not None:
        edit(kinds[picked], settings()["MAINELAN_HOST"], editor, confirm)


def visit():
    sys.path.insert(0, str(ROOT / "ops"))  # monitor.py is also run on its own, from another folder.
    from monitor import NODE
    config = settings()
    places = [("Gopher", ["lynx", "gopher://gopher.mainelan.net/"], {}),
              ("Gemini", ["amfora", "gemini://gemini.mainelan.net/"], {}),
              ("NomadNet", ["nomadnet"], {})]
    if config.get("MAINELAN_I2P_PROXY") and config.get("MAINELAN_EEPSITE"):
        places.append(("I2P", ["lynx", f"http://{config['MAINELAN_EEPSITE']}/"],
                       {"http_proxy": config["MAINELAN_I2P_PROXY"], "no_proxy": ""}))
    if config.get("BBS_HOST"):
        places.append(("BBS", ["ssh", "-p", "2222", config["BBS_HOST"].rpartition("@")[2]], {}))
    picked = choose("Visit which network?", [name for name, _, _ in places])
    if picked is None:
        return
    name, command, extra = places[picked]
    if not shutil.which(command[0]):
        raise Stop(f"{command[0]} isn't installed. Run ./setup.sh to add it.")
    if name == "NomadNet":
        print(f"\nIn NomadNet, open Network, press Tab, then Ctrl+U, and paste this address:\n\n"
              f"{NODE}:/page/index.mu\n\nPress Ctrl+Q to come back here.")
        input("Press Enter to open it.")
    run(*command, **extra)


def back_up():
    config = settings()
    print("\nThis saves encrypted copies of the services, this computer's settings and the BBS on Unraid.\n"
          "The BBS stops for a few seconds while it is copied.")
    if not confirm("Back everything up?"):
        return
    jobs = [("services", ["ops/backup.sh"]),
            ("computer", [sys.executable, "ops/computer.py", "backup", config["MAINELAN_HOST"]])]
    if config.get("BBS_HOST"):
        jobs.append(("BBS", ["bbs/backup.sh"]))
    failed = [name for name, command in jobs if not run(*command)]
    print(f"\nNot backed up: {', '.join(failed)}" if failed else "\nEverything is backed up.")


def bbs_settings():
    host = settings().get("BBS_HOST")
    if not host:
        raise Stop(f"Set BBS_HOST in {CONFIG}")
    print("\nThis opens SCFG, Synchronet's own setup program. Esc backs out, and it asks before saving.\n"
          "Upgrades put back the settings listed in bbs/configure.py, so change those there too.")
    input("Press Enter to open it.")
    if not run("ssh", "-t", host, "cd / && sudo -u sbbs env TERM=xterm-256color /sbbs/exec/scfg /sbbs/ctrl"):
        raise Stop("SCFG didn't open or closed early. Check that the BBS's VM is running.")


def sysop(*arguments):
    """Run a job from bbs/sysop.sh. It says what it did or what went wrong."""
    print()
    return run("bbs/sysop.sh", *arguments)


def sysop_rows(job, pattern):
    """A list from bbs/sysop.sh, as (line, what the pattern finds in it). Lines without a match belong to the one above."""
    result = subprocess.run(["bbs/sysop.sh", job], cwd=ROOT, capture_output=True, text=True)
    if result.returncode:
        raise Stop((result.stdout + result.stderr).strip() or "The BBS didn't answer.")
    return [(line, found) for line in result.stdout.splitlines() if (found := re.match(pattern, line))]


def shared_files():
    """Look at the files members have shared, one at a time."""
    while True:
        rows = sysop_rows("uploads", r"(\S.*?)  \d+ bytes  from ")
        if not rows:
            print("\nNo shared files are waiting.")
            return
        sysop("uploads")
        picked = choose("Which file?", [line for line, _ in rows])
        if picked is None:
            return
        name = rows[picked][1][1]
        action = choose(name, ["Copy it here to look at", "Approve it, so everyone can take it", "Reject and delete it"])
        if action == 0:
            folder = Path.home() / "Downloads"
            sysop("fetch", name, str(folder if folder.is_dir() else Path.home()))
        elif action == 1 and confirm(f"Put {name} in From Members?"):
            sysop("approve", name)
        elif action == 2 and confirm(f"Delete {name} for good? The member isn't told."):
            sysop("reject", name)


def delete_member():
    rows = sysop_rows("members", r"(\S.*?) +joined ")
    picked = choose("Delete which member?", [line for line, _ in rows])
    if picked is None:
        return
    name = rows[picked][1][1]
    posts = confirm(f"Also delete everything {name} posted, and the private mail they sent?")
    if confirm(f"Delete {name}{', with their posts and mail' if posts else ''}? Only a backup can bring this back."):
        sysop("delete-member", name, *(["--posts"] if posts else []))


def delete_post():
    rows = sysop_rows("posts", r"(\S+) +(\d+)  ")
    if not rows:
        print("\nThere are no posts.")
        return
    picked = choose("Delete which post? These are the last 30.", [line for line, _ in rows])
    if picked is not None and confirm("Delete this post? Only a backup can bring it back."):
        sysop("delete-post", *rows[picked][1].groups())


def sign_ups():
    picked = choose("New sign-ups", ["Let new people join", "Stop new people joining"])
    if picked is not None:
        sysop("signups", ("on", "off")[picked])


def unblock():
    rows = sysop_rows("blocked", r"([0-9a-fA-F.:]*[.:][0-9a-fA-F.:]*)(?:\s|$)")
    if not rows:
        print("\nNobody is blocked.")
        return
    picked = choose("Unblock which address?", [line.expandtabs(4) for line, _ in rows])
    if picked is not None:
        sysop("unblock", rows[picked][1][1])


BBS_MENU = [("Look at files members have shared", shared_files), ("See the members", lambda: sysop("members")),
            ("See the last 30 posts", lambda: sysop("posts")), ("Delete a post", delete_post),
            ("Delete a member", delete_member), ("Turn new sign-ups on or off", sign_ups),
            ("Unblock an address", unblock), ("Change BBS settings", bbs_settings)]


def look_after_bbs():
    if not settings().get("BBS_HOST"):
        raise Stop(f"Set BBS_HOST in {CONFIG}")
    menu("Look after the BBS", BBS_MENU)


def show_key():
    path = CONFIG.with_name("recovery.agekey")
    if not path.exists():
        raise Stop(f"There is no recovery key at {path}")
    print("\nThis key opens every MaineLAN backup. Save it as a secure note in your password manager.\n"
          "Make sure nobody can see your screen and that it isn't being recorded.")
    if not sys.stdout.isatty() or not confirm("Show the key?"):
        return
    secret = next(line for line in path.read_text().splitlines() if line.startswith("AGE-SECRET-KEY-"))
    try:
        input(f"\n{secret}\n\nCopy the whole line, then press Enter to clear the screen.")
    finally:
        print("\033[H\033[2J\033[3J", end="", flush=True)


def verify():
    if not run("./deploy.sh", "--verify"):
        print("\nIf only the eepsite pages failed, I2P may be slow. Wait a few minutes and try again.")


def undo():
    live = active()
    if not live:
        raise Stop("Couldn't tell which release is live.")
    run("git", "--no-pager", "log", "-1", "--format=%nLive now: %h %s (%ad)", "--date=short", live)
    print("This puts back the version before it on the website, I2P, Gopher, Gemini and the gateway's bulletins.\n"
          "It doesn't change the BBS or your files, so fix the page before you publish again.")
    if confirm("Undo this release?"):
        if not run("./deploy.sh", "--undo-all", live):
            raise Stop("The undo didn't finish. See Roll back in docs/operations.md.")
        print("The previous version is live.")


MENU = [("Write a new story", new_story), ("Edit a page or BBS screen", edit_page),
        ("Publish everything", publish), ("Add a listing to a directory", add_listing),
        ("Edit a directory", directory), ("Visit Gopher, Gemini, NomadNet, I2P or the BBS", visit),
        ("Publish the gateway's own pages", gateway), ("See what's waiting to publish", waiting),
        ("Check the live pages", verify), ("Undo the last publish", undo),
        ("Back everything up", back_up), ("Show the recovery key", show_key),
        ("Look after the BBS", look_after_bbs)]


def menu(title, items):
    while True:
        picked = choose(title, [name for name, _ in items])
        if picked is None:
            return
        try:
            items[picked][1]()
        except (Stop, ValueError) as problem:
            print(f"\n{problem}")
        except subprocess.CalledProcessError as error:
            detail = error.stderr if isinstance(error.stderr, str) else (error.stderr or b"").decode(errors="replace")
            print(f"\nA command failed, so this stopped: {error.cmd[0]}\n{detail.strip()}")


if __name__ == "__main__":
    try:
        menu("MaineLAN", MENU)
    except (KeyboardInterrupt, EOFError):
        print()
