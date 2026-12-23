"""Turn a fixed selection of MaineLAN's public Markdown into Gemtext."""
import argparse
import shutil
import sys
from pathlib import Path

from markdown_it import MarkdownIt
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from publications import bulletin

HERE = Path(__file__).resolve().parent
GUIDES = ("bulletins", "community", "i2p", "reticulum", "gopher-gemini", "about")


def render(body):
    lines = []
    prefix = ""
    ordered = None
    for block in MarkdownIt().parse(body):
        if block.type == "heading_open":
            prefix = "#" * int(block.tag[1:]) + " "
        elif block.type == "ordered_list_open":
            ordered = block.attrGet("start") or 1
        elif block.type == "ordered_list_close":
            ordered = None
        elif block.type == "list_item_open":
            if ordered is None:
                prefix = "* "
            else:
                prefix = f"{ordered}. "
                ordered += 1
        elif block.type == "fence":
            lines.extend(["```", block.content.rstrip("\n"), "```", ""])
        elif block.type == "inline":
            text = ""
            links = []
            for part in block.children:
                if part.type == "link_open":
                    href = part.attrGet("href")
                    start = len(text)
                elif part.type == "link_close":
                    label = text[start:]
                    if href in {f"/{name}/" for name in GUIDES}:
                        links.append(f"=> {href.strip('/')}.gmi {label}")
                    elif href.startswith("https://"):
                        links.append(f"{label} (Web reference) — {href}")
                    elif href == "http://127.0.0.1:7657/":
                        text += f" ({href})"
                    else:
                        raise ValueError(f"Unreviewed link {href}")
                elif part.type in ("text", "code_inline"):
                    text += part.content
                elif part.type == "softbreak":
                    text += " "
                elif part.type not in ("strong_open", "strong_close", "em_open", "em_close"):
                    raise ValueError(part.type)
            if text.startswith(("=>", "```", "#", "* ", ">")):
                raise ValueError("Unexpected Gemtext markup")
            lines.extend([prefix + text, *links, ""])
            prefix = ""
        elif block.type not in ("paragraph_open", "paragraph_close", "heading_close",
                                "bullet_list_open", "bullet_list_close", "list_item_close"):
            raise ValueError(block.type)
    return "\n".join(lines)


def source(name):
    if name == "bulletins":
        return "Community bulletin", bulletin()
    data = (ROOT / "website/content" / f"{name}.md").read_text(encoding="utf-8")
    _, front, body = data.split("---\n", 2)
    return yaml.safe_load(front)["title"], body


def build(out):
    if out.resolve().is_relative_to(ROOT):
        raise ValueError("Build outside the checkout")
    motto, intro = source("_index")
    banner = (ROOT / "identity/banner.txt").read_text().rstrip()
    lakehouse = (ROOT / "identity/lakehouse.txt").read_text().rstrip()
    home = ["# MaineLAN", "", "```A map of Maine beside the name MaineLAN", banner, "```",
            "", motto + ".", "", render(intro), "## Guides and bulletins", ""]
    pages = {}
    for name in GUIDES:
        title, body = source(name)
        if name == "about":
            body = body.split("## Maine in pictures")[0]
        page = f"# {title}\n\n{render(body)}"
        if name == "about":
            page = page.replace("\n\n", f"\n\n```A house beside a lake, with a pine behind it\n{lakehouse}\n```\n\n", 1)
            page += "\n" + (HERE / "about.gmi").read_text(encoding="utf-8")
        home.append(f"=> {name}.gmi {title}")
        pages[name] = page
    pages["status"] = (HERE / "status.gmi").read_text(encoding="utf-8")
    home.extend(["=> status.gmi Service status", ""])
    for name in pages:
        pages[name] += "\n=> index.gmi MaineLAN home\n"
    pages["index"] = "\n".join(home)
    out.mkdir()
    for image in ("naples.jpg", "bridgton.jpg"):
        shutil.copyfile(ROOT / "website/static" / image, out / image)
    for name, content in pages.items():
        (out / f"{name}.gmi").write_text(content, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    build(parser.parse_args().output)
