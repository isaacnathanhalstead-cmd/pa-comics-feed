#!/usr/bin/env python3
"""Build a comics-only RSS feed from the Penny Arcade main feed.

Keeps only items whose link is a /comic/ page, and puts the full strip image
(from the comic page's og:image tag) in each item's description.
"""
import html
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import format_datetime
from datetime import datetime, timezone
from pathlib import Path

SOURCE = "https://www.penny-arcade.com/feed"
OUT = Path(__file__).parent / "docs" / "feed.xml"
CONTENT = "http://purl.org/rss/1.0/modules/content/"
MEDIA = "http://search.yahoo.com/mrss/"
UA = {"User-Agent": "pa-comics-feed/1.0 (personal RSS filter)"}
OG_IMAGE = re.compile(
    r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']'
    r'|<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']',
    re.I,
)


def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def known_images():
    """Reuse image URLs from the last build so old pages aren't re-fetched."""
    if not OUT.exists():
        return {}
    cache = {}
    for item in ET.parse(OUT).getroot().iter("item"):
        link = item.findtext("guid") or item.findtext("link")
        m = re.search(r'src="([^"]+)"', item.findtext("description") or "")
        if link and m:
            cache[link] = html.unescape(m.group(1))
    return cache


def strip_image(url):
    m = OG_IMAGE.search(get(url))
    return html.unescape(m.group(1) or m.group(2)) if m else None


def main():
    src = ET.fromstring(get(SOURCE))
    cache = known_images()
    items = []
    for item in src.iter("item"):
        link = (item.findtext("link") or "").strip()
        if "/comic/" not in link:
            continue
        img = cache.get(link)
        if not img:
            try:
                img = strip_image(link)
            except Exception as e:  # keep the item even if the page fetch fails
                print(f"warning: {link}: {e}", file=sys.stderr)
        items.append({
            "title": item.findtext("title") or "",
            "link": link,
            "pubDate": item.findtext("pubDate") or "",
            "img": img,
        })

    ET.register_namespace("content", CONTENT)
    ET.register_namespace("media", MEDIA)
    rss = ET.Element("rss", version="2.0")
    ch = ET.SubElement(rss, "channel")
    ET.SubElement(ch, "title").text = "Penny Arcade (comics only)"
    ET.SubElement(ch, "link").text = "https://www.penny-arcade.com/comic"
    ET.SubElement(ch, "description").text = "Penny Arcade strips, without the news posts."
    ET.SubElement(ch, "lastBuildDate").text = format_datetime(datetime.now(timezone.utc))
    for it in items:
        e = ET.SubElement(ch, "item")
        ET.SubElement(e, "title").text = it["title"]
        # Link straight to the strip image, so readers that load the linked page
        # (full-article / reader view) get only the comic, not the site's text.
        ET.SubElement(e, "link").text = it["img"] or it["link"]
        ET.SubElement(e, "guid", isPermaLink="false").text = it["link"]
        if it["pubDate"]:
            ET.SubElement(e, "pubDate").text = it["pubDate"]
        body = (f'<img src="{html.escape(it["img"])}" alt="{html.escape(it["title"])}" />'
                if it["img"] else "")
        ET.SubElement(e, "description").text = body
        ET.SubElement(e, f"{{{CONTENT}}}encoded").text = body
        if it["img"]:
            ET.SubElement(e, f"{{{MEDIA}}}content", url=it["img"], medium="image", type="image/jpeg")

    OUT.parent.mkdir(exist_ok=True)
    ET.indent(rss)
    ET.ElementTree(rss).write(OUT, encoding="utf-8", xml_declaration=True)
    print(f"wrote {len(items)} comics to {OUT}")


if __name__ == "__main__":
    main()
