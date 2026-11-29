"""Publish newly added Starter Pack templates and widgets."""

import re
import subprocess
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import format_datetime
from pathlib import Path, PurePosixPath
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
STARTER = "docs/TEMPLATES/STARTER/"
FILE_URL = "https://github.com/monapdx/modular-markup/blob/main/"
BASELINE = "b19ff5e894d92aff03173c91ca2f30ce130f9c96"


def templates(revision):
    output = subprocess.check_output(
        ["git", "ls-tree", "-rz", "--name-only", revision, "--", STARTER], cwd=ROOT
    )
    for path in output.decode("utf-8").split("\0"):
        name = PurePosixPath(path).name.lower()
        if name.endswith(".html") and name not in {"index.html", "readme.html"}:
            yield path


def main():
    feed = ROOT / "feed.xml"
    tree = ET.parse(feed)
    channel = tree.getroot().find("channel")
    seen = {FILE_URL + quote(path) for path in templates(BASELINE)}
    seen.update(item.findtext("guid") for item in channel.findall("item"))
    items = []
    published = format_datetime(datetime.now(timezone.utc), usegmt=True)
    for path in templates("HEAD"):
        url = FILE_URL + quote(path)
        if url in seen:
            continue
        name = PurePosixPath(path).stem
        title = re.sub(r"[-_]+", " ", name).title()
        category = "Widget" if path.startswith(STARTER + "widgets/") else "Template"
        item = ET.Element("item")
        ET.SubElement(item, "title").text = title
        ET.SubElement(item, "link").text = url
        ET.SubElement(item, "guid", isPermaLink="true").text = url
        ET.SubElement(item, "category").text = category
        ET.SubElement(item, "pubDate").text = published
        items.append(item)
    if items:
        pos = next((i for i, child in enumerate(channel) if child.tag == "item"), len(channel))
        channel[pos:pos] = items
        ET.register_namespace("atom", "http://www.w3.org/2005/Atom")
        ET.indent(tree, space="  ")
        feed.write_bytes(ET.tostring(tree.getroot(), encoding="utf-8", xml_declaration=True) + b"\n")


if __name__ == "__main__":
    main()
