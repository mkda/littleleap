#!/usr/bin/env python3
"""Add new LittleLeap Studios videos to data/episodes.json from the public YouTube feeds.

No API key needed. Uses three RSS feeds of the channel:
  UULF... = long videos (stories and collections, without livestreams)
  UUSH... = shorts
  channel = everything; used only to find the latest LittleLeap News edition
Runs from .github/workflows/videos.yml. Safe to run by hand: python3 tools/sync_videos.py
"""
import json, re, sys, urllib.request, xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "episodes.json"
THUMBS = ROOT / "img" / "ep"
CH = "UCfHazWNqEypzrdYbXHwj4kg"
FEED = "https://www.youtube.com/feeds/videos.xml?"
NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (site video sync)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def feed(query):
    root = ET.fromstring(get(FEED + query))
    out = []
    for e in root.findall("a:entry", NS):
        out.append({
            "youtube": e.find("yt:videoId", NS).text,
            "title": e.find("a:title", NS).text.strip(),
            "date": e.find("a:published", NS).text[:10],
            "published": e.find("a:published", NS).text,
        })
    return out


def clean(title):
    title = re.sub(r"\s*#\w+", "", title)                      # hashtags such as #Shorts
    title = re.sub(r"[\U0001F000-\U0001FFFF☀-➿️]", "", title)  # emoji
    return re.sub(r"\s{2,}", " ", title).strip(" |")


def split(title):
    """'Zippy and Friends: The Big Cosy Mitten | The Mitten Story for Kids' -> (title, story)."""
    parts = [p.strip() for p in clean(title).split("|")]
    story = None
    if len(parts) > 1 and re.search(r"story for kids", parts[1], re.I):
        story = re.sub(r"\s*story for kids\s*$", "", parts[1], flags=re.I).strip() or None
    return parts[0], story


def next_id(videos, prefix, width):
    nums = [int(v["id"][len(prefix):]) for v in videos if re.fullmatch(prefix + r"\d+", v["id"])]
    return f"{prefix}{(max(nums) if nums else 0) + 1:0{width}d}"


def main():
    d = json.loads(DATA.read_text())
    videos = d["videos"]
    known = {v["youtube"] for v in videos} | set(d.get("skip", []))
    try:
        long_feed = feed("playlist_id=UULF" + CH[2:])
        short_feed = feed("playlist_id=UUSH" + CH[2:])
        all_feed = feed("channel_id=" + CH)
    except Exception as exc:  # YouTube hiccup: keep the site as it is
        print("feed error, nothing changed:", exc)
        return 0

    added = []
    for v in sorted(long_feed, key=lambda v: v["date"]):
        if v["youtube"] in known:
            continue
        title, story = split(v["title"])
        compilation = bool(re.search(r"story time|collection|compilation", title, re.I))
        vid = next_id(videos, "COMP", 2) if compilation else next_id(videos, "EP", 2)
        item = {"id": vid, "type": "compilation" if compilation else "episode", "title": title}
        if story:
            item["story"] = story
        item.update({"youtube": v["youtube"], "date": v["date"]})
        try:
            THUMBS.mkdir(parents=True, exist_ok=True)
            img = get(f"https://i.ytimg.com/vi/{v['youtube']}/hqdefault.jpg")
            (THUMBS / f"{vid.lower()}.jpg").write_bytes(img)
            item["thumb"] = f"img/ep/{vid.lower()}.jpg"
        except Exception as exc:
            print("no thumbnail for", vid, exc)
        videos.append(item)
        added.append(item)

    for v in sorted(short_feed, key=lambda v: v["date"]):
        if v["youtube"] in known:
            continue
        item = {"id": next_id(videos, "SH", 3), "type": "short", "title": clean(v["title"]),
                "youtube": v["youtube"], "date": v["date"]}
        videos.append(item)
        added.append(item)

    changed = bool(added)

    # The planned "next" story is live once a new episode appeared on or after its date.
    n = d.get("next")
    if n and any(a["type"] == "episode" and a["date"] >= n.get("date", "9999")[:10] for a in added):
        d["next"] = None
        changed = True

    # Latest LittleLeap News edition (daily livestream), shown on the home page.
    news = [v for v in all_feed if "LittleLeap News" in v["title"]]
    if news:
        latest = max(news, key=lambda v: v["published"])
        item = {"title": re.sub(r"\s*\|.*$", "", clean(latest["title"])),
                "youtube": latest["youtube"], "date": latest["date"]}
        if d.get("news") != item:
            d["news"] = item
            changed = True

    if changed:
        DATA.write_text(json.dumps(d, indent=2, ensure_ascii=False) + "\n")
    for a in added:
        print("added", a["id"], a["title"])
    print("changed" if changed else "up to date")
    return 0


if __name__ == "__main__":
    sys.exit(main())
