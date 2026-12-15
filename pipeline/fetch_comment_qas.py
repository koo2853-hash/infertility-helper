"""이재호 교수님 긴 영상에서 원장님(채널 주인)이 직접 답글을 단 댓글 Q&A와
고정 댓글(Pinned)만 선별해 youtube/data/videos.json의 comment_qas 필드에 저장한다."""
import concurrent.futures
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "youtube" / "data" / "videos.json"
YTDLP = str(Path.home() / "Desktop" / "자막" / "yt-dlp")


def clean_comment(text):
    text = re.sub(r"@[\w.\-가-힣]+\s*", "", text or "")
    text = re.sub(r"\s+", " ", text).strip()
    return text


def fetch_video_comment_qas(vid):
    cmd = [
        YTDLP, "--no-warnings", "--skip-download",
        "--write-comments", "--dump-single-json",
        "--extractor-args", "youtube:lang=ko;max_comments=150,all,100,20",
        "https://www.youtube.com/watch?v=" + vid,
    ]
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=45)
    if p.returncode != 0 or not p.stdout.strip():
        return vid, []
    try:
        m = json.loads(p.stdout)
    except Exception:
        return vid, []

    comments = m.get("comments") or []
    by_id = {c.get("id"): c for c in comments if c.get("id")}
    qas = []
    seen_q = set()

    # 1. 고정 댓글 중 채널 주인이 쓴 보충 설명
    for c in comments:
        if c.get("is_pinned") and c.get("author_is_uploader") and c.get("parent") == "root":
            txt = clean_comment(c.get("text"))
            if len(txt) >= 15:
                qas.append({"q": "고정 댓글 안내", "a": txt[:600]})

    # 2. 시청자 질문에 채널 주인(원장님)이 직접 단 답글
    for c in comments:
        if not c.get("author_is_uploader"):
            continue
        parent_id = c.get("parent")
        if not parent_id or parent_id == "root":
            continue
        parent = by_id.get(parent_id)
        if not parent or parent.get("author_is_uploader"):
            continue
        q_txt = clean_comment(parent.get("text"))
        a_txt = clean_comment(c.get("text"))
        # 단순 감사/짧은 인사 제외
        if len(q_txt) < 10 or len(a_txt) < 12:
            continue
        if q_txt in seen_q:
            continue
        seen_q.add(q_txt)
        qas.append({"q": q_txt[:350], "a": a_txt[:600]})

    return vid, qas


def main():
    items = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    target_vids = sorted(set(
        it["video_id"] for it in items
        if it.get("kind") == "video"
        and "이재호" in (it.get("channel") or "")
        and it.get("video_id")
    ))
    print("Target long videos (이재호):", len(target_vids))

    results = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        for idx, (vid, qas) in enumerate(ex.map(fetch_video_comment_qas, target_vids), 1):
            if qas:
                results[vid] = qas
            if idx % 15 == 0 or idx == len(target_vids):
                print("  progress: %d/%d (with_qas=%d, total_qas=%d)" % (
                    idx, len(target_vids), len(results), sum(len(v) for v in results.values())
                ))

    updated_videos = 0
    total_qas = 0
    for it in items:
        vid = it.get("video_id")
        if it.get("kind") == "video" and vid in results:
            it["comment_qas"] = results[vid]
            updated_videos += 1
            total_qas += len(results[vid])

    DATA_PATH.write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")
    print("DONE: updated_videos=%d, total_comment_qas=%d" % (updated_videos, total_qas))


if __name__ == "__main__":
    main()
