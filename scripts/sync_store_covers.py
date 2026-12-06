#!/usr/bin/env python3
"""Sync Fourthwall collection cover images from shop.ahmadqaddura.com.

Fourthwall's public Storefront API (/v1/collections) only returns
id, name, slug, and description — it omits custom collection cover
images configured in the Fourthwall Store Designer. This script
extracts the live cover image URL for each collection from the
storefront homepage and saves them to store-covers.json so store.html
and ar/store.html always display the exact custom covers.
"""

from __future__ import annotations

import json
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STOREFRONT_URL = "https://shop.ahmadqaddura.com/"
OUTPUT_PATH = ROOT / "store-covers.json"

LINK_RE = re.compile(
    r'<a\b[^>]*href=["\'](?:/collections/|https://shop\.ahmadqaddura\.com/collections/)([a-z0-9-]+)["\'][^>]*>(.*?)</a>',
    re.S | re.I,
)
IMG_RE = re.compile(
    r'(?:src|data-src)=["\'](https://imgproxy\.fourthwall\.dev/[^"\']+)["\']',
    re.I,
)


def fetch_store_covers(url: str = STOREFRONT_URL) -> dict[str, str]:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; AhmadQadduraSiteSync/1.0)",
            "Accept": "text/html,application/xhtml+xml",
        },
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        html = resp.read().decode("utf-8", errors="ignore")

    covers: dict[str, str] = {}
    for match in LINK_RE.finditer(html):
        slug = match.group(1).strip().lower()
        if not slug or slug == "all" or slug in covers:
            continue
        imgs = IMG_RE.findall(match.group(2))
        if imgs:
            covers[slug] = imgs[0].strip()
    return dict(sorted(covers.items()))


def main() -> int:
    try:
        covers = fetch_store_covers()
    except Exception as exc:
        print(f"Warning: could not fetch storefront covers: {exc}", file=sys.stderr)
        return 0 if OUTPUT_PATH.is_file() else 1

    if not covers:
        print("Warning: no collection covers found on storefront; keeping existing file.", file=sys.stderr)
        return 0 if OUTPUT_PATH.is_file() else 1

    payload = json.dumps(covers, indent=2, ensure_ascii=False) + "\n"
    if OUTPUT_PATH.is_file() and OUTPUT_PATH.read_text(encoding="utf-8") == payload:
        print(f"store-covers.json unchanged ({len(covers)} collections).")
        return 0

    OUTPUT_PATH.write_text(payload, encoding="utf-8")
    print(f"Updated store-covers.json ({len(covers)} collections): {', '.join(covers.keys())}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
