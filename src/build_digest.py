from __future__ import annotations

import datetime as dt
import json
from pathlib import Path


def latest_mapped(mapped_dir: Path) -> Path:
    files = sorted(mapped_dir.glob("mapped_*.jsonl"))
    if not files:
        raise FileNotFoundError(f"No mapped_*.jsonl found in {mapped_dir}")
    return files[-1]


def main(per_lecture: int = 2, max_total: int = 10) -> None:
    mapped_path = latest_mapped(Path("data/mapped"))
    items = [
        json.loads(line)
        for line in mapped_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]

    # 紐づきスコアが高い順 → 公開日（あれば）新しい順に並べる
    def sort_key(x: dict) -> tuple:
        top_score = x["matched_lectures"][0]["score"] if x.get("matched_lectures") else 0
        pub = x.get("published_at") or x.get("published") or ""
        return (-top_score, pub)

    matched = [x for x in items if x.get("matched_lectures")]
    matched.sort(key=sort_key)

    selected: list[dict] = []
    seen_urls: set[str] = set()
    lec_counts: dict[int, int] = {}

    for item in matched:
        url = item.get("url") or item.get("link") or ""
        if not url or url in seen_urls:
            continue
        top_lec = item["matched_lectures"][0]["lecture_no"]
        if lec_counts.get(top_lec, 0) >= per_lecture:
            continue

        seen_urls.add(url)
        lec_counts[top_lec] = lec_counts.get(top_lec, 0) + 1
        selected.append({
            "lecture_no": top_lec,
            "lecture_title": item["matched_lectures"][0]["title"],
            "score": item["matched_lectures"][0]["score"],
            "matched_keywords": item["matched_lectures"][0]["matched_keywords"],
            "title": item.get("title", ""),
            "url": url,
            "source": item.get("source", ""),
            "summary": (item.get("summary_snippet") or "")[:200].replace("\n", " ").strip(),
        })
        if len(selected) >= max_total:
            break

    out_dir = Path("data/digest")
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    md_path = out_dir / f"digest_{stamp}.md"

    lines = [f"# AIE2026 ニュースダイジェスト ({stamp})", ""]
    for s in selected:
        kw = ", ".join(s["matched_keywords"])
        lines.append(f"## [Lecture {s['lecture_no']:02d}] {s['title']}")
        lines.append(f"- 出典: {s['url']} (score={s['score']}, keywords={kw})")
        if s["summary"]:
            lines.append(f"- 要約: {s['summary']}...")
        lines.append("")

    md_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Selected {len(selected)} items -> {md_path}")
    print("\n".join(lines[:30]))


if __name__ == "__main__":
    main()
