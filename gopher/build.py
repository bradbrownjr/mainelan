"""Build a static Gophernicus menu and ASCII text from public guides only."""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from bbs import holidays
from gemini.build import GUIDES, render, source
from publications import stories

HOST = "gopher.mainelan.net"


def plain(text):
    return text.translate(str.maketrans({"’": "'", "“": '"', "”": '"', "—": "-",
                                        "–": "-", "·": "-"})).encode("ascii").decode()


def document(text):
    """Keep literal addresses and configuration intact on narrow terminals."""
    lines = []
    literal = False
    for line in plain(text).splitlines():
        if line.startswith("```"):
            literal = not literal
        elif literal:
            lines.append(line)
        elif line.startswith("=> "):
            _, target, label = line.split(" ", 2)
            name = target.removesuffix(".gmi")
            if name not in GUIDES:
                raise ValueError(target)
            lines.append(f"See {source(name)[0]} on the main menu.")
        elif line.startswith("#"):
            title = line.lstrip("# ")
            lines.append(title)
        else:
            lines.append(line)
    return "\n".join(lines).rstrip() + "\n"


def build(out):
    if out.resolve().is_relative_to(ROOT):
        raise ValueError("Build outside the checkout")
    motto, _ = source("_index")
    art = (ROOT / "identity/maine.txt").read_text(encoding="ascii").rstrip()
    welcome = "Built in Maine, open to everyone."
    lakehouse = (ROOT / "identity/lakehouse.txt").read_text(encoding="ascii").rstrip()
    logo = [f"i{line}\t\tnull.host\t1" for line in art.splitlines()]
    menu = ["MaineLAN", *logo, plain(motto) + ".", welcome,
            "", "Guides and bulletins"]
    pages = {}
    for name in GUIDES:
        title, body = source(name)
        if name == "about":
            body = body.split("## Maine in pictures")[0]
        picture = f"```\n{lakehouse}\n```\n\n" if name == "about" else ""
        pages[name] = document(f"# {title}\n\n{picture}{render(body)}")
        menu.append(f"0{title}\t/{name}.txt\t{HOST}\t70")
    status = (ROOT / "gemini/status.gmi").read_text().split("=>")[0]
    pages["status"] = document(status)
    menu.extend([f"0Service status\t/status.txt\t{HOST}\t70", "",
                 "Use Back to return to this menu after reading a file."])
    out.mkdir()
    # Store the mirror template outside the directory served by Gophernicus.
    items = {"1": "\n".join(line if "\t" in line else f"i{line}\t\tnull.host\t1"
                             for line in menu) + "\n.\n"}
    items.update({f"0/{name}.txt": content for name, content in pages.items()})
    articles = {slug: {"title": title, "date": stamp, "body": document(render(body))}
                for stamp, slug, title, body in stories()}
    mirror = {"host": HOST, "name": "MaineLAN", "items": items,
              # The gateway draws its own map of Maine unless "art" is set.
              "gateway": {"welcome": welcome, "articles": articles, "holidays": holidays.names()}}
    with out.with_suffix(".json").open("x", encoding="ascii") as stream:
        json.dump(mirror, stream, indent=2)

    for name, content in pages.items():
        (out / f"{name}.txt").write_text(content, encoding="ascii")
    (out / "gophermap").write_text("\n".join(menu) + "\n", encoding="ascii")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    build(parser.parse_args().output)
