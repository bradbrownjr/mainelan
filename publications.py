"""Read only the public, dated Markdown stories used by the Hugo section."""
from datetime import date
from pathlib import Path
import re

import yaml

STORIES = Path(__file__).resolve().parent / "website/content/bulletins"


def stories(folder=STORIES):
    rows = []
    for path in folder.glob("*.md"):
        if path.name == "_index.md":
            continue
        if path.is_symlink() or not re.fullmatch("[a-z0-9-]+", path.stem):
            raise ValueError("Use a regular Markdown file with a short lowercase slug")
        _, front, body = path.read_text(encoding="utf-8").split("---\n", 2)
        data = yaml.safe_load(front)
        if set(data) != {"title", "description", "date"} or type(data["date"]) is not date:
            raise ValueError(f"Check title, description and YYYY-MM-DD date in {path.name}")
        if data["date"] > date.today() or not body.strip():
            raise ValueError(f"Keep drafts and future stories outside the public folder: {path.name}")
        rows.append((data["date"].isoformat(), path.stem, data["title"], body.strip()))
    if not rows:
        raise ValueError("Expected at least one bulletin")
    return sorted(rows, reverse=True)


def bulletin():
    sections = []
    for stamp, _, title, body in stories():
        body = re.sub(r"^## ", "### ", body, flags=re.MULTILINE)
        sections.append(f"## {title}\n\n{stamp}\n\n{body}")
    return "\n\n".join(sections)
