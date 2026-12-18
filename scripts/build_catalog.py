#!/usr/bin/env python3
"""
Builds cartoons.json, static SEO/social-shareable cartoon pages under c/*.html,
and updates sitemap.xml from the files in cartoons/.
Zero external dependencies (Python 3 standard library only).
"""

import hashlib
import html
import json
import os
import re
import struct
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
CARTOONS_DIR = ROOT / "cartoons"
OUT_DIR = ROOT / "c"
PROJECTS_DIR = ROOT / "projects"
PROJECTS_OUT_DIR = ROOT / "p"
THUMBS_DIR = ROOT / "thumbs"
THUMB_WIDTH = 700
THUMB_QUALITY = 75
SITE_URL = "https://ahmadqaddura.com"
IMG_RE = re.compile(r"\.(webp|jpe?g|png|gif)$", re.IGNORECASE)
PROJECT_CAT_LABELS = {
    "press": "Press",
    "books": "Books",
    "projects": "Projects",
}

MONTHS = {
    "01": "January", "02": "February", "03": "March", "04": "April",
    "05": "May", "06": "June", "07": "July", "08": "August",
    "09": "September", "10": "October", "11": "November", "12": "December",
}


def get_image_size(path: Path):
    """Read (width, height) for WebP, PNG, GIF, or JPEG using stdlib only."""
    try:
        with open(path, "rb") as f:
            header = f.read(64)
            # PNG
            if header.startswith(b"\x89PNG\r\n\x1a\n") and len(header) >= 24:
                w, h = struct.unpack(">II", header[16:24])
                return int(w), int(h)
            # GIF
            if header[:6] in (b"GIF87a", b"GIF89a") and len(header) >= 10:
                w, h = struct.unpack("<HH", header[6:10])
                return int(w), int(h)
            # WebP
            if header[:4] == b"RIFF" and header[8:12] == b"WEBP":
                chunk = header[12:16]
                if chunk == b"VP8X" and len(header) >= 30:
                    w = 1 + int.from_bytes(header[24:27], "little")
                    h = 1 + int.from_bytes(header[27:30], "little")
                    return w, h
                if chunk == b"VP8 " and len(header) >= 30:
                    w, h = struct.unpack("<HH", header[26:30])
                    return w & 0x3FFF, h & 0x3FFF
                if chunk == b"VP8L" and len(header) >= 25:
                    b0, b1, b2, b3 = header[21:25]
                    w = 1 + (((b1 & 0x3F) << 8) | b0)
                    h = 1 + (((b3 & 0x0F) << 10) | (b2 << 2) | ((b1 & 0xC0) >> 6))
                    return w, h
            # JPEG
            if header[:2] == b"\xff\xd8":
                f.seek(2)
                while True:
                    byte = f.read(1)
                    if not byte:
                        break
                    while byte == b"\xff":
                        byte = f.read(1)
                    if not byte:
                        break
                    marker = byte[0]
                    if marker in (0xD8, 0xD9, 0x01) or (0xD0 <= marker <= 0xD7):
                        continue
                    seg_len_bytes = f.read(2)
                    if len(seg_len_bytes) < 2:
                        break
                    seg_len = struct.unpack(">H", seg_len_bytes)[0]
                    if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                        data = f.read(5)
                        if len(data) == 5:
                            h, w = struct.unpack(">HH", data[1:5])
                            return int(w), int(h)
                        break
                    f.seek(seg_len - 2, os.SEEK_CUR)
    except Exception:
        pass
    return None, None


def format_date(d: str) -> str:
    parts = d.split("-")
    if len(parts) == 3:
        return f"{int(parts[2])} {MONTHS.get(parts[1], parts[1])} {parts[0]}"
    if len(parts) == 2:
        return f"{MONTHS.get(parts[1], parts[1])} {parts[0]}"
    return d


def make_slug(base: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9._-]+", "-", base).strip("-")
    return slug or "cartoon"


DATE_BASE_RE = re.compile(r"^(\d{4})[-_.](\d{2})[-_.](\d{2})(?:[\s._-]+(.+)|([a-zA-Z]))?$")


def normalize_key(stem: str) -> str:
    """Normalize filename stem so '-', '_', '.', spaces, and case all match."""
    return re.sub(r"[\s._-]+", "-", stem.strip().lower()).strip("-")


def suffix_sort_key(item: dict):
    base = item["base"]
    date = item["date"]
    m = DATE_BASE_RE.match(base.strip())
    if not m:
        return (date, 0, base.lower())
    suffix = (m.group(4) or m.group(5) or "").strip()
    if not suffix:
        return (date, 0, "")
    if re.fullmatch(r"\d+", suffix):
        return (date, int(suffix), "")
    if re.fullmatch(r"[a-zA-Z]", suffix):
        return (date, ord(suffix.lower()) - ord("a") + 1, suffix.lower())
    return (date, 1, suffix.lower())


AR_MARKER = "---ar---"


def split_arabic_block(lines):
    """Split a cartoon .txt into the English part and the optional Arabic part.

    The Arabic part follows a line that reads exactly ---ar--- and uses the
    same layout as the English part: title, hashtag line, description.
    """
    for i, line in enumerate(lines):
        if line.strip().lower() == AR_MARKER:
            return lines[:i], lines[i + 1:]
    return lines, []


def parse_arabic_block(lines):
    lines = list(lines)
    while lines and not lines[0].strip():
        lines.pop(0)
    if not lines:
        return "", [], ""
    title = lines[0].strip()
    rest = lines[1:]
    tags = []
    for i, line in enumerate(rest):
        stripped = line.strip()
        if not stripped:
            continue
        tokens = re.split(r"[\s,]+", stripped)
        if all(t.startswith("#") for t in tokens if t):
            tags = [t.lstrip("#").strip() for t in tokens if t.lstrip("#").strip()]
            rest = rest[:i] + rest[i + 1:]
        break
    return title, tags, "\n".join(rest).strip()


def load_cartoons():
    items = []
    if not CARTOONS_DIR.is_dir():
        return items

    txt_by_exact = {}
    txt_by_norm = {}
    for entry in sorted(CARTOONS_DIR.iterdir()):
        if entry.is_file() and entry.suffix.lower() == ".txt":
            txt_by_exact[entry.stem.lower()] = entry
            txt_by_norm.setdefault(normalize_key(entry.stem), entry)

    for p in sorted(CARTOONS_DIR.iterdir()):
        if not p.is_file() or not IMG_RE.search(p.name):
            continue
        base = IMG_RE.sub("", p.name)
        m = DATE_BASE_RE.match(base.strip())
        date = f"{m.group(1)}-{m.group(2)}-{m.group(3)}" if m else "2026-01-01"
        suffix = (m.group(4) or m.group(5) or "").strip() if m else ""
        fallback_title = ""
        if suffix and not re.fullmatch(r"(?:\d+|[a-zA-Z])", suffix):
            fallback_title = re.sub(r"[-_]+", " ", suffix).strip()

        title = fallback_title
        tags = []
        desc = ""
        title_ar, tags_ar, desc_ar = "", [], ""
        txt_path = txt_by_exact.get(base.lower()) or txt_by_norm.get(normalize_key(base))
        if txt_path is not None:
            raw_lines = txt_path.read_text(encoding="utf-8-sig", errors="replace").splitlines()
            raw_lines, ar_lines = split_arabic_block(raw_lines)
            title_ar, tags_ar, desc_ar = parse_arabic_block(ar_lines)
            # Drop leading blank lines
            while raw_lines and not raw_lines[0].strip():
                raw_lines.pop(0)
            if raw_lines:
                title = raw_lines[0].strip()
                rest = raw_lines[1:]
                tag_line_idx = None
                for idx, line in enumerate(rest):
                    stripped = line.strip()
                    if stripped and stripped.startswith("#"):
                        tokens = re.split(r"[\s,]+", stripped)
                        if tokens and all(t.startswith("#") for t in tokens):
                            tag_line_idx = idx
                            break
                if tag_line_idx is not None:
                    raw_tags = re.split(r"[\s,]+", rest[tag_line_idx].strip())
                    tags = [t.lstrip("#").strip() for t in raw_tags if t.lstrip("#").strip()]
                    desc_lines = [l for i, l in enumerate(rest) if i != tag_line_idx]
                    desc = "\n".join(desc_lines).strip()
                else:
                    while rest and not rest[0].strip():
                        rest.pop(0)
                    if rest:
                        candidate_tags = rest[0].strip()
                        if candidate_tags.startswith("#") or (len(rest) >= 2 and len(candidate_tags.split()) <= 10 and not candidate_tags.endswith(".")):
                            raw_tags = re.split(r"[\s,]+", candidate_tags)
                            tags = [t.lstrip("#").strip() for t in raw_tags if t.lstrip("#").strip()]
                            desc = "\n".join(rest[1:]).strip()
                        else:
                            desc = "\n".join(rest).strip()

        store_url = ""
        redbubble_url = ""
        if desc:
            cleaned_lines = []
            for ln in desc.splitlines():
                m_st = re.match(r"^\[\[store:\s*(https?://[^\]]+?)\s*\]\]$", ln.strip(), re.I)
                m_rb = re.match(r"^\[\[redbubble:\s*(https?://[^\]]+?)\s*\]\]$", ln.strip(), re.I)
                if m_st:
                    store_url = m_st.group(1).strip()
                elif m_rb:
                    redbubble_url = m_rb.group(1).strip()
                else:
                    cleaned_lines.append(ln)
            desc = "\n".join(cleaned_lines).strip()

        w, h = get_image_size(p)
        slug = make_slug(base)
        items.append({
            "name": p.name,
            "base": base,
            "slug": slug,
            "date": date,
            "title": title,
            "tags": tags,
            "desc": desc,
            "image": f"cartoons/{quote(p.name)}",
            "page": f"c/{quote(slug)}.html",
            "width": w,
            "height": h,
            "title_ar": title_ar,
            "tags_ar": tags_ar,
            "desc_ar": desc_ar,
            **({"storeUrl": store_url} if store_url else {}),
            **({"redbubbleUrl": redbubble_url} if redbubble_url else {}),
        })

    # Ensure unique slugs
    seen = {}
    for item in items:
        s = item["slug"]
        if s in seen:
            seen[s] += 1
            item["slug"] = f"{s}-{seen[s]}"
            item["page"] = f"c/{quote(item['slug'])}.html"
        else:
            seen[s] = 1

    items.sort(key=suffix_sort_key, reverse=True)
    return items


