#!/usr/bin/env python3
"""Sync Alqam YouTube channel episodes (UULF) and Shorts (UUSH) via official public RSS feeds.

Preserves older videos/shorts already recorded in alqam-data.json and prepends newly published items.
"""
import json
import pathlib
import urllib.request
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "alqam-data.json"
UA = "Mozilla/5.0 (compatible; AhmadQadduraSiteSync/1.0)"
NS = {
    "a": "http://www.w3.org/2005/Atom",
    "yt": "http://www.youtube.com/xml/schemas/2015",
}

# Seed of the 5 earliest Shorts beyond the 15-item RSS window so the full catalog is preserved
SEED_ARABIC_SHORTS = [
    {"id": "GxFzk6gAfwQ", "title": "انظر ماذا حدث ل #علقم عندما انطفأ الهاتف | الحلقة الرابعة", "published": "2026-12-04"},
    {"id": "obVYfvBhWmA", "title": "#علقم على مقعد الحديقة #shorts | الحلقة الثالثة", "published": "2026-12-04"},
    {"id": "TOcIUAPkGZs", "title": "#علقم والقطة | الرحمة لا تكلف شيئا #shorts | الحلقة الثانية", "published": "2026-12-03"},
    {"id": "N3iJKIlIlkQ", "title": "علقم والسندويشة | كل ما رمش.. غلي السعر!", "published": "2026-12-03"},
    {"id": "vXX2S-jkqXo", "title": "#علقم تجاهل قشرة الموز.. لكن ضميره ما تركه ينام! | الحلقة الأولى", "published": "2026-12-02"},
]


def fetch_playlist_rss(playlist_id: str):
    url = f"https://www.youtube.com/feeds/videos.xml?playlist_id={playlist_id}"
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=20) as resp:
        xml_bytes = resp.read()
    root = ET.fromstring(xml_bytes)
    out = []
    for entry in root.findall("a:entry", NS):
        vid_el = entry.find("yt:videoId", NS)
        title_el = entry.find("a:title", NS)
        pub_el = entry.find("a:published", NS)
        if vid_el is None or not vid_el.text:
            continue
        out.append({
            "id": vid_el.text.strip(),
            "title": (title_el.text or "").strip() if title_el is not None else "",
            "published": (pub_el.text or "")[:10] if pub_el is not None else "",
        })
    return out


def merge_items(fresh, existing):
    seen = set()
    merged = []
    for item in fresh:
        vid = item["id"]
        if vid not in seen:
            seen.add(vid)
            merged.append(item)
    for item in existing:
        vid = item["id"]
        if vid not in seen:
            seen.add(vid)
            merged.append(item)
    return merged


def sync_channel(cfg: dict, seed_shorts=None):
    cid = cfg["channelId"]
    tail = cid[2:] if cid.startswith("UC") else cid
    fresh_videos = fetch_playlist_rss(f"UULF{tail}")
    fresh_shorts = fetch_playlist_rss(f"UUSH{tail}")
    existing_videos = cfg.get("videos") or []
    existing_shorts = cfg.get("shorts") or (seed_shorts or [])
    cfg["videos"] = merge_items(fresh_videos, existing_videos)
    cfg["shorts"] = merge_items(fresh_shorts, existing_shorts)
    return cfg


def main():
    if DATA_FILE.is_file():
        data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    else:
        data = {
            "arabic": {
                "channelId": "UCF81LH__8f87YREf9GjG-hg",
                "handle": "@Alqam-Arabic",
                "url": "https://www.youtube.com/@Alqam-Arabic",
                "videos": [],
                "shorts": [],
            }
        }

    data.setdefault("english", {
        "channelId": "UCUlTuTrdrL_4RYKddssI-nw",
        "handle": "@AlqamEnglish",
        "url": "https://www.youtube.com/@AlqamEnglish",
        "videos": [],
        "shorts": [],
    })

    if "arabic" in data and data["arabic"].get("channelId"):
        sync_channel(data["arabic"], seed_shorts=SEED_ARABIC_SHORTS)
    if "english" in data and data["english"].get("channelId"):
        sync_channel(data["english"])

    DATA_FILE.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    ar = data["arabic"]
    en = data["english"]
    print(f"Synced Alqam Arabic: {len(ar['videos'])} videos, {len(ar['shorts'])} shorts | Alqam English: {len(en['videos'])} videos, {len(en['shorts'])} shorts -> {DATA_FILE.name}")


if __name__ == "__main__":
    main()
