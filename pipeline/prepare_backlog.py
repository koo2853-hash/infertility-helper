"""~/Desktop/자막 (라이브 7편) 및 ~/Desktop/쇼츠자막 (503편)을
작업용 텍스트/배치 JSON으로 정리한다."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "youtube" / "data" / "videos.json"
WORK = ROOT / "data" / "work"
LIVE_DIR = Path.home() / "Desktop" / "자막"
SHORT_DIR = Path.home() / "Desktop" / "쇼츠자막"

TARGET_LIVES = [
    ("2026-10-22", "GJdnOqsJmNg", "20261023_GJdnOqsJmNg_26-10-22 라이브.ko.vtt"),
    ("2026-10-01", "afzTGeqg1Jo", "20261002_afzTGeqg1Jo_26-10-01 라이브.ko.vtt"),
    ("2026-09-17", "9RkFgLnIB4Y", "20260917_9RkFgLnIB4Y_26-09-17 라이브.ko.vtt"),
    ("2026-09-10", "5GUtxr0ROP8", "20260911_5GUtxr0ROP8_26-09-10 라이브.ko.vtt"),
    ("2026-09-03", "bKjRwk_hA3w", "20260904_bKjRwk_hA3w_26-09-03 라이브.ko.vtt"),
    ("2026-08-27", "2unr7cRQVX8", "20260828_2unr7cRQVX8_26-08-27 라이브.ko.vtt"),
    ("2026-08-20", "aitbgGlU2A8", "20260821_aitbgGlU2A8_26-08-20 라이브.ko.vtt"),
]


def _ts_sec(ts):
    p = ts.split(":")
    if len(p) == 3:
        return int(p[0]) * 3600 + int(p[1]) * 60 + int(float(p[2]))
    return int(p[0]) * 60 + int(float(p[1]))


def clean_vtt(path, bucket_sec=0):
    text = path.read_text(encoding="utf-8", errors="ignore")
    blocks = re.split(r"\n\s*\n", text)
    entries = []
    prev = ""
    for b in blocks:
        lines = [l.strip() for l in b.splitlines() if l.strip()]
        ti = next((i for i, l in enumerate(lines) if "-->" in l), -1)
        if ti < 0:
            continue
        ts_str = lines[ti].split("-->")[0].strip().split()[0]
        try:
            sec = _ts_sec(ts_str)
        except Exception:
            continue
        # VTT 롤링 자막에서 마지막 새 줄만 추출하거나 중복 제거
        clean_lines = []
        for l in lines[ti + 1:]:
            c = re.sub(r"<[^>]+>", "", l)
            c = re.sub(r"\s+", " ", c).strip()
            if c and c != prev:
                clean_lines.append(c)
        if not clean_lines:
            continue
        # 롤링 중복: 직전 텍스트와 겹치는 앞부분 제거
        body = clean_lines[-1]
        if body == prev or (prev and body in prev):
            continue
        prev = body
        entries.append((sec, body))
    if not bucket_sec:
        return " ".join(b for _, b in entries)
    out, cur_b, buf = [], -1, []
    for sec, body in entries:
        b = (sec // bucket_sec) * bucket_sec
        if b != cur_b:
            if buf:
                out.append("[%ds] %s" % (cur_b, " ".join(buf)))
            cur_b, buf = b, [body]
        else:
            buf.append(body)
    if buf:
        out.append("[%ds] %s" % (cur_b, " ".join(buf)))
    return "\n".join(out)


def main():
    (WORK / "lives").mkdir(parents=True, exist_ok=True)
    (WORK / "shorts_batches").mkdir(parents=True, exist_ok=True)

    # 1. 라이브 7편 정리
    live_info = []
    for date, vid, fname in TARGET_LIVES:
        p = LIVE_DIR / fname
        if not p.exists():
            print("MISSING live:", p)
            continue
        cleaned = clean_vtt(p, bucket_sec=30)
        out_p = WORK / "lives" / ("%s_%s.txt" % (date, vid))
        out_p.write_text(cleaned, encoding="utf-8")
        live_info.append((date, vid, len(cleaned), cleaned.count("\n") + 1))
        print("LIVE %s (%s): %d chars, %d blocks" % (date, vid, len(cleaned), cleaned.count("\n") + 1))

    # 2. 숏츠 자막 정리 (기존 540건 중 summary 비어있는 항목과 매칭)
    items = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    shorts_need = [it for it in items if it["kind"] == "short" and not it.get("summary") and it.get("video_id")]
    matched = []
    missing = []
    for it in shorts_need:
        vid = it["video_id"]
        vtt = SHORT_DIR / ("%s.ko.vtt" % vid)
        if not vtt.exists():
            cands = list(SHORT_DIR.glob("%s*.vtt" % vid))
            vtt = cands[0] if cands else None
        if vtt and vtt.exists():
            txt = clean_vtt(vtt, bucket_sec=0)
            if txt:
                matched.append({
                    "id": it["id"],
                    "video_id": vid,
                    "title": it["title"],
                    "category": it["category"],
                    "transcript": txt[:2500],
                })
                continue
        missing.append(vid)

    batch_size = 35
    for idx in range(0, len(matched), batch_size):
        bnum = idx // batch_size + 1
        bp = WORK / "shorts_batches" / ("batch_%02d.json" % bnum)
        bp.write_text(json.dumps(matched[idx:idx + batch_size], ensure_ascii=False, indent=1), encoding="utf-8")

    print("SHORTS total_need=%d, matched_vtt=%d, missing_vtt=%d, batches=%d" % (
        len(shorts_need), len(matched), len(missing), (len(matched) + batch_size - 1) // batch_size
    ))
    (WORK / "missing_short_vids.json").write_text(json.dumps(missing, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