def make_thumbnails(items):
    """Create small WebP copies of each cartoon for cards and grids.

    Uses Pillow when available. Without Pillow, thumbnails that already
    exist are still used and missing ones fall back to the full image.
    """
    try:
        from PIL import Image
    except ImportError:
        Image = None
        print("Pillow not installed: skipping thumbnail generation")

    THUMBS_DIR.mkdir(exist_ok=True)
    # Git does not keep file modification times (a fresh checkout gives every
    # file the same time), so a replaced cartoon is detected by its content:
    # the manifest stores a fingerprint of the image each thumbnail was made from.
    manifest_path = THUMBS_DIR / "sources.json"
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        manifest = {}
    settings = f"{THUMB_WIDTH}:{THUMB_QUALITY}"
    new_manifest = {}
    expected = set()
    for item in items:
        src = CARTOONS_DIR / item["name"]
        thumb_name = f"{Path(item['name']).stem}.webp"
        dst = THUMBS_DIR / thumb_name
        expected.add(thumb_name)

        fingerprint = f"{hashlib.sha256(src.read_bytes()).hexdigest()}:{settings}"
        stale = not dst.exists() or manifest.get(thumb_name) != fingerprint
        made = False
        if Image is not None and stale:
            try:
                with Image.open(src) as im:
                    im = im.convert("RGB") if im.mode not in ("RGB", "RGBA") else im
                    if im.width > THUMB_WIDTH:
                        new_h = round(im.height * THUMB_WIDTH / im.width)
                        im = im.resize((THUMB_WIDTH, new_h), Image.LANCZOS)
                    im.save(dst, "WEBP", quality=THUMB_QUALITY, method=6)
                made = True
            except Exception as e:  # keep the build going on a bad file
                print(f"Thumbnail failed for {src.name}: {e}")
        if not stale or made:
            new_manifest[thumb_name] = fingerprint
        elif thumb_name in manifest:
            new_manifest[thumb_name] = manifest[thumb_name]

        if dst.exists():
            item["thumb"] = f"thumbs/{quote(thumb_name)}"
        else:
            item["thumb"] = item["image"]

    for existing in THUMBS_DIR.glob("*.webp"):
        if existing.name not in expected:
            existing.unlink()

    manifest_path.write_text(
        json.dumps(new_manifest, indent=0, sort_keys=True) + "\n", encoding="utf-8"
    )


def build_cartoon_buy_actions(c, lang: str = "en") -> str:
    store_url = (c.get("storeUrl") or "").strip()
    rb_url = (c.get("redbubbleUrl") or "").strip()
    if not store_url and not rb_url:
        req_title = html.escape(c.get("title") or c.get("date") or "Cartoon", quote=True)
        req_url = html.escape(f"{SITE_URL}/{('ar/' if lang == 'ar' else '')}{c['page']}", quote=True)
        req_label = "اطلب هذا التصميم على تيشيرت أو كوب &larr;" if lang == "ar" else "Request on a T-Shirt or Mug &rarr;"
        return (
            '<div class="cartoon-buy-group">'
            f'<button type="button" class="purchase-btn" data-request-merch data-cartoon-title="{req_title}" data-cartoon-url="{req_url}" data-no-i18n>{req_label}</button>'
            '</div>'
        )

    parts = []
    if store_url:
        label = "شراء من المتجر الرسمي &larr;" if lang == "ar" else "Buy in Official Store &rarr;"
        parts.append(f'<a href="{html.escape(store_url, quote=True)}" target="_blank" rel="noopener" class="purchase-btn" data-no-i18n>{label}</a>')
    if rb_url:
        label = "شراء على Redbubble &larr;" if lang == "ar" else "Buy on Redbubble &rarr;"
        parts.append(f'<a href="{html.escape(rb_url, quote=True)}" target="_blank" rel="noopener" class="purchase-btn purchase-btn-rb" data-no-i18n>{label}</a>')
    return '<div class="cartoon-buy-group">' + "".join(parts) + '</div>'


def render_cartoon_page(items, idx: int, lang: str = "en") -> str:
    c = items[idx]
    fmt_date = format_date_ar if lang == "ar" else format_date
    title_raw = c["title"] or fmt_date(c["date"])
    title_esc = html.escape(title_raw, quote=True)
    date_formatted = fmt_date(c["date"])
    desc_raw = c["desc"]
    desc_meta = (
        re.sub(r"\s+", " ", desc_raw).strip()
        if desc_raw
        else f"Editorial cartoon '{title_raw}' by Ahmad Qaddura ({date_formatted})."
    )
    if len(desc_meta) > 160:
        desc_meta = desc_meta[:157].rstrip() + "..."
    desc_meta_esc = html.escape(desc_meta, quote=True)

    canonical = f"{SITE_URL}/{c['page']}"
    img_abs = f"{SITE_URL}/{c['image']}"
    img_rel = f"/{c['image']}"

    newer_href = f"{quote(items[idx - 1]['slug'])}.html" if idx > 0 else "#"
    older_href = f"{quote(items[idx + 1]['slug'])}.html" if idx < len(items) - 1 else "#"
    newer_cls = "" if idx > 0 else ' class="disabled" aria-disabled="true"'
    older_cls = "" if idx < len(items) - 1 else ' class="disabled" aria-disabled="true"'

    # Arabic version (shown by i18n.js when the visitor picks Arabic)
    title_ar = c.get("title_ar") or ""
    desc_ar = c.get("desc_ar") or ""
    tags_ar = c.get("tags_ar") or []
    title_ar_attr = f' data-ar="{html.escape(title_ar, quote=True)}"' if title_ar else ""
    alt_ar_attr = (
        f' data-ar-alt="{html.escape(title_ar, quote=True)}"'
        f' data-ar-aria-label="تكبير الرسم: {html.escape(title_ar, quote=True)}"'
        if title_ar else ""
    )

    def tag_pills(tags, extra_cls=""):
        pills = "".join(
            f'<a class="tag-pill" href="../gallery.html?q={quote(t)}">#{html.escape(t)}</a>'
            for t in tags
        )
        return f'<div class="tags-wrap{extra_cls}">{pills}</div>' if tags else ""

    if tags_ar:
        tags_html = tag_pills(c["tags"], " only-en") + tag_pills(tags_ar, " only-ar")
    else:
        tags_html = tag_pills(c["tags"])

    if desc_raw:
        desc_ar_attr = f' data-ar="{html.escape(desc_ar, quote=True)}"' if desc_ar else ""
        desc_html = f'<div class="cartoon-desc"{desc_ar_attr}>{html.escape(desc_raw)}</div>'
    elif desc_ar:
        desc_html = f'<div class="cartoon-desc only-ar">{html.escape(desc_ar)}</div>'
    else:
        desc_html = ""

    share_text = f"{title_raw} — Cartoon by Ahmad Qaddura"
    x_share = f"https://twitter.com/intent/tweet?text={quote(share_text)}&url={quote(canonical)}&via=qadduracartoon"
    wa_share = f"https://api.whatsapp.com/send?text={quote(share_text + ' ' + canonical)}"
    fb_share = f"https://www.facebook.com/sharer/sharer.php?u={quote(canonical)}"

    others = [it for i, it in enumerate(items) if i != idx][:4]
    more_html = ""
    if others:
        cards = "".join(
            f'''<a class="more-item" href="{quote(o['slug'])}.html">
                <img src="/{o.get('thumb') or o['image']}" alt="{html.escape(o['title'] or o['date'], quote=True)}"{f' width="{o["width"]}" height="{o["height"]}"' if o.get("width") and o.get("height") else ""} loading="lazy" decoding="async">
                <div class="more-item-title"{f' data-ar="{html.escape(o["title_ar"], quote=True)}"' if o.get("title_ar") else ""}>{html.escape(o['title'] or fmt_date(o['date']))}</div>
            </a>'''
            for o in others
        )
        more_html = f'''
            <section class="more-section">
                <div class="more-header">
                    <h3>More from the Gallery</h3>
                    <a href="../gallery.html">See all</a>
                </div>
                <div class="more-grid">{cards}</div>
            </section>'''

    og_dims_html = ""
    if c.get("width") and c.get("height"):
        og_dims_html = (
            f'\n    <meta property="og:image:width" content="{c["width"]}">'
            f'\n    <meta property="og:image:height" content="{c["height"]}">'
        )
    main_dims_attr = f' width="{c["width"]}" height="{c["height"]}"' if c.get("width") and c.get("height") else ""
    date_line_html = f'<div class="cartoon-date">{date_formatted}</div>' if c["title"] else ""

    title_ar_meta = (
        f'\n    <meta name="aq:title-ar" content="{html.escape(title_ar, quote=True)} — أحمد قدورة">'
        if title_ar else ""
    )
    ld_json = json.dumps({
        "@context": "https://schema.org",
        "@type": "VisualArtwork",
        "name": title_raw,
        "description": desc_meta,
        "image": img_abs,
        "url": canonical,
        "datePublished": c["date"],
        "artform": "Editorial Cartoon",
        "creator": {
            "@type": "Person",
            "name": "Ahmad Qaddura",
            "url": f"{SITE_URL}/",
        },
        "keywords": ", ".join(c["tags"]),
    }, ensure_ascii=False, indent=2)

    return f'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <script src="/i18n.js?v=20261217-v4"></script>
    <script src="/analytics.js" defer></script>
    <script src="/motion.js?v=20261217-v8" defer></script>
    <title>{title_esc} — Ahmad Qaddura</title>{title_ar_meta}
    <meta name="description" content="{desc_meta_esc}">
    <link rel="canonical" href="{canonical}">
    <link rel="icon" href="/favicon.ico" sizes="48x48">
    <link rel="icon" type="image/png" sizes="96x96" href="/favicon-96x96.png">
    <link rel="icon" type="image/png" sizes="48x48" href="/favicon-48x48.png">
    <link rel="icon" type="image/png" sizes="192x192" href="/favicon-192x192.png">
    <link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png">
    <link rel="manifest" href="/site.webmanifest">
    <meta property="og:type" content="article">
    <meta property="og:site_name" content="Ahmad Qaddura">
    <meta property="og:url" content="{canonical}">
    <meta property="og:title" content="{title_esc} — Ahmad Qaddura">
    <meta property="og:description" content="{desc_meta_esc}">
    <meta property="og:image" content="{img_abs}">{og_dims_html}
    <meta property="og:image:alt" content="{title_esc}">
    <meta name="twitter:card" content="summary_large_image">
    <meta name="twitter:site" content="@qadduracartoon">
    <meta name="twitter:title" content="{title_esc} — Ahmad Qaddura">
    <meta name="twitter:description" content="{desc_meta_esc}">
    <meta name="twitter:image" content="{img_abs}">
    <script type="application/ld+json">
{ld_json}
    </script>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Playfair+Display:ital,wght@0,600;0,700;1,400&family=Markazi+Text:wght@600&display=swap" rel="stylesheet">
    <link rel="stylesheet" href="/style.css?v=20261218-v1">
