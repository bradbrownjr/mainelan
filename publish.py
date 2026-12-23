#!/usr/bin/env python3
"""Menu for updating MaineLAN. Server names come from ~/.config/mainelan/config."""
from datetime import date
import json
import os
from pathlib import Path
import re
import shlex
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


def directory():
    from ops.directories import edit
    kinds = ["i2p", "gopher", "gemini"]
    picked = choose("Which directory?", ["I2P", "Gopher", "Gemini", "NomadNet"])
    if picked == 3:
        print("\nNomadNet's directory is edited on the gateway. Open NODES there with your sysop identity.")
    elif picked is not None:
        edit(kinds[picked], settings()["MAINELAN_HOST"], editor, confirm)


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
        ("Publish everything", publish), ("Edit a directory", directory),
        ("Publish the gateway's own pages", gateway), ("See what's waiting to publish", waiting),
        ("Check the live pages", verify), ("Undo the last publish", undo)]


def main():
    while True:
        picked = choose("MaineLAN", [name for name, _ in MENU])
        if picked is None:
            return
        try:
            MENU[picked][1]()
        except (Stop, ValueError) as problem:
            print(f"\n{problem}")
        except subprocess.CalledProcessError as error:
            detail = error.stderr if isinstance(error.stderr, str) else (error.stderr or b"").decode(errors="replace")
            print(f"\nA command failed, so this stopped: {error.cmd[0]}\n{detail.strip()}")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print()
