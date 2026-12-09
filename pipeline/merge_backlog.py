"""병렬 요약 결과(라이브 7편 + 숏츠 503건)와 신규 채널(차병원·미희TV)을
youtube/data/videos.json에 안전하게 병합하고 검증한다."""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from validate import validate

ROOT = Path(__file__).resolve().parent.parent
CFG_PATH = ROOT / "pipeline" / "channels.json"
DATA_PATH = ROOT / "youtube" / "data" / "videos.json"
WORK = ROOT / "data" / "work"
LIVE_OUT = WORK / "live_results"
SHORT_OUT = WORK / "short_results"
NEW_CH_PATH = WORK / "new_channels_filtered.json"


def main():
    cfg = json.loads(CFG_PATH.read_text(encoding="utf-8"))
    categories = set(cfg["categories"])
    items = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    by_id = {it["id"]: it for it in items}
    existing_ids = set(by_id.keys())
    existing_vids = set(it.get("video_id") for it in items if it.get("video_id"))

    # 1. 숏츠 요약 반영
    short_updated = 0
    for bp in sorted(SHORT_OUT.glob("batch_*.json")):
        res = json.loads(bp.read_text(encoding="utf-8"))
        for row in res.get("items", []):
            it = by_id.get(row.get("id"))
            if not it:
                continue
            summary = (row.get("summary") or "").strip()
            summary = re.sub(r"^\[[^\]]+\]\s*", "", summary)
            if summary:
                it["summary"] = summary
                it["low_info"] = bool(row.get("low_info"))
                short_updated += 1

    # 2. 과거 라이브 7편 Q&A 추가
    live_added = []
    for lp in sorted(LIVE_OUT.glob("*.json"), reverse=True):
        # 파일명 형식: YYYY-MM-DD_VIDEOID.json
        stem = lp.stem
        date, vid = stem.split("_", 1)
        if vid in existing_vids:
            continue
        res = json.loads(lp.read_text(encoding="utf-8"))
        for idx, qa in enumerate(res.get("items", []), 1):
            title = (qa.get("title") or "").strip()
            summary = (qa.get("summary") or "").strip()
            if not title or not summary:
                continue
            sec = max(0, int(qa.get("start_sec") or 0))
            nid = "yt_%s_%d" % (vid, sec)
            if nid in existing_ids:
                nid = "%s_%d" % (nid, idx)
            existing_ids.add(nid)
            cat = qa.get("category")
            if cat not in categories:
                cat = "시술 일반·성공률"
            live_added.append({
                "id": nid,
                "legacy_id": "",
                "kind": "live",
                "channel": "우리동네 난임전문의이재호",
                "category": cat,
                "tags": [],
                "title": title,
                "summary": summary,
                "views": None,
                "video_id": vid,
                "start_sec": sec,
                "date": date,
                "playlists": [],
                "low_info": bool(qa.get("low_info")),
                "status": "published",
            })
        existing_vids.add(vid)

    # 3. 신규 채널(차병원 · 행복한기다림 미희TV) 추가
    ch_added = []
    if NEW_CH_PATH.exists():
        for row in json.loads(NEW_CH_PATH.read_text(encoding="utf-8")):
            if row["id"] in existing_ids or (row.get("video_id") and row["video_id"] in existing_vids):
                continue
            existing_ids.add(row["id"])
            if row.get("video_id"):
                existing_vids.add(row["video_id"])
            ch_added.append(row)

    # 라이브 기존 항목 바로 뒤에 과거 라이브 7편 배치, 신규 채널은 맨 뒤 배치
    first_non_live = next((i for i, x in enumerate(items) if x["kind"] != "live"), len(items))
    merged = items[:first_non_live] + live_added + items[first_non_live:] + ch_added

    errors = validate(merged, categories)
    if errors:
        print("VALIDATION FAILED:")
        print("\n".join(errors[:20]))
        sys.exit(1)

    DATA_PATH.write_text(json.dumps(merged, ensure_ascii=False, indent=1), encoding="utf-8")
    print("MERGE OK!")
    print("  숏츠 요약 채움: %d건" % short_updated)
    print("  과거 라이브 7편 Q&A 추가: %d건" % len(live_added))
    print("  신규 채널(차병원·미희TV) 추가: %d건" % len(ch_added))
    print("  전체 합계: %d건" % len(merged))


if __name__ == "__main__":
    main()