</head>
<body>
    <header>
        <div class="container">
            <h1 class="site-title" data-no-i18n><a href="../index.html">Ahmad Qaddura</a></h1>
            <p class="site-subtitle">Editorial Cartoonist &amp; Satirical Illustrator</p>
        </div>
    </header>
    <div class="nav-bar">
        <div class="container">
            <nav>
                <a href="../index.html">Home</a>
                <a href="../gallery.html" class="active">Gallery</a>
                <a href="../projects.html">Press &amp; Projects</a>
                <div class="nav-dropdown">
                    <button type="button" class="nav-drop-trigger" aria-expanded="false" aria-haspopup="true">Alqam <span class="nav-drop-caret" aria-hidden="true">&#9662;</span></button>
                    <div class="nav-drop-menu" role="menu">
                        <a href="../alqam-arabic.html" role="menuitem">Alqam Arabic</a>
                        <a href="../alqam-english.html" role="menuitem">Alqam English</a>
                    </div>
                </div>
                <a href="../store.html">Store</a>
                <a href="../about.html">About &amp; Contact</a>
            </nav>
        </div>
    </div>

    <main class="container">
        <div class="cartoon-wrap">
            <div class="top-nav">
                <a href="../gallery.html">&larr; Back to Gallery</a>
                <div class="pager-links">
                    <a id="newer-link" href="{newer_href}"{newer_cls}>&larr; Newer</a>
                    <a id="older-link" href="{older_href}"{older_cls}>Older &rarr;</a>
                </div>
            </div>

            <article>
                <div class="cartoon-stage">
                    <img id="main-cartoon-img" src="{img_rel}" alt="{title_esc}"{alt_ar_attr}{main_dims_attr} fetchpriority="high" decoding="async" tabindex="0" role="button" aria-label="Zoom cartoon: {title_esc}" title="Click to zoom">
                    <span class="zoom-hint">Click image to zoom</span>
                </div>

                <div class="cartoon-engage-bar">
                    <button type="button" class="detail-like-btn like-btn" data-like-slug="{html.escape(c['slug'], quote=True)}" aria-pressed="false" title="Like this cartoon">
                        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"/></svg>
                        <span>Like</span>
                        <span class="engage-count" data-like-count="{html.escape(c['slug'], quote=True)}"></span>
                    </button>

                    <div class="share-bar" aria-label="Share this cartoon">
                        <span class="share-label">Share<span class="share-total-badge" data-share-count="{html.escape(c['slug'], quote=True)}"></span>:</span>
                        <a href="{wa_share}" target="_blank" rel="noopener" class="share-btn" data-share-track="{html.escape(c['slug'], quote=True)}" data-share-channel="whatsapp" title="Share on WhatsApp">
                            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20.52 3.48A11.86 11.86 0 0 0 12.06 0C5.5 0 .16 5.34.16 11.9c0 2.1.55 4.14 1.6 5.95L0 24l6.33-1.66a11.86 11.86 0 0 0 5.73 1.46h.01c6.56 0 11.9-5.34 11.9-11.9 0-3.18-1.24-6.17-3.45-8.42zM12.07 21.8h-.01a9.87 9.87 0 0 1-5.03-1.38l-.36-.21-3.76.99 1-3.66-.24-.38a9.86 9.86 0 0 1-1.51-5.26c0-5.45 4.44-9.89 9.9-9.89 2.64 0 5.13 1.03 7 2.9a9.83 9.83 0 0 1 2.9 7c0 5.46-4.44 9.89-9.89 9.89zm5.42-7.4c-.3-.15-1.76-.87-2.03-.97-.27-.1-.47-.15-.67.15-.2.3-.77.97-.94 1.16-.17.2-.35.22-.64.08-.3-.15-1.26-.46-2.39-1.48-.88-.79-1.48-1.76-1.65-2.06-.17-.3-.02-.46.13-.6.13-.13.3-.35.45-.52.15-.17.2-.3.3-.5.1-.2.05-.37-.02-.52-.08-.15-.67-1.61-.92-2.2-.24-.58-.49-.5-.67-.51h-.57c-.2 0-.52.07-.79.37-.27.3-1.04 1.02-1.04 2.48s1.07 2.88 1.21 3.08c.15.2 2.1 3.2 5.08 4.49.71.3 1.26.49 1.69.62.71.23 1.36.2 1.87.12.57-.08 1.76-.72 2-1.41.25-.7.25-1.29.17-1.41-.07-.12-.27-.2-.57-.35z"/></svg>
                            WhatsApp
                        </a>
                        <a href="{x_share}" target="_blank" rel="noopener" class="share-btn" data-share-track="{html.escape(c['slug'], quote=True)}" data-share-channel="x" title="Share on X">
                            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"/></svg>
                            X
                        </a>
                        <a href="{fb_share}" target="_blank" rel="noopener" class="share-btn" data-share-track="{html.escape(c['slug'], quote=True)}" data-share-channel="facebook" title="Share on Facebook">
                            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M22.675 0h-21.35c-.732 0-1.325.593-1.325 1.325v21.351c0 .731.593 1.324 1.325 1.324h11.495v-9.294h-3.128v-3.622h3.128v-2.671c0-3.1 1.893-4.788 4.659-4.788 1.325 0 2.463.099 2.795.143v3.24l-1.918.001c-1.504 0-1.795.715-1.795 1.763v2.313h3.587l-.467 3.622h-3.12v9.293h6.116c.73 0 1.323-.593 1.323-1.325v-21.35c0-.732-.593-1.325-1.325-1.325z"/></svg>
                            Facebook
                        </a>
                        <button type="button" id="copy-link-btn" class="share-btn" data-share-track="{html.escape(c['slug'], quote=True)}" data-share-channel="copy" title="Copy direct link">Copy Link</button>
                        <button type="button" id="native-share-btn" class="share-btn" style="display:none;" title="More share options">Share&hellip;</button>
                    </div>
                </div>

                {date_line_html}
                <h2 class="cartoon-title"{title_ar_attr}>{title_esc}</h2>
                {desc_html}
                {tags_html}

                <div class="cartoon-actions">
                    {build_cartoon_buy_actions(c, lang)}
                </div>
            </article>
            {more_html}
        </div>
    </main>

    <div id="zoom-lightbox" class="zoom-lightbox" role="dialog" aria-modal="true" aria-label="Zoomed cartoon">
        <button type="button" class="zoom-close" id="zoom-close" aria-label="Close zoom">&times;</button>
        <img id="zoom-img" src="{img_rel}" alt="{title_esc}">
    </div>

    <footer>
        <div class="container">
            <div class="social-links">
                <a href="https://x.com/qadduracartoon" target="_blank" rel="noopener" aria-label="X (Twitter)" title="X (Twitter)">
                    <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"/></svg>
                </a>
                <a href="https://www.instagram.com/ahmadqaddura2" target="_blank" rel="noopener" aria-label="Instagram" title="Instagram">
                    <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2.163c3.204 0 3.584.012 4.85.07 3.252.148 4.771 1.691 4.919 4.919.058 1.265.069 1.645.069 4.849 0 3.205-.012 3.584-.069 4.849-.149 3.225-1.664 4.771-4.919 4.919-1.266.058-1.644.07-4.85.07-3.204 0-3.584-.012-4.849-.07-3.26-.149-4.771-1.699-4.919-4.92-.058-1.265-.07-1.644-.07-4.849 0-3.204.013-3.583.07-4.849.149-3.227 1.664-4.771 4.919-4.919 1.266-.057 1.645-.069 4.849-.069zm0-2.163c-3.259 0-3.667.014-4.947.072-4.358.2-6.78 2.618-6.98 6.98-.059 1.281-.073 1.689-.073 4.948 0 3.259.014 3.668.072 4.948.2 4.358 2.618 6.78 6.98 6.98 1.281.058 1.689.072 4.948.072 3.259 0 3.668-.014 4.948-.072 4.354-.2 6.782-2.618 6.979-6.98.059-1.28.073-1.689.073-4.948 0-3.259-.014-3.667-.072-4.947-.196-4.354-2.617-6.78-6.979-6.98-1.281-.059-1.69-.073-4.949-.073zm0 5.838c-3.403 0-6.162 2.759-6.162 6.162s2.759 6.163 6.162 6.163 6.162-2.759 6.162-6.163c0-3.403-2.759-6.162-6.162-6.162zm0 10.162c-2.209 0-4-1.79-4-4 0-2.209 1.791-4 4-4s4 1.791 4 4c0 2.21-1.791 4-4 4zm6.406-11.845c-.796 0-1.441.645-1.441 1.44s.645 1.44 1.441 1.44c.795 0 1.439-.645 1.439-1.44s-.644-1.44-1.439-1.44z"/></svg>
                </a>
                <a href="https://www.facebook.com/cartoonistqaddura/" target="_blank" rel="noopener" aria-label="Facebook" title="Facebook">
                    <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M22.675 0h-21.35c-.732 0-1.325.593-1.325 1.325v21.351c0 .731.593 1.324 1.325 1.324h11.495v-9.294h-3.128v-3.622h3.128v-2.671c0-3.1 1.893-4.788 4.659-4.788 1.325 0 2.463.099 2.795.143v3.24l-1.918.001c-1.504 0-1.795.715-1.795 1.763v2.313h3.587l-.467 3.622h-3.12v9.293h6.116c.73 0 1.323-.593 1.323-1.325v-21.35c0-.732-.593-1.325-1.325-1.325z"/></svg>
                </a>
                <a href="https://www.youtube.com/@Cartoonist-Ahmad-Qaddura" target="_blank" rel="noopener" aria-label="YouTube" title="YouTube">
                    <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M23.498 6.186a3.016 3.016 0 0 0-2.122-2.136C19.505 3.545 12 3.545 12 3.545s-7.505 0-9.377.505A3.017 3.017 0 0 0 .502 6.186C0 8.07 0 12 0 12s0 3.93.502 5.814a3.016 3.016 0 0 0 2.122 2.136c1.871.505 9.376.505 9.376.505s7.505 0 9.377-.505a3.015 3.015 0 0 0 2.122-2.136C24 15.93 24 12 24 12s0-3.93-.502-5.814zM9.545 15.568V8.432L15.818 12l-6.273 3.568z"/></svg>
                </a>
            </div>
            <span dir="ltr" data-no-i18n>&copy; 2026 Ahmad Qaddura. All rights reserved.</span>
        </div>
    </footer>

    <script src="/stats.js"></script>
    <script src="/request-merch.js" defer></script>
    <script>
        (function () {{
            const slug = {json.dumps(c["slug"])};
            const shareUrl = {json.dumps(canonical)};
            const shareTitle = {json.dumps(share_text)};

            const copyBtn = document.getElementById("copy-link-btn");
            if (copyBtn) {{
                copyBtn.addEventListener("click", () => {{
                    const done = () => {{
                        copyBtn.classList.add("copied");
                        copyBtn.textContent = "Copied ✓";
                        setTimeout(() => {{
                            copyBtn.classList.remove("copied");
                            copyBtn.textContent = "Copy Link";
                        }}, 2200);
                    }};
                    if (navigator.clipboard && window.isSecureContext) {{
                        navigator.clipboard.writeText(shareUrl).then(done).catch(() => fallbackCopy(shareUrl, done));
                    }} else {{
                        fallbackCopy(shareUrl, done);
                    }}
                }});
            }}

            function fallbackCopy(text, cb) {{
                const ta = document.createElement("textarea");
                ta.value = text;
                ta.setAttribute("readonly", "");
                ta.style.position = "fixed";
                ta.style.left = "-9999px";
                document.body.appendChild(ta);
                ta.select();
                try {{ if (document.execCommand("copy")) cb(); }} catch (_) {{}}
                document.body.removeChild(ta);
            }}

            const nativeBtn = document.getElementById("native-share-btn");
            if (nativeBtn && navigator.share) {{
                nativeBtn.style.display = "inline-flex";
                nativeBtn.addEventListener("click", () => {{
                    navigator.share({{ title: shareTitle, url: shareUrl }})
                        .then(() => {{ if (window.CartoonStats) window.CartoonStats.recordShare(slug, "native"); }})
                        .catch(() => {{}});
                }});
            }}

            // Zoom Lightbox
            const mainImg = document.getElementById("main-cartoon-img");
            const box = document.getElementById("zoom-lightbox");
            const closeBtn = document.getElementById("zoom-close");
            function openZoom() {{ box.classList.add("open"); document.body.style.overflow = "hidden"; }}
            function closeZoom() {{ box.classList.remove("open"); document.body.style.overflow = ""; }}
            if (mainImg && box) {{
                mainImg.addEventListener("click", openZoom);
                mainImg.addEventListener("keydown", (e) => {{
                    if (e.key === "Enter" || e.key === " ") {{ e.preventDefault(); openZoom(); }}
                }});
                closeBtn.addEventListener("click", closeZoom);
                box.addEventListener("click", (e) => {{ if (e.target === box) closeZoom(); }});
            }}

            // Keyboard navigation
            document.addEventListener("keydown", (e) => {{
                if (e.key === "Escape" && box && box.classList.contains("open")) {{
                    closeZoom();
                    return;
                }}
                if (box && box.classList.contains("open")) return;
                const newer = document.getElementById("newer-link");
                const older = document.getElementById("older-link");
                if (e.key === "ArrowLeft" && newer && !newer.classList.contains("disabled")) {{
                    window.location.href = newer.href;
                }} else if (e.key === "ArrowRight" && older && !older.classList.contains("disabled")) {{
                    window.location.href = older.href;
                }}
            }});
        }})();
    </script>
    <!-- Cloudflare Web Analytics --><script type='module' src='https://static.cloudflareinsights.com/beacon.min.js' data-cf-beacon='{{"token": "d12ed25463bf4b4b93b94e63c3727be0"}}'></script><!-- End Cloudflare Web Analytics -->
