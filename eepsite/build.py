"""Build a standalone I2P edition without contacting any destination."""
import argparse
import json
import re
import shutil
from html import escape
from pathlib import Path
from string import Template

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
HOST = re.compile(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+i2p")
PAGES = {"index": "Home", "directory": "Directory", "help": "Help"}


def outside_repo(path):
    path = path.resolve()
    if path.is_relative_to(ROOT):
        raise ValueError("Keep directory data and generated files outside the checkout")
    return path


def listings(entries):
    if not isinstance(entries, list):
        raise ValueError("Expected an array of directory entries")
    items = []
    seen = set()
    for number, row in enumerate(entries, 1):
        if not isinstance(row, dict) or set(row) != {"name", "host", "description"}:
            raise ValueError(f"Incorrect fields in entry {number}")
        if not all(isinstance(v, str) and v.strip() for v in row.values()):
            raise ValueError(f"Expected nonempty text in entry {number}")
        host = row["host"].lower()
        if not HOST.fullmatch(host) or len(host) > 253 or host in seen:
            raise ValueError(f"Invalid or repeated I2P hostname in entry {number}")
        seen.add(host)
        items.append(f'<li><a rel="noreferrer" href="http://{host}/">{escape(row["name"])}</a>'
                     f'<br>{escape(row["description"])}</li>')
    if not items:
        return "<p>There are no listings yet. We’ll add sites here as their operators agree to be listed.</p>"
    return '<ul>' + ''.join(items) + '</ul>'


def build(output, directory=None):
    output = outside_repo(output)
    entries = json.loads(outside_repo(directory).read_text()) if directory else []
    items = listings(entries)
    template = Template((HERE / "layout.html").read_text())
    output.mkdir(parents=True, exist_ok=False)
    for asset in ("mark.svg", "site.css", "naples.jpg"):
        shutil.copyfile(ROOT / "website/static" / asset, output / asset)
    for page, title in PAGES.items():
        nav = []
        for key, label in PAGES.items():
            current = ' aria-current="page"' if key == page else ''
            nav.append(f'<a href="{key}.html"{current}>{label}</a>')
        content = (HERE / f"{page}.html").read_text().replace("<!-- entries -->", items)
        html = template.substitute(nav="\n".join(nav), title=title, content=content)
        (output / f"{page}.html").write_text(html)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New directory outside the repository")
    parser.add_argument("--directory", type=Path, help="Private listings JSON")
    args = parser.parse_args()
    build(args.output, args.directory)
