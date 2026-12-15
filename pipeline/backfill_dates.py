"""youtube/data/videos.json에서 date가 비어 있는 영상들의 실제 유튜브 게시일(YYYY-MM-DD)을
YouTube 페이지 메타데이터에서 병렬로 조회해 채워 넣는다."""
import concurrent.futures
import json
import re
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "youtube" / "data" / "videos.json"

DATE_PATTERNS = [
    re.compile(r'"publishDate":"(\d{4}-\d{2}-\d{2})'),
    re.compile(r'"uploadDate":"(\d{4}-\d{2}-\d{2})'),
    re.compile(r'itemprop="datePublished"\s+content="(\d{4}-\d{2}-\d{2})'),
    re.compile(r'itemprop="uploadDate"\s+content="(\d{4}-\d{2}-\d{2})'),
]


def fetch_date(vid):
    url = "https://www.youtube.com/watch?v=" + vid
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
            "Accept-Language": "ko-KR,ko;q=0.9",
        },
    )
    try:
        time.sleep(0.25)
        with urllib.request.urlopen(req, timeout=10) as resp:
            html = resp.read().decode("utf-8", errors="ignore")
    except Exception:
        return vid, ""
    for pat in DATE_PATTERNS:
        m = pat.search(html)
        if m:
            return vid, m.group(1)
    return vid, ""


def main():
    items = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    missing_vids = sorted(set(
        it["video_id"] for it in items
        if not it.get("date") and it.get("video_id")
    ))
    print("Missing date unique video_ids:", len(missing_vids))
    if not missing_vids:
        return

    found = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        for idx, (vid, dt) in enumerate(ex.map(fetch_date, missing_vids), 1):
            if dt:
                found[vid] = dt
            if idx % 200 == 0 or idx == len(missing_vids):
                print("  progress: %d/%d (found=%d)" % (idx, len(missing_vids), len(found)))

    updated = 0
    for it in items:
        if not it.get("date") and it.get("video_id") in found:
            it["date"] = found[it["video_id"]]
            updated += 1

    DATA_PATH.write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")
    still_missing = sum(1 for it in items if not it.get("date"))
    print("DONE: updated=%d, still_missing=%d" % (updated, still_missing))


if __name__ == "__main__":
    main()