</body>
</html>
'''


def sanitize_http_url(url: str) -> str:
    u = str(url or "").strip()
    if re.match(r"^https?://[^\s]+$", u, re.IGNORECASE):
        return u
    return ""


def load_projects():
    projects = []
    if not PROJECTS_DIR.exists():
        return projects

    for folder in sorted(PROJECTS_DIR.iterdir()):
        if not folder.is_dir():
            continue
        post_file = folder / "post.json"
        if not post_file.is_file():
            continue
        try:
            data = json.loads(post_file.read_text(encoding="utf-8-sig"))
        except Exception:
            continue
        if not isinstance(data, dict):
            continue

        slug = make_slug(str(data.get("slug") or folder.name))
        cat = str(data.get("category") or "projects").strip().lower()
        if cat not in PROJECT_CAT_LABELS:
            cat = "projects"

        title = str(data.get("title") or "").strip() or slug
        outlet = str(data.get("outlet") or "").strip()
        date = str(data.get("date") or "").strip()
        summary = str(data.get("summary") or "").strip()
        ext_url = sanitize_http_url(data.get("externalUrl", ""))
        ext_label = str(data.get("externalLabel") or "").strip() or "View Publication"

        def ar(field):
            return str(data.get(f"{field}_ar") or "").strip()

        cover_name = Path(str(data.get("cover") or "")).name if data.get("cover") else ""
        cover_rel = ""
        cover_w, cover_h = None, None
        if cover_name and (folder / cover_name).is_file():
            cover_rel = f"projects/{quote(folder.name)}/{quote(cover_name)}"
            cover_w, cover_h = get_image_size(folder / cover_name)

        clean_blocks = []
        photo_count = 1 if cover_rel else 0
        raw_blocks = data.get("blocks") if isinstance(data.get("blocks"), list) else []
        for blk in raw_blocks:
            if not isinstance(blk, dict):
                continue
            btype = str(blk.get("type") or "").strip().lower()
            if btype in ("text", "heading"):
                txt = str(blk.get("text") or "").strip()
                txt_ar = str(blk.get("text_ar") or "").strip()
                if txt or txt_ar:
                    clean_blocks.append({"type": btype, "text": txt or txt_ar, "text_ar": txt_ar})
            elif btype == "image":
                img_name = Path(str(blk.get("src") or "")).name if blk.get("src") else ""
                if img_name and (folder / img_name).is_file():
                    w, h = get_image_size(folder / img_name)
                    clean_blocks.append({
                        "type": "image",
                        "src": img_name,
                        "path": f"projects/{quote(folder.name)}/{quote(img_name)}",
                        "caption": str(blk.get("caption") or "").strip(),
                        "caption_ar": str(blk.get("caption_ar") or "").strip(),
                        "width": w,
                        "height": h,
                    })
                    photo_count += 1

        projects.append({
            "slug": slug,
            "folder": folder.name,
            "category": cat,
            "title": title,
            "outlet": outlet,
            "date": date,
            "summary": summary,
            "cover": cover_rel,
            "coverName": cover_name,
            "width": cover_w,
            "height": cover_h,
            "externalUrl": ext_url,
            "externalLabel": ext_label,
            "blocks": clean_blocks,
            "title_ar": ar("title"),
            "outlet_ar": ar("outlet"),
            "summary_ar": ar("summary"),
            "externalLabel_ar": ar("externalLabel"),
            "photoCount": photo_count,
            "page": f"p/{quote(slug)}.html",
        })

    projects.sort(key=lambda p: (p["date"], p["slug"]), reverse=True)
    return projects


def render_project_page(projects, idx: int, lang: str = "en") -> str:
    p = projects[idx]
    fmt_date = format_date_ar if lang == "ar" else format_date
    title_raw = p["title"]
    title_esc = html.escape(title_raw, quote=True)
    cat_label = PROJECT_CAT_LABELS.get(p["category"], "Projects")
    date_formatted = fmt_date(p["date"]) if p["date"] else ""

    meta_source = p["summary"]
    if not meta_source:
        for blk in p["blocks"]:
            if blk["type"] == "text":
                meta_source = blk["text"]
                break
    desc_meta = (
        re.sub(r"\s+", " ", meta_source).strip()
        if meta_source
        else f"{cat_label} — {title_raw} by Ahmad Qaddura."
    )
    if len(desc_meta) > 160:
        desc_meta = desc_meta[:157].rstrip() + "..."
    desc_meta_esc = html.escape(desc_meta, quote=True)

    canonical = f"{SITE_URL}/{p['page']}"
    img_abs = f"{SITE_URL}/{p['cover']}" if p["cover"] else f"{SITE_URL}/avatar.png"

    newer_href = f"{quote(projects[idx - 1]['slug'])}.html" if idx > 0 else "#"
    older_href = f"{quote(projects[idx + 1]['slug'])}.html" if idx < len(projects) - 1 else "#"
    newer_cls = "" if idx > 0 else ' class="disabled" aria-disabled="true"'
    older_cls = "" if idx < len(projects) - 1 else ' class="disabled" aria-disabled="true"'

    og_dims_html = ""
    if p["cover"] and p.get("width") and p.get("height"):
        og_dims_html = (
            f'\n    <meta property="og:image:width" content="{p["width"]}">'
            f'\n    <meta property="og:image:height" content="{p["height"]}">'
        )

    def _split_cap(raw):
        parts = [s.strip() for s in str(raw or "").split("||")]
        cap_t = parts[0] if parts else ""
        url_t = parts[1] if len(parts) >= 2 and re.match(r"^https?://", parts[1], re.I) else ""
        btn_t = parts[2] if len(parts) >= 3 else ""
        return cap_t, url_t, btn_t

    def _parse_img_blk(blk):
        cap_t, url_t, btn_t = _split_cap(blk.get("caption", ""))
        if not url_t and blk.get("caption_en"):
            en_cap, en_url, en_btn = _split_cap(blk.get("caption_en", ""))
            url_t = en_url
            if not cap_t:
                cap_t = en_cap
            if not btn_t and en_btn and lang != "ar":
                btn_t = en_btn
        if not url_t and blk.get("link"):
            url_t = str(blk.get("link")).strip()
        if url_t and not btn_t:
            is_rb = "redbubble.com" in url_t.lower()
            if lang == "ar":
                btn_t = "شراء على Redbubble" if is_rb else "شراء الآن"
            else:
                btn_t = "Buy on Redbubble" if is_rb else "Buy Now"
        return cap_t, url_t, btn_t

    shop_link_count = sum(1 for blk in p["blocks"] if blk["type"] == "image" and _parse_img_blk(blk)[1])
    is_shop_showcase = shop_link_count >= 2

    zoom_items = []
    cover_html = ""
    if p["cover"] and not is_shop_showcase:
        z_idx = len(zoom_items)
        zoom_items.append({"src": f"/{p['cover']}", "caption": p["title"]})
        dims_attr = f' width="{p["width"]}" height="{p["height"]}"' if p.get("width") and p.get("height") else ""
        cover_html = f'''
                <figure class="story-cover-fig">
                    <div class="story-photo-stage">
                        <img src="/{p['cover']}" alt="{title_esc}"{dims_attr} class="zoomable-photo" data-zoom-idx="{z_idx}" fetchpriority="high" decoding="async" tabindex="0" role="button" aria-label="Zoom image: {title_esc}" title="Click to zoom">
                    </div>
                </figure>'''

    blocks_html_parts = []
    shop_run = []
    arrow = "&larr;" if lang == "ar" else "&rarr;"

    def flush_shop_run():
        if not shop_run:
            return
        blocks_html_parts.append('<div class="story-shop-grid">\n' + "\n".join(shop_run) + '\n</div>')
        shop_run.clear()

    for blk in p["blocks"]:
        if blk["type"] == "image":
            cap, buy_url, btn_label = _parse_img_blk(blk)
            z_idx = len(zoom_items)
            zoom_items.append({"src": f"/{blk['path']}", "caption": cap or p["title"]})
            dims_attr = f' width="{blk["width"]}" height="{blk["height"]}"' if blk.get("width") and blk.get("height") else ""
            alt_esc = html.escape(cap or title_raw, quote=True)
            if buy_url and is_shop_showcase:
                cap_html = f'<figcaption class="story-shop-caption" dir="auto">{html.escape(cap)}</figcaption>' if cap else ""
                shop_run.append(f'''
                    <figure class="story-shop-card">
                        <div class="story-shop-stage">
                            <img src="/{blk['path']}" alt="{alt_esc}"{dims_attr} class="zoomable-photo" data-zoom-idx="{z_idx}" loading="lazy" decoding="async" tabindex="0" role="button" aria-label="Zoom photo" title="Click to zoom">
                        </div>
                        <div class="story-shop-body">
                            {cap_html}
                            <a href="{html.escape(buy_url, quote=True)}" target="_blank" rel="noopener" class="story-shop-btn" data-no-i18n>{html.escape(btn_label)} {arrow}</a>
                        </div>
                    </figure>''')
                continue
            flush_shop_run()
            cap_html = f'<figcaption class="story-caption" dir="auto">{html.escape(cap)}</figcaption>' if cap else ""
            btn_html = f'<div style="margin-top:12px;"><a href="{html.escape(buy_url, quote=True)}" target="_blank" rel="noopener" class="story-shop-btn" style="width:auto;padding:10px 22px;" data-no-i18n>{html.escape(btn_label)} {arrow}</a></div>' if buy_url else ""
            blocks_html_parts.append(f'''
                <figure class="story-figure">
                    <div class="story-photo-stage">
                        <img src="/{blk['path']}" alt="{alt_esc}"{dims_attr} class="zoomable-photo" data-zoom-idx="{z_idx}" loading="lazy" decoding="async" tabindex="0" role="button" aria-label="Zoom photo" title="Click to zoom">
                    </div>
                    {cap_html}{btn_html}
                </figure>''')
        else:
            flush_shop_run()
            if blk["type"] == "heading":
                blocks_html_parts.append(f'<h3 class="story-heading" dir="auto">{html.escape(blk["text"])}</h3>')
            elif blk["type"] == "text":
                blocks_html_parts.append(f'<p class="story-paragraph" dir="auto">{html.escape(blk["text"])}</p>')

    flush_shop_run()
    blocks_html = "\n".join(blocks_html_parts)
    outlet_html = f'<div class="story-outlet" dir="auto">{html.escape(p["outlet"])}</div>' if p["outlet"] else ""
    summary_html = f'<p class="story-lead" dir="auto">{html.escape(p["summary"])}</p>' if p["summary"] else ""
    date_html = f'<span class="project-date">{html.escape(date_formatted)}</span>' if date_formatted else ""
    ext_html = ""
    if p["externalUrl"]:
        ext_html = f'''
                <div class="story-ext-wrap">
                    <a href="{html.escape(p['externalUrl'], quote=True)}" target="_blank" rel="noopener" class="editorial-btn">{html.escape(p['externalLabel'])} &nearr;</a>
                </div>'''

    share_text = f"{title_raw} — Ahmad Qaddura"
    x_share = f"https://twitter.com/intent/tweet?text={quote(share_text)}&url={quote(canonical)}&via=qadduracartoon"
    wa_share = f"https://api.whatsapp.com/send?text={quote(share_text + ' ' + canonical)}"
    fb_share = f"https://www.facebook.com/sharer/sharer.php?u={quote(canonical)}"

    others = [it for i, it in enumerate(projects) if i != idx][:3]
    more_html = ""
    if others:
        cards = "".join(
            f'''<a class="more-item" href="{quote(o['slug'])}.html">
                {f'<img src="/{o["cover"]}" alt="{html.escape(o["title"], quote=True)}" loading="lazy" decoding="async">' if o["cover"] else ""}
                <div class="more-item-title">{html.escape(o["title"])}</div>
            </a>'''
            for o in others
        )
        more_html = f'''
            <section class="more-section">
                <div class="more-header">
                    <h3>More Press &amp; Projects</h3>
                    <a href="../projects.html">See all</a>
                </div>
                <div class="more-grid" style="grid-template-columns: repeat(auto-fill, minmax(min(100%, 220px), 1fr));">{cards}</div>
            </section>'''

    ld_json = json.dumps({
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": title_raw,
        "description": desc_meta,
        "image": img_abs,
        "url": canonical,
        **({"datePublished": p["date"]} if p["date"] else {}),
        "author": {
            "@type": "Person",
            "name": "Ahmad Qaddura",
            "url": f"{SITE_URL}/",
        },
        "articleSection": cat_label,
    }, ensure_ascii=False, indent=2)

    nav_arrows_html = ""
    if len(zoom_items) > 1:
        nav_arrows_html = '''
        <button type="button" class="zoom-nav-btn zoom-prev" id="zoom-prev" aria-label="Previous photo">&larr;</button>
        <button type="button" class="zoom-nav-btn zoom-next" id="zoom-next" aria-label="Next photo">&rarr;</button>'''

    return f'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <script src="/i18n.js?v=20261217-v4"></script>
    <script src="/analytics.js" defer></script>
    <script src="/motion.js?v=20261217-v8" defer></script>
    <title>{title_esc} — Ahmad Qaddura</title>
    <meta name="description" content="{desc_meta_esc}">
    <link rel="canonical" href="{canonical}">
    <link rel="icon" href="/favicon.ico" sizes="48x48">
    <link rel="icon" type="image/png" sizes="96x96" href="/favicon-96x96.png">
    <link rel="icon" type="image/png" sizes="48x48" href="/favicon-48x48.png">
    <link rel="icon" type="image/png" sizes="192x192" href="/favicon-192x192.png">
    <link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png">
    <link rel="manifest" href="/site.webmanifest">
    <meta property="og:type" content="article">
    <meta property="og:site_name" content="Ahmad Qaddura">
    <meta property="og:url" content="{canonical}">
    <meta property="og:title" content="{title_esc} — Ahmad Qaddura">
    <meta property="og:description" content="{desc_meta_esc}">
    <meta property="og:image" content="{img_abs}">{og_dims_html}
    <meta property="og:image:alt" content="{title_esc}">
    <meta name="twitter:card" content="summary_large_image">
    <meta name="twitter:site" content="@qadduracartoon">
    <meta name="twitter:title" content="{title_esc} — Ahmad Qaddura">
    <meta name="twitter:description" content="{desc_meta_esc}">
    <meta name="twitter:image" content="{img_abs}">
    <script type="application/ld+json">
{ld_json}
    </script>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Playfair+Display:ital,wght@0,600;0,700;1,400&family=Markazi+Text:wght@600&display=swap" rel="stylesheet">
    <link rel="stylesheet" href="/style.css?v=20261218-v1">
</head>
<body>
    <header>
        <div class="container">
            <h1 class="site-title" data-no-i18n><a href="../index.html">Ahmad Qaddura</a></h1>
            <p class="site-subtitle">Editorial Cartoonist &amp; Satirical Illustrator</p>
        </div>
    </header>
    <div class="nav-bar">
        <div class="container">
            <nav>
                <a href="../index.html">Home</a>
                <a href="../gallery.html">Gallery</a>
                <a href="../projects.html" class="active">Press &amp; Projects</a>
                <div class="nav-dropdown">
                    <button type="button" class="nav-drop-trigger" aria-expanded="false" aria-haspopup="true">Alqam <span class="nav-drop-caret" aria-hidden="true">&#9662;</span></button>
                    <div class="nav-drop-menu" role="menu">
                        <a href="../alqam-arabic.html" role="menuitem">Alqam Arabic</a>
                        <a href="../alqam-english.html" role="menuitem">Alqam English</a>
                    </div>
                </div>
                <a href="../store.html">Store</a>
                <a href="../about.html">About &amp; Contact</a>
            </nav>
        </div>
    </div>

    <main class="container">
        <div class="story-wrap">
            <div class="top-nav">
                <a href="../projects.html">&larr; Back to Press &amp; Projects</a>
                <div class="pager-links">
                    <a id="newer-link" href="{newer_href}"{newer_cls}>&larr; Newer</a>
                    <a id="older-link" href="{older_href}"{older_cls}>Older &rarr;</a>
                </div>
            </div>

            <article>
                <div class="story-header">
                    <div class="story-meta-row">
                        <span class="project-kicker">{html.escape(cat_label)}</span>
                        {date_html}
                    </div>
                    <h2 class="story-title" dir="auto">{title_esc}</h2>
                    {outlet_html}
                    {summary_html}
                    {ext_html}
                </div>

                {cover_html}

                <div class="cartoon-engage-bar">
                    <button type="button" class="detail-like-btn like-btn" data-like-slug="{html.escape(f'p-{p["slug"]}'[:80], quote=True)}" aria-pressed="false" title="Like">
                        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"/></svg>
                        <span>Like</span>
                        <span class="engage-count" data-like-count="{html.escape(f'p-{p["slug"]}'[:80], quote=True)}"></span>
                    </button>

                    <div class="share-bar" aria-label="Share this story">
                        <span class="share-label">Share<span class="share-total-badge" data-share-count="{html.escape(f'p-{p["slug"]}'[:80], quote=True)}"></span>:</span>
                        <a href="{wa_share}" target="_blank" rel="noopener" class="share-btn" data-share-track="{html.escape(f'p-{p["slug"]}'[:80], quote=True)}" data-share-channel="whatsapp" title="Share on WhatsApp">
                            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20.52 3.48A11.86 11.86 0 0 0 12.06 0C5.5 0 .16 5.34.16 11.9c0 2.1.55 4.14 1.6 5.95L0 24l6.33-1.66a11.86 11.86 0 0 0 5.73 1.46h.01c6.56 0 11.9-5.34 11.9-11.9 0-3.18-1.24-6.17-3.45-8.42zM12.07 21.8h-.01a9.87 9.87 0 0 1-5.03-1.38l-.36-.21-3.76.99 1-3.66-.24-.38a9.86 9.86 0 0 1-1.51-5.26c0-5.45 4.44-9.89 9.9-9.89 2.64 0 5.13 1.03 7 2.9a9.83 9.83 0 0 1 2.9 7c0 5.46-4.44 9.89-9.89 9.89zm5.42-7.4c-.3-.15-1.76-.87-2.03-.97-.27-.1-.47-.15-.67.15-.2.3-.77.97-.94 1.16-.17.2-.35.22-.64.08-.3-.15-1.26-.46-2.39-1.48-.88-.79-1.48-1.76-1.65-2.06-.17-.3-.02-.46.13-.6.13-.13.3-.35.45-.52.15-.17.2-.3.3-.5.1-.2.05-.37-.02-.52-.08-.15-.67-1.61-.92-2.2-.24-.58-.49-.5-.67-.51h-.57c-.2 0-.52.07-.79.37-.27.3-1.04 1.02-1.04 2.48s1.07 2.88 1.21 3.08c.15.2 2.1 3.2 5.08 4.49.71.3 1.26.49 1.69.62.71.23 1.36.2 1.87.12.57-.08 1.76-.72 2-1.41.25-.7.25-1.29.17-1.41-.07-.12-.27-.2-.57-.35z"/></svg>
                            WhatsApp
                        </a>
                        <a href="{x_share}" target="_blank" rel="noopener" class="share-btn" data-share-track="{html.escape(f'p-{p["slug"]}'[:80], quote=True)}" data-share-channel="x" title="Share on X">
                            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"/></svg>
                            X
                        </a>
                        <a href="{fb_share}" target="_blank" rel="noopener" class="share-btn" data-share-track="{html.escape(f'p-{p["slug"]}'[:80], quote=True)}" data-share-channel="facebook" title="Share on Facebook">
                            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M22.675 0h-21.35c-.732 0-1.325.593-1.325 1.325v21.351c0 .731.593 1.324 1.325 1.324h11.495v-9.294h-3.128v-3.622h3.128v-2.671c0-3.1 1.893-4.788 4.659-4.788 1.325 0 2.463.099 2.795.143v3.24l-1.918.001c-1.504 0-1.795.715-1.795 1.763v2.313h3.587l-.467 3.622h-3.12v9.293h6.116c.73 0 1.323-.593 1.323-1.325v-21.35c0-.732-.593-1.325-1.325-1.325z"/></svg>
                            Facebook
                        </a>
                        <button type="button" class="share-btn copy-link-btn" data-share-track="{html.escape(f'p-{p["slug"]}'[:80], quote=True)}" data-share-channel="copy" title="Copy direct link">Copy Link</button>
                        <button type="button" class="share-btn native-share-btn" style="display:none;" title="More share options">Share&hellip;</button>
                    </div>
                </div>

                <div class="story-body">
                    {blocks_html}
                </div>

                <div class="story-footer-bar">
                    <div class="actions-left">
                        <a href="../projects.html" class="share-btn">&larr; All Press &amp; Projects</a>
                        <button type="button" class="detail-like-btn like-btn" data-like-slug="{html.escape(f'p-{p["slug"]}'[:80], quote=True)}" aria-pressed="false" title="Like">
                            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"/></svg>
                            <span>Like</span>
                            <span class="engage-count" data-like-count="{html.escape(f'p-{p["slug"]}'[:80], quote=True)}"></span>
                        </button>
                    </div>
                    <div class="share-bar" aria-label="Share this story">
                        <span class="share-label">Share<span class="share-total-badge" data-share-count="{html.escape(f'p-{p["slug"]}'[:80], quote=True)}"></span>:</span>
                        <a href="{wa_share}" target="_blank" rel="noopener" class="share-btn" data-share-track="{html.escape(f'p-{p["slug"]}'[:80], quote=True)}" data-share-channel="whatsapp" title="Share on WhatsApp">
                            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20.52 3.48A11.86 11.86 0 0 0 12.06 0C5.5 0 .16 5.34.16 11.9c0 2.1.55 4.14 1.6 5.95L0 24l6.33-1.66a11.86 11.86 0 0 0 5.73 1.46h.01c6.56 0 11.9-5.34 11.9-11.9 0-3.18-1.24-6.17-3.45-8.42zM12.07 21.8h-.01a9.87 9.87 0 0 1-5.03-1.38l-.36-.21-3.76.99 1-3.66-.24-.38a9.86 9.86 0 0 1-1.51-5.26c0-5.45 4.44-9.89 9.9-9.89 2.64 0 5.13 1.03 7 2.9a9.83 9.83 0 0 1 2.9 7c0 5.46-4.44 9.89-9.89 9.89zm5.42-7.4c-.3-.15-1.76-.87-2.03-.97-.27-.1-.47-.15-.67.15-.2.3-.77.97-.94 1.16-.17.2-.35.22-.64.08-.3-.15-1.26-.46-2.39-1.48-.88-.79-1.48-1.76-1.65-2.06-.17-.3-.02-.46.13-.6.13-.13.3-.35.45-.52.15-.17.2-.3.3-.5.1-.2.05-.37-.02-.52-.08-.15-.67-1.61-.92-2.2-.24-.58-.49-.5-.67-.51h-.57c-.2 0-.52.07-.79.37-.27.3-1.04 1.02-1.04 2.48s1.07 2.88 1.21 3.08c.15.2 2.1 3.2 5.08 4.49.71.3 1.26.49 1.69.62.71.23 1.36.2 1.87.12.57-.08 1.76-.72 2-1.41.25-.7.25-1.29.17-1.41-.07-.12-.27-.2-.57-.35z"/></svg>
                            WhatsApp
                        </a>
                        <a href="{x_share}" target="_blank" rel="noopener" class="share-btn" data-share-track="{html.escape(f'p-{p["slug"]}'[:80], quote=True)}" data-share-channel="x" title="Share on X">
                            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"/></svg>
                            X
                        </a>
                        <a href="{fb_share}" target="_blank" rel="noopener" class="share-btn" data-share-track="{html.escape(f'p-{p["slug"]}'[:80], quote=True)}" data-share-channel="facebook" title="Share on Facebook">
                            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M22.675 0h-21.35c-.732 0-1.325.593-1.325 1.325v21.351c0 .731.593 1.324 1.325 1.324h11.495v-9.294h-3.128v-3.622h3.128v-2.671c0-3.1 1.893-4.788 4.659-4.788 1.325 0 2.463.099 2.795.143v3.24l-1.918.001c-1.504 0-1.795.715-1.795 1.763v2.313h3.587l-.467 3.622h-3.12v9.293h6.116c.73 0 1.323-.593 1.323-1.325v-21.35c0-.732-.593-1.325-1.325-1.325z"/></svg>
                            Facebook
                        </a>
                        <button type="button" class="share-btn copy-link-btn" data-share-track="{html.escape(f'p-{p["slug"]}'[:80], quote=True)}" data-share-channel="copy" title="Copy direct link">Copy Link</button>
                        <button type="button" class="share-btn native-share-btn" style="display:none;" title="More share options">Share&hellip;</button>
                    </div>
                </div>
            </article>
            {more_html}
        </div>
    </main>

    <div id="zoom-lightbox" class="zoom-lightbox" role="dialog" aria-modal="true" aria-label="Zoomed photo">
        <button type="button" class="zoom-close" id="zoom-close" aria-label="Close zoom">&times;</button>{nav_arrows_html}
        <img id="zoom-img" src="" alt="">
        <div id="zoom-caption" class="zoom-caption" dir="auto"></div>
    </div>

    <footer>
        <div class="container">
            <div class="social-links">
                <a href="https://x.com/qadduracartoon" target="_blank" rel="noopener" aria-label="X (Twitter)" title="X (Twitter)">
                    <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"/></svg>
                </a>
                <a href="https://www.instagram.com/ahmadqaddura2" target="_blank" rel="noopener" aria-label="Instagram" title="Instagram">
                    <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2.163c3.204 0 3.584.012 4.85.07 3.252.148 4.771 1.691 4.919 4.919.058 1.265.069 1.645.069 4.849 0 3.205-.012 3.584-.069 4.849-.149 3.225-1.664 4.771-4.919 4.919-1.266.058-1.644.07-4.85.07-3.204 0-3.584-.012-4.849-.07-3.26-.149-4.771-1.699-4.919-4.92-.058-1.265-.07-1.644-.07-4.849 0-3.204.013-3.583.07-4.849.149-3.227 1.664-4.771 4.919-4.919 1.266-.057 1.645-.069 4.849-.069zm0-2.163c-3.259 0-3.667.014-4.947.072-4.358.2-6.78 2.618-6.98 6.98-.059 1.281-.073 1.689-.073 4.948 0 3.259.014 3.668.072 4.948.2 4.358 2.618 6.78 6.98 6.98 1.281.058 1.689.072 4.948.072 3.259 0 3.668-.014 4.948-.072 4.354-.2 6.782-2.618 6.979-6.98.059-1.28.073-1.689.073-4.948 0-3.259-.014-3.667-.072-4.947-.196-4.354-2.617-6.78-6.979-6.98-1.281-.059-1.69-.073-4.949-.073zm0 5.838c-3.403 0-6.162 2.759-6.162 6.162s2.759 6.163 6.162 6.163 6.162-2.759 6.162-6.163c0-3.403-2.759-6.162-6.162-6.162zm0 10.162c-2.209 0-4-1.79-4-4 0-2.209 1.791-4 4-4s4 1.791 4 4c0 2.21-1.791 4-4 4zm6.406-11.845c-.796 0-1.441.645-1.441 1.44s.645 1.44 1.441 1.44c.795 0 1.439-.645 1.439-1.44s-.644-1.44-1.439-1.44z"/></svg>
                </a>
                <a href="https://www.facebook.com/cartoonistqaddura/" target="_blank" rel="noopener" aria-label="Facebook" title="Facebook">
                    <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M22.675 0h-21.35c-.732 0-1.325.593-1.325 1.325v21.351c0 .731.593 1.324 1.325 1.324h11.495v-9.294h-3.128v-3.622h3.128v-2.671c0-3.1 1.893-4.788 4.659-4.788 1.325 0 2.463.099 2.795.143v3.24l-1.918.001c-1.504 0-1.795.715-1.795 1.763v2.313h3.587l-.467 3.622h-3.12v9.293h6.116c.73 0 1.323-.593 1.323-1.325v-21.35c0-.732-.593-1.325-1.325-1.325z"/></svg>
                </a>
                <a href="https://www.youtube.com/@Cartoonist-Ahmad-Qaddura" target="_blank" rel="noopener" aria-label="YouTube" title="YouTube">
                    <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M23.498 6.186a3.016 3.016 0 0 0-2.122-2.136C19.505 3.545 12 3.545 12 3.545s-7.505 0-9.377.505A3.017 3.017 0 0 0 .502 6.186C0 8.07 0 12 0 12s0 3.93.502 5.814a3.016 3.016 0 0 0 2.122 2.136c1.871.505 9.376.505 9.376.505s7.505 0 9.377-.505a3.015 3.015 0 0 0 2.122-2.136C24 15.93 24 12 24 12s0-3.93-.502-5.814zM9.545 15.568V8.432L15.818 12l-6.273 3.568z"/></svg>
                </a>
            </div>
            <span dir="ltr" data-no-i18n>&copy; 2026 Ahmad Qaddura. All rights reserved.</span>
        </div>
    </footer>

    <script src="/stats.js"></script>
    <script>
        (function () {{
            const statsSlug = {json.dumps(f'p-{p["slug"]}'[:80])};
            const shareUrl = {json.dumps(canonical)};
            const shareTitle = {json.dumps(share_text)};
            const photos = {json.dumps(zoom_items, ensure_ascii=False)};

            document.querySelectorAll(".copy-link-btn").forEach(copyBtn => {{
                copyBtn.addEventListener("click", () => {{
                    const done = () => {{
                        copyBtn.classList.add("copied");
                        copyBtn.textContent = "Copied ✓";
                        setTimeout(() => {{
                            copyBtn.classList.remove("copied");
                            copyBtn.textContent = "Copy Link";
                        }}, 2200);
                    }};
                    if (navigator.clipboard && window.isSecureContext) {{
                        navigator.clipboard.writeText(shareUrl).then(done).catch(() => fallbackCopy(shareUrl, done));
                    }} else {{
                        fallbackCopy(shareUrl, done);
                    }}
                }});
            }});

            function fallbackCopy(text, cb) {{
                const ta = document.createElement("textarea");
                ta.value = text;
                ta.setAttribute("readonly", "");
                ta.style.position = "fixed";
                ta.style.left = "-9999px";
                document.body.appendChild(ta);
                ta.select();
                try {{ if (document.execCommand("copy")) cb(); }} catch (_) {{}}
                document.body.removeChild(ta);
            }}

            if (navigator.share) {{
                document.querySelectorAll(".native-share-btn").forEach(nativeBtn => {{
                    nativeBtn.style.display = "inline-flex";
                    nativeBtn.addEventListener("click", () => {{
                        navigator.share({{ title: shareTitle, url: shareUrl }})
                            .then(() => {{
                                if (window.CartoonStats) window.CartoonStats.recordShare(statsSlug, "native");
                            }})
                            .catch(() => {{}});
                    }});
                }});
            }}

            // Multi-photo Zoom Lightbox
            const box = document.getElementById("zoom-lightbox");
            const zImg = document.getElementById("zoom-img");
            const zCap = document.getElementById("zoom-caption");
            const closeBtn = document.getElementById("zoom-close");
            const prevBtn = document.getElementById("zoom-prev");
            const nextBtn = document.getElementById("zoom-next");
            let currentIdx = 0;

            function showPhoto(idx) {{
                if (!photos.length) return;
                currentIdx = (idx + photos.length) % photos.length;
                zImg.src = photos[currentIdx].src;
                zImg.alt = photos[currentIdx].caption || "";
                zCap.textContent = photos[currentIdx].caption || "";
            }}
            function openZoom(idx) {{
                showPhoto(idx);
                box.classList.add("open");
                document.body.style.overflow = "hidden";
            }}
            function closeZoom() {{
                box.classList.remove("open");
                document.body.style.overflow = "";
            }}

            document.querySelectorAll(".zoomable-photo").forEach((img) => {{
                const idx = Number(img.getAttribute("data-zoom-idx")) || 0;
                img.addEventListener("click", () => openZoom(idx));
                img.addEventListener("keydown", (e) => {{
                    if (e.key === "Enter" || e.key === " ") {{ e.preventDefault(); openZoom(idx); }}
                }});
            }});

            if (closeBtn) closeBtn.addEventListener("click", closeZoom);
            if (prevBtn) prevBtn.addEventListener("click", (e) => {{ e.stopPropagation(); showPhoto(currentIdx - 1); }});
            if (nextBtn) nextBtn.addEventListener("click", (e) => {{ e.stopPropagation(); showPhoto(currentIdx + 1); }});
            if (box) box.addEventListener("click", (e) => {{ if (e.target === box) closeZoom(); }});

            document.addEventListener("keydown", (e) => {{
                if (box && box.classList.contains("open")) {{
                    if (e.key === "Escape") closeZoom();
                    else if (e.key === "ArrowLeft" && photos.length > 1) showPhoto(currentIdx - 1);
                    else if (e.key === "ArrowRight" && photos.length > 1) showPhoto(currentIdx + 1);
                }}
            }});
        }})();
    </script>
    <!-- Cloudflare Web Analytics --><script type='module' src='https://static.cloudflareinsights.com/beacon.min.js' data-cf-beacon='{{"token": "d12ed25463bf4b4b93b94e63c3727be0"}}'></script><!-- End Cloudflare Web Analytics -->
</body>
</html>
'''


