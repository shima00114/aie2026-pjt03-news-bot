from __future__ import annotations

import os
import sys
import urllib.request
import json
from pathlib import Path


def latest_digest(digest_dir: Path) -> Path:
    files = sorted(digest_dir.glob("digest_*.md"))
    if not files:
        raise FileNotFoundError(f"No digest_*.md found in {digest_dir}")
    return files[-1]


def main() -> None:
    md_path = latest_digest(Path("data/digest"))
    text = md_path.read_text(encoding="utf-8")

    # Slack の 1 メッセージ上限対策（約3,000〜4,000文字に丸める）
    if len(text) > 3800:
        text = text[:3800] + "\n...(truncated)"

    webhook_url = os.environ.get("SLACK_WEBHOOK_URL", "").strip()
    if not webhook_url:
        print(f"[DRY RUN] SLACK_WEBHOOK_URL not set. Preview of {md_path}:\n")
        print(text)
        return

    payload = json.dumps({"text": text}).encode("utf-8")
    req = urllib.request.Request(
        webhook_url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        print(f"Sent {md_path} -> HTTP {resp.status}")


if __name__ == "__main__":
    main()
