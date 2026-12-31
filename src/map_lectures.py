from __future__ import annotations

import datetime as dt
import json
from pathlib import Path


def latest_snapshot(snapshot_dir: Path) -> Path:
    files = sorted(snapshot_dir.glob("snapshot_*.jsonl"))
    if not files:
        raise FileNotFoundError(f"No snapshot_*.jsonl found in {snapshot_dir}")
    return files[-1]


def score_item(item: dict, lectures: list[dict], top_k: int = 3) -> list[dict]:
    text = f"{item.get('title', '')} {item.get('summary_snippet', '')}".lower()
    scored: list[dict] = []
    for lec in lectures:
        hits = [kw for kw in lec.get("keywords", []) if kw.lower() in text]
        if hits:
            scored.append({
                "lecture_no": lec["lecture_no"],
                "title": lec["title"],
                "score": len(hits),
                "matched_keywords": hits,
            })
    scored.sort(key=lambda x: (-x["score"], x["lecture_no"]))
    return scored[:top_k]


def main() -> None:
    lectures = json.loads(Path("config/lectures.json").read_text(encoding="utf-8"))
    snap_path = latest_snapshot(Path("data/snapshots"))
    out_dir = Path("data/mapped")
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    out_path = out_dir / f"mapped_{stamp}.jsonl"

    total = 0
    matched_items = 0
    with snap_path.open("r", encoding="utf-8") as fin, out_path.open("w", encoding="utf-8") as fout:
        for line in fin:
            if not line.strip():
                continue
            total += 1
            item = json.loads(line)
            matches = score_item(item, lectures)
            if matches:
                matched_items += 1
            item["matched_lectures"] = matches
            fout.write(json.dumps(item, ensure_ascii=False) + "\n")

    print(f"Input: {snap_path} ({total} items)")
    print(f"Matched >=1 lecture: {matched_items} items")
    print(f"Output: {out_path}")


if __name__ == "__main__":
    main()