def write_sitemap(items, projects):
    urls = [
        (f"{SITE_URL}/", None, "weekly", "1.0"),
        (f"{SITE_URL}/gallery.html", None, "weekly", "0.9"),
        (f"{SITE_URL}/projects.html", None, "weekly", "0.85"),
        (f"{SITE_URL}/alqam-arabic.html", None, "weekly", "0.85"),
        (f"{SITE_URL}/alqam-english.html", None, "weekly", "0.85"),
        (f"{SITE_URL}/store.html", None, "monthly", "0.8"),
        (f"{SITE_URL}/about.html", None, "monthly", "0.8"),
    ]
    for c in items:
        urls.append((f"{SITE_URL}/{c['page']}", c["date"], "monthly", "0.7"))
    for p in projects:
        urls.append((f"{SITE_URL}/{p['page']}", p["date"] or None, "monthly", "0.7"))
    # Same pages in Arabic
    urls += [(loc.replace(f"{SITE_URL}/", f"{SITE_URL}/ar/", 1), lastmod, freq, prio) for loc, lastmod, freq, prio in list(urls)]

    lines = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for loc, lastmod, freq, prio in urls:
        lines.append("  <url>")
        lines.append(f"    <loc>{html.escape(loc)}</loc>")
        if lastmod:
            lines.append(f"    <lastmod>{lastmod}</lastmod>")
        lines.append(f"    <changefreq>{freq}</changefreq>")
        lines.append(f"    <priority>{prio}</priority>")
        lines.append("  </url>")
    lines.append("</urlset>")
    (ROOT / "sitemap.xml").write_text("\n".join(lines) + "\n", encoding="utf-8")


