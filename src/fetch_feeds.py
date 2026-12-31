from __future__ import annotations

import datetime as dt
import hashlib
import html
import json
from pathlib import Path
import re
import urllib.request
import xml.etree.ElementTree as ET

DEFAULT_FEEDS = [
    "https://huggingface.co/blog/feed.xml",
    "https://openai.com/news/rss.xml",
    "https://rss.arxiv.org/rss/cs.AI",
    "https://deepmind.google/blog/feed/basic/",
    "https://aws.amazon.com/blogs/machine-learning/feed/",
    "https://techcrunch.com/category/artificial-intelligence/feed/",
    "https://rsshub.bestblogs.dev/anthropic/news",
]

TAG_RE = re.compile(r"<[^>]+>")


def clean_text(raw: str) -> str:
    text = html.unescape(raw or "")
    text = TAG_RE.sub(" ", text)
    return re.sub(r"\s+", " ", text).strip()


def ensure_feeds_file(path: Path) -> list[str]:
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        header = "# AIE 2026 PJT03 candidate RSS/Atom feeds (verify ToS before production)\n"
        path.write_text(header + "\n".join(DEFAULT_FEEDS) + "\n", encoding="utf-8")
    return [
        line.strip()
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]


def fetch_feed(url: str, timeout: int = 20) -> bytes:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "AIE2026-PJT03-Fetcher/0.2 (+evaluation)",
            "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml, */*",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def parse_items(xml_bytes: bytes, source_url: str) -> list[dict]:
    root = ET.fromstring(xml_bytes)
    items: list[dict] = []

    for item in root.findall(".//item"):
        title = clean_text(item.findtext("title") or "")
        link = (item.findtext("link") or "").strip()
        pub_date = clean_text(item.findtext("pubDate") or "")
        desc = clean_text(item.findtext("description") or "")
        key = link or f"{source_url}|{title}"
        items.append({
            "id": hashlib.sha256(key.encode("utf-8")).hexdigest()[:16],
            "source_url": source_url,
            "title": title,
            "link": link,
            "published_at": pub_date,
            "summary_snippet": desc[:300],
        })

    ns = {"atom": "http://www.w3.org/2005/Atom"}
    for entry in root.findall(".//atom:entry", ns):
        title = clean_text(entry.findtext("atom:title", default="", namespaces=ns) or "")
        link_el = entry.find("atom:link", ns)
        link = (link_el.attrib.get("href", "") if link_el is not None else "").strip()
        updated = clean_text(
            entry.findtext("atom:updated", default="", namespaces=ns)
            or entry.findtext("atom:published", default="", namespaces=ns)
            or ""
        )
        summary = clean_text(
            entry.findtext("atom:summary", default="", namespaces=ns)
            or entry.findtext("atom:content", default="", namespaces=ns)
            or ""
        )
        key = link or f"{source_url}|{title}"
        items.append({
            "id": hashlib.sha256(key.encode("utf-8")).hexdigest()[:16],
            "source_url": source_url,
            "title": title,
            "link": link,
            "published_at": updated,
            "summary_snippet": summary[:300],
        })

    return items


def main() -> None:
    feeds_path = Path("config/feeds.txt")
    out_dir = Path("data/snapshots")
    out_dir.mkdir(parents=True, exist_ok=True)

    urls = ensure_feeds_file(feeds_path)
    fetched_at = dt.datetime.now(dt.timezone.utc).isoformat()
    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    out_file = out_dir / f"snapshot_{stamp}.jsonl"
    log_file = out_dir / f"fetch_log_{stamp}.json"

    seen_ids: set[str] = set()
    saved_count = 0
    logs: list[dict] = []

    with out_file.open("w", encoding="utf-8") as f:
        for url in urls:
            try:
                raw = fetch_feed(url)
                entries = parse_items(raw, url)
                added = 0
                for e in entries:
                    if e["id"] in seen_ids:
                        continue
                    seen_ids.add(e["id"])
                    e["fetched_at"] = fetched_at
                    f.write(json.dumps(e, ensure_ascii=False) + "\n")
                    added += 1
                    saved_count += 1
                logs.append({"url": url, "status": "ok", "parsed": len(entries), "added": added})
                print(f"[OK] added={added:3d} / parsed={len(entries):3d} <- {url}")
            except Exception as exc:
                logs.append({"url": url, "status": "error", "error": str(exc)})
                print(f"[ERR] {url} :: {exc}")

    log_file.write_text(json.dumps(logs, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved {saved_count} unique items -> {out_file}")
    print(f"Saved fetch log -> {log_file}")


if __name__ == "__main__":
    main()
