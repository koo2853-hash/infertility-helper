"""Claude 아티팩트에서 내보낸 750건(data/raw/legacy_750.json)을 새 규격으로 변환한다.

- 고정 ID: short → yt_{video_id}, live/video → yt_{video_id}_{start_sec}
  (video_id가 없으면 legacy id 유지)
- legacy_id 보존(이전 즐겨찾기 호환)
- status: published (기존 데이터는 이미 검수됨)
- 결과: youtube/data/videos.json
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "raw" / "legacy_750.json"
DST = ROOT / "youtube" / "data" / "videos.json"

CATEGORIES = [
    "시술 일반·성공률", "PGT·배아·배양", "이식 후·착상", "임신 초기·유산·출혈",
    "나팔관·자궁외임신", "난소기능·AMH·난자 질", "다낭성·배란유도", "자궁·내막 질환·시술",
    "남성 난임·정자", "약물·주사·보조제", "자극법·채취·주기", "부부관계·생활습관",
    "반복 실패·검사·결정", "기형·태아검사·출산", "심리",
]
KINDS = {"short", "live", "video"}


def make_id(it):
    vid = it.get("video_id") or ""
    if not vid:
        return "legacy_" + it["id"]
    if it["kind"] == "short":
        return "yt_" + vid
    return "yt_%s_%d" % (vid, int(it.get("start_sec") or 0))


def main():
    items = json.loads(SRC.read_text(encoding="utf-8"))
    out, seen, errors = [], set(), []
    for it in items:
        nid = make_id(it)
        if nid in seen:
            nid = nid + "_" + it["id"]
        seen.add(nid)
        if it["kind"] not in KINDS:
            errors.append("%s: kind %s" % (it["id"], it["kind"]))
        if it["category"] not in CATEGORIES:
            errors.append("%s: category %s" % (it["id"], it["category"]))
        if not it.get("title"):
            errors.append("%s: no title" % it["id"])
        date = (it.get("date") or "").split(" ")[0]
        out.append({
            "id": nid,
            "legacy_id": it["id"],
            "kind": it["kind"],
            "channel": it["channel"],
            "category": it["category"],
            "tags": [],
            "title": it["title"].strip(),
            "summary": (it.get("summary") or "").strip(),
            "views": it.get("views"),
            "video_id": it.get("video_id") or "",
            "start_sec": int(it.get("start_sec") or 0),
            "date": date,
            "playlists": it.get("playlists") or [],
            "low_info": bool(it.get("low_info")),
            "status": "published",
        })
    if errors:
        print("\n".join(errors))
        sys.exit(1)
    DST.parent.mkdir(parents=True, exist_ok=True)
    DST.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    json.loads(DST.read_text(encoding="utf-8"))  # 문법 재검증
    print("OK %d건 → %s" % (len(out), DST))


if __name__ == "__main__":
    main()
