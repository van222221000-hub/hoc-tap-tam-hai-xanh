#!/usr/bin/env python3
import email.utils, html, json, os, re, urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta

VN_TZ = timezone(timedelta(hours=7))
FEEDS = [
    ("thanhnien", "edu", "https://thanhnien.vn/rss/giao-duc.rss"),
    ("thanhnien", "all", "https://thanhnien.vn/rss/home.rss"),
    ("tuoitre", "edu", "https://tuoitre.vn/rss/giao-duc.rss"),
    ("tuoitre", "all", "https://tuoitre.vn/rss/tin-moi-nhat.rss"),
    ("cand", "edu", "https://news.google.com/rss/search?q=site:cand.vn+gi%C3%A1o+d%E1%BB%A5c&hl=vi&gl=VN&ceid=VN:vi"),
    ("cand", "all", "https://news.google.com/rss/search?q=site:cand.vn&hl=vi&gl=VN&ceid=VN:vi"),
]

def strip_html(raw):
    text = html.unescape(raw or "")
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()

def parse_pub_date(raw_date):
    try:
        dt = email.utils.parsedate_to_datetime(raw_date)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        dt_vn = dt.astimezone(VN_TZ)
        return int(dt_vn.timestamp() * 1000), dt_vn.strftime("%d/%m/%Y %H:%M")
    except Exception:
        now_vn = datetime.now(VN_TZ)
        return int(now_vn.timestamp() * 1000), now_vn.strftime("%d/%m/%Y %H:%M")

def fetch_feed(source, category, url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    items = []
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            root = ET.fromstring(resp.read())
        for idx, item in enumerate(root.findall(".//item")[:8]):
            title = strip_html(item.findtext("title", ""))
            title = re.sub(r"\s*-\s*Báo Công an Nhân dân.*$", "", title, flags=re.IGNORECASE).strip()
            link = (item.findtext("link", "") or "").strip()
            desc = strip_html(item.findtext("description", ""))[:240]
            ts, pub_str = parse_pub_date(item.findtext("pubDate", ""))
            if title and link:
                items.append({
                    "id": f"gh-{source}-{category}-{idx}-{ts}",
                    "source": source, "category": category, "title": title,
                    "summary": desc or "Nhấn để đọc toàn văn bài viết tại báo gốc.",
                    "url": link, "pubDate": pub_str, "timestamp": ts, "isLive": True,
                })
    except Exception as exc:
        print(f"[WARN] {url}: {exc}")
    return items

def main():
    all_items = [x for s, c, u in FEEDS for x in fetch_feed(s, c, u)]
    if not all_items:
        return
    all_items.sort(key=lambda x: x["timestamp"], reverse=True)
    seen, unique = set(), []
    for art in all_items:
        k = art["title"].lower().strip()
        if k not in seen:
            seen.add(k)
            unique.append(art)
    now_vn = datetime.now(VN_TZ)
    payload = {
        "updatedAt": now_vn.strftime("%H:%M:%S — %d/%m/%Y"),
        "updatedTimestamp": int(now_vn.timestamp() * 1000),
        "articles": unique[:36],
    }
    out_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "news.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    main()