# ==========================================================
# Arabic version of the site (/ar/...)
# ==========================================================
AR_DIR = ROOT / "ar"
MONTHS_AR = {
    "01": "يناير", "02": "فبراير", "03": "مارس", "04": "أبريل",
    "05": "مايو", "06": "يونيو", "07": "يوليو", "08": "أغسطس",
    "09": "سبتمبر", "10": "أكتوبر", "11": "نوفمبر", "12": "ديسمبر",
}
# Hand-written pages that get an Arabic copy, with their Arabic description
AR_PAGES = {
    "index.html": "الموقع الرسمي ومعرض رسوم الكاريكاتير الصحفي لأحمد قدورة، رسام كاريكاتير فلسطيني سويدي مقيم في غوتنبرغ. رسوم سياسية وترخيص صحفي ومتجر رسمي.",
    "gallery.html": "المعرض الكامل لرسوم الكاريكاتير الصحفي والسياسي لأحمد قدورة: فلسطين وسوريا والسويد وقضايا العالم.",
    "projects.html": "الصحافة والكتب والمشاريع: منشورات ومشاركات رسام الكاريكاتير أحمد قدورة.",
    "alqam-arabic.html": "شاهد حلقات قناة علقم بالعربية، أفلام الكوميديا السوداء الصامتة، والريلز القصيرة لأحمد قدورة.",
    "alqam-english.html": "شاهد حلقات قناة Alqam English بالإنجليزية، أفلام الكوميديا السوداء الصامتة، والريلز القصيرة لأحمد قدورة.",
    "store.html": "تسوّق رسوم أحمد قدورة مطبوعة على الملابس والأكواب والملصقات، واحصل على تراخيص النشر للصحف والكتب والمؤسسات.",
    "about.html": "السيرة الذاتية والمنشورات والكتب ووسائل التواصل مع رسام الكاريكاتير الفلسطيني السويدي أحمد قدورة.",
    "cartoon.html": "",
}


