"""Build a standalone I2P edition without contacting any destination."""
import argparse
import json
import re
import shutil
import sys
from html import escape
from pathlib import Path
from string import Template
from urllib.parse import urlsplit

from markdown_it import MarkdownIt
import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
from publications import bulletin

HOST = re.compile(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+i2p")
WEB = ROOT / "website"
SHARED = ("bulletins", "reticulum", "i2p", "community", "gopher-gemini", "about", "status")
PAGES = {"index": "Home", "directory": "Directory", "i2p": "I2P", "help": "Help",
         "reticulum": "Reticulum", "community": "Community", "gopher-gemini": "Small Web",
         "about": "About", "status": "Status"}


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


def shared_page(page):
    """Render selected public Markdown with local links and plain web references."""
    source = (WEB / "content" / ("bulletins/_index.md" if page == "bulletins" else f"{page}.md")).read_text()
    _, front, body = source.split("---\n", 2)
    meta = yaml.safe_load(front)
    if page == "bulletins":
        meta["kicker"] = "News and stories"
        body = bulletin()
    md = MarkdownIt("commonmark", {"html": False})
    tokens = md.parse(body)
    for block in tokens:
        suffix = ""
        for token in block.children or []:
            if token.type == "image":
                raise ValueError("Use a reviewed local image in the eepsite template")
            if token.type == "link_open":
                url = urlsplit(token.attrGet("href"))
                if (url.scheme == "https" and url.hostname) or url.hostname == "127.0.0.1":
                    token.type, token.content = "text", ""
                    suffix = f" ({url.netloc}{url.path.rstrip('/')})"
                else:
                    key = url.path.strip("/")
                    if url.netloc or url.scheme or key not in SHARED:
                        raise ValueError(f"Check internal link in {page}")
                    token.attrSet("href", key + ".html" + ("#" + url.fragment if url.fragment else ""))
            elif token.type == "link_close" and suffix:
                token.type, token.content = "text", suffix
                suffix = ""
    content = md.renderer.render(tokens, md.options, {})
    if page == "i2p":
        content += '<p><a href="directory.html">Directory</a> · <a href="help.html">Address book help</a></p>'
    if page == "reticulum":
        content = '<p><strong>Before connecting</strong> — The TCP settings below connect directly to MaineLAN outside I2P.</p>' + content
    if page == "about":
        content = content.replace("<h2>Privacy</h2>", '<h2 id="privacy">Privacy</h2>')
        content += (HERE / "bridgton.html").read_text()
    if page == "status":
        checks = (WEB / "layouts/partials/status.html").read_text()
        # The website leaves itself out, since nobody can read its status page while it is down.
        content += checks.replace('href="/reticulum/"', 'href="reticulum.html"').replace(
            '<dl class="checks">', '<dl class="checks">\n  <dt>Public website</dt><dd>Web check pending</dd>').replace(
            "<p>From MaineLAN", "<p>A computer outside our network opens the public website. From MaineLAN")
    title = escape(meta["title"])
    if page == "_index":
        return title, content.strip()
    return title, f"""<article>
  <small>{escape(meta["kicker"])}</small>
  <h1>{title}</h1>
  {content}
  <a class="return" href="index.html#connect">← Explore MaineLAN</a>
</article>"""


def build(output, directory=None):
    output = outside_repo(output)
    entries = json.loads(outside_repo(directory).read_text()) if directory else []
    items = listings(entries)
    template = Template((HERE / "layout.html").read_text())
    output.mkdir(parents=True, exist_ok=False)
    for asset in ("mark.svg", "site.css", "naples.jpg", "bridgton.jpg"):
        shutil.copyfile(ROOT / "website/static" / asset, output / asset)
    with (output / "site.css").open("a") as css:
        css.write((HERE / "navigation.css").read_text())
    for page, title in {**PAGES, "bulletins": "Community bulletin"}.items():
        nav = []
        for key, label in PAGES.items():
            current = ' aria-current="page"' if key == page else ''
            nav.append(f'<a href="{key}.html"{current}>{label}</a>')
        if page in SHARED:
            title, content = shared_page(page)
        else:
            content = (HERE / f"{page}.html").read_text()
            if page == "index":
                _, intro = shared_page("_index")
                content = content.replace("<!-- introduction -->", intro)
            elif page == "directory":
                content = content.replace("<!-- entries -->", items)
        html = template.substitute(nav="\n".join(nav), title=title, content=content)
        (output / f"{page}.html").write_text(html)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New directory outside the repository")
    parser.add_argument("--directory", type=Path, help="Private listings JSON")
    args = parser.parse_args()
    build(args.output, args.directory)