def format_date_ar(d: str) -> str:
    parts = d.split("-")
    if len(parts) == 3:
        return f"{int(parts[2])} {MONTHS_AR.get(parts[1], parts[1])} {parts[0]}"
    if len(parts) == 2:
        return f"{MONTHS_AR.get(parts[1], parts[1])} {parts[0]}"
    return d


def load_ar_dictionary():
    """Read the English -> Arabic interface dictionary from i18n.js,
    so the site and the build share one list of translations."""
    src = (ROOT / "i18n.js").read_text(encoding="utf-8")
    start = src.index("var DICT = {")
    end = src.index("\n    };", start)
    pairs = re.findall(r'^\s*("(?:[^"\\]|\\.)*")\s*:\s*("(?:[^"\\]|\\.)*")', src[start:end], re.M)
    return {json.loads(k): json.loads(v) for k, v in pairs}


AR_DICT = None


def ar_text(text: str):
    key = re.sub(r"\s+", " ", text).strip()
    if not key:
        return None
    if key in AR_DICT:
        return AR_DICT[key]
    m = re.fullmatch(r"(.+) — Ahmad Qaddura", key)
    if m:
        first = AR_DICT.get(m.group(1), m.group(1))
        return f"{first} — {AR_DICT['Ahmad Qaddura']}"
    return None


def translate_static_html(doc: str) -> str:
    """Translate interface text in an HTML page using the shared dictionary.
    Script and style blocks are left alone."""
    # Elements marked data-no-i18n (the name in the header) stay as written
    kept = []

    def keep(m):
        kept.append(m.group(0))
        return f"\x00KEEP{len(kept) - 1}\x00"

    doc = re.sub(r"<(\w+)\b[^>]*\bdata-no-i18n\b[^>]*>[\s\S]*?</\1>", keep, doc)
    out = []
    for chunk in re.split(r"(<script\b[\s\S]*?</script>|<style\b[\s\S]*?</style>)", doc):
        if chunk.startswith("<script") or chunk.startswith("<style"):
            out.append(chunk)
            continue

        def text_sub(m):
            raw = html.unescape(m.group(1))
            t = ar_text(raw)
            if t is None:
                return m.group(0)
            lead = re.match(r"\s*", raw).group(0)
            trail = re.search(r"\s*$", raw).group(0)
            return ">" + lead + html.escape(t, quote=False) + trail + "<"

        def attr_sub(m):
            raw = html.unescape(m.group(2))
            t = ar_text(raw)
            if t is None:
                return m.group(0)
            return f'{m.group(1)}="{html.escape(t, quote=True)}"'

        chunk = re.sub(r">([^<>]+)<", text_sub, chunk)
        chunk = re.sub(r'\b(placeholder|aria-label|title|alt)="([^"]*)"', attr_sub, chunk)
        out.append(chunk)
    return re.sub(r"\x00KEEP(\d+)\x00", lambda m: kept[int(m.group(1))], "".join(out))


def alternates_html(en_url: str, ar_url: str) -> str:
    return (
        f'\n    <link rel="alternate" hreflang="en" href="{en_url}">'
        f'\n    <link rel="alternate" hreflang="ar" href="{ar_url}">'
        f'\n    <link rel="alternate" hreflang="x-default" href="{en_url}">'
    )


def add_alternates(doc: str, en_url: str, ar_url: str) -> str:
    doc = re.sub(r'\n\s*<link rel="alternate" hreflang="[^"]*" href="[^"]*">', "", doc)
    return re.sub(r'(<link rel="canonical" href="[^"]*">)', lambda m: m.group(1) + alternates_html(en_url, ar_url), doc, count=1)


def set_meta(doc: str, attr: str, name: str, value: str) -> str:
    pattern = rf'(<meta {attr}="{re.escape(name)}" content=")[^"]*(")'
    return re.sub(pattern, lambda m: m.group(1) + html.escape(value, quote=True) + m.group(2), doc, count=1)


AR_FONTS = '<link href="https://fonts.googleapis.com/css2?family=Markazi+Text:wght@400;500;600;700&display=swap" rel="stylesheet">'


def arabize(doc: str, en_url: str, ar_url: str, title: str = None, description: str = None) -> str:
    """Turn a rendered English page into its Arabic page."""
    doc = doc.replace('<html lang="en">', '<html lang="ar" dir="rtl" class="lang-ar">', 1)
    # Content shown only in English is dropped from the Arabic page
    doc = re.sub(r'<div class="[^"]*\bonly-en\b[^"]*"[^>]*>[\s\S]*?</div>\n?', "", doc)
    doc = re.sub(r'(<link rel="canonical" href=")[^"]*(")', lambda m: m.group(1) + ar_url + m.group(2), doc, count=1)
    doc = set_meta(doc, "property", "og:url", ar_url)
    doc = add_alternates(doc, en_url, ar_url)
    if title:
        doc = re.sub(r"<title>[^<]*</title>", lambda m: f"<title>{html.escape(title, quote=False)}</title>", doc, count=1)
        doc = set_meta(doc, "property", "og:title", title)
        doc = set_meta(doc, "name", "twitter:title", title)
    if description:
        doc = set_meta(doc, "name", "description", description)
        doc = set_meta(doc, "property", "og:description", description)
        doc = set_meta(doc, "name", "twitter:description", description)
    if 'property="og:locale"' not in doc:
        doc = re.sub(r'(<meta property="og:type"[^>]*>)', r'\1\n    <meta property="og:locale" content="ar_AR">', doc, count=1)
    doc = doc.replace('<link rel="stylesheet" href="/style.css', AR_FONTS + '\n    <link rel="stylesheet" href="/style.css', 1)
    return translate_static_html(doc)


def localize_cartoon(c):
    """Copy of a cartoon with its Arabic text in the main fields."""
    return dict(
        c,
        title=c.get("title_ar") or c["title"],
        desc=c.get("desc_ar") or c["desc"],
        tags=c.get("tags_ar") or c["tags"],
        title_ar="", desc_ar="", tags_ar=[],
    )


def localize_project(p):
    blocks = []
    for blk in p["blocks"]:
        b = dict(blk)
        if b["type"] in ("text", "heading"):
            b["text"] = b.get("text_ar") or b["text"]
        elif b["type"] == "image":
            b["caption_en"] = b.get("caption", "")
            b["caption"] = b.get("caption_ar") or b.get("caption", "")
        blocks.append(b)
    return dict(
        p,
        title=p.get("title_ar") or p["title"],
        outlet=p.get("outlet_ar") or p["outlet"],
        summary=p.get("summary_ar") or p["summary"],
        externalLabel=p.get("externalLabel_ar") or p["externalLabel"],
        blocks=blocks,
    )


def write_arabic_site(items, projects):
    global AR_DICT
    AR_DICT = load_ar_dictionary()
    AR_DIR.mkdir(exist_ok=True)

    # Hand-written pages
    for name, desc in AR_PAGES.items():
        src = ROOT / name
        if not src.is_file():
            continue
        doc = src.read_text(encoding="utf-8")
        en_path = "" if name == "index.html" else name
        en_url = f"{SITE_URL}/{en_path}"
        ar_url = f"{SITE_URL}/ar/{en_path}"
        title = ar_text(html.unescape(re.search(r"<title>([^<]*)</title>", doc).group(1)))
        if name == "index.html":
            title = f"{AR_DICT['Ahmad Qaddura']} — {AR_DICT['Editorial Cartoonist & Satirical Illustrator']}"
        # The English page links to its Arabic page (and back)
        with_alt = add_alternates(doc, en_url, ar_url)
        if with_alt != doc:
            src.write_text(with_alt, encoding="utf-8")
        out = arabize(with_alt, en_url, ar_url, title=title, description=desc or None)
        (AR_DIR / name).write_text(out, encoding="utf-8")

    # Cartoon pages
    ar_c = AR_DIR / "c"
    ar_c.mkdir(exist_ok=True)
    local_items = [localize_cartoon(c) for c in items]
    expected = set()
    for idx, c in enumerate(local_items):
        fname = f"{c['slug']}.html"
        expected.add(fname)
        doc = render_cartoon_page(local_items, idx, lang="ar")
        en_url = f"{SITE_URL}/{c['page']}"
        ar_url = f"{SITE_URL}/ar/{c['page']}"
        (ar_c / fname).write_text(arabize(doc, en_url, ar_url), encoding="utf-8")
    for existing in ar_c.glob("*.html"):
        if existing.name not in expected:
            existing.unlink()

    # Press & Projects pages
    ar_p = AR_DIR / "p"
    expected = set()
    if projects:
        ar_p.mkdir(exist_ok=True)
        local_projects = [localize_project(p) for p in projects]
        for idx, p in enumerate(local_projects):
            fname = f"{p['slug']}.html"
            expected.add(fname)
            doc = render_project_page(local_projects, idx, lang="ar")
            en_url = f"{SITE_URL}/{p['page']}"
            ar_url = f"{SITE_URL}/ar/{p['page']}"
            (ar_p / fname).write_text(arabize(doc, en_url, ar_url), encoding="utf-8")
    if ar_p.is_dir():
        for existing in ar_p.glob("*.html"):
            if existing.name not in expected:
                existing.unlink()


def main():
    items = load_cartoons()
    make_thumbnails(items)

    # Write cartoons.json
    (ROOT / "cartoons.json").write_text(
        json.dumps(items, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    # Write static pages c/<slug>.html and clean stale files
    OUT_DIR.mkdir(exist_ok=True)
    expected_files = set()
    for idx, c in enumerate(items):
        fname = f"{c['slug']}.html"
        expected_files.add(fname)
        page = render_cartoon_page(items, idx)
        page = add_alternates(page, f"{SITE_URL}/{c['page']}", f"{SITE_URL}/ar/{c['page']}")
        (OUT_DIR / fname).write_text(page, encoding="utf-8")

    for existing in OUT_DIR.glob("*.html"):
        if existing.name not in expected_files:
            existing.unlink()

    # Load Press & Projects and write projects.json + p/<slug>.html
    projects = load_projects()
    projects_public = [
        {
            "slug": p["slug"],
            "category": p["category"],
            "title": p["title"],
            "outlet": p["outlet"],
            "date": p["date"],
            "summary": p["summary"],
            "cover": p["cover"],
            "width": p["width"],
            "height": p["height"],
            "externalUrl": p["externalUrl"],
            "externalLabel": p["externalLabel"],
            "title_ar": p["title_ar"],
            "outlet_ar": p["outlet_ar"],
            "summary_ar": p["summary_ar"],
            "externalLabel_ar": p["externalLabel_ar"],
            "photoCount": p["photoCount"],
            "page": p["page"],
        }
        for p in projects
    ]
    (ROOT / "projects.json").write_text(
        json.dumps(projects_public, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    if projects:
        PROJECTS_OUT_DIR.mkdir(exist_ok=True)
        expected_p = set()
        for idx, p in enumerate(projects):
            fname = f"{p['slug']}.html"
            expected_p.add(fname)
            page = render_project_page(projects, idx)
            page = add_alternates(page, f"{SITE_URL}/{p['page']}", f"{SITE_URL}/ar/{p['page']}")
            (PROJECTS_OUT_DIR / fname).write_text(page, encoding="utf-8")
        for existing in PROJECTS_OUT_DIR.glob("*.html"):
            if existing.name not in expected_p:
                existing.unlink()
    elif PROJECTS_OUT_DIR.exists():
        for existing in PROJECTS_OUT_DIR.glob("*.html"):
            existing.unlink()

    # Arabic pages under ar/
    write_arabic_site(items, projects)

    # Update sitemap.xml
    write_sitemap(items, projects)
    print(f"Built catalog for {len(items)} cartoons and {len(projects)} press/projects: cartoons.json, projects.json, c/*.html, p/*.html, ar/, sitemap.xml")


if __name__ == "__main__":
    main()
