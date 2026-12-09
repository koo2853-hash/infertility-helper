"""주 1회 신규 유튜브 영상 수집 · 자막 정리 · Gemini 요약 자동화 스크립트.

- GEMINI_API_KEY가 있으면 Gemini Interactions API(google-genai >= 3.5.0)로
  규칙에 맞는 요약·카테고리·라이브 Q&A 구간 추출까지 자동 수행합니다.
- GEMINI_API_KEY가 없으면 신규 숏츠/긴 영상의 메타데이터(제목·조회수·날짜·링크)와
  키워드 분류만 안전하게 추가합니다.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from validate import validate

ROOT = Path(__file__).resolve().parent.parent
CFG_PATH = ROOT / "pipeline" / "channels.json"
DATA_PATH = ROOT / "youtube" / "data" / "videos.json"

SUMMARY_RULES = """당신은 난임 전문의 유튜브 영상 요약 편집자입니다. 아래 규칙을 반드시 지키세요.
1. 요약은 한두 문장으로 핵심만 짧게, 의사의 비유나 말투는 쉽게 풀어서 씁니다.
2. 서로 다른 내용이 있으면 ① ② ③ 번호를 붙이고 번호 뒤를 띄웁니다. 질문이 여러 개면 각각 답합니다.
3. 질문 정보가 부족해 알맹이 없는 답변은 삭제하지 말고 low_info=true로 표시합니다.
4. 시청자 닉네임은 절대 쓰지 않습니다. 자막에서 뭉개진 숫자는 추측하지 말고 빼며, 약 이름·수치는 영상에서 확인하도록 씁니다.
5. 난임과 무관한 내용(청소기, 전자책, 선교사, 병원 공지, 브이로그, 토크 콘서트, 출산·산후 전용)이면 is_infertility=false로 표시합니다.
6. category는 반드시 주어진 15개 카테고리 중 정확히 하나를 고릅니다."""

KEYWORD_RULES = [
    ("PGT·배아·배양", ["pgt", "모자이크", "모자이시즘", "통과 배아", "통배", "배아", "배양", "수정률", "고사난자", "관찰경", "파편"]),
    ("이식 후·착상", ["이식 후", "착상", "배아이식", "배아 이식", "누워"]),
    ("임신 초기·유산·출혈", ["유산", "화유", "출혈", "피고임", "아기집", "난황", "심장", "임테기", "입덧", "hcg", "피검사", "소파술", "주수"]),
    ("나팔관·자궁외임신", ["나팔관", "난관", "자궁외", "조영술"]),
    ("난소기능·AMH·난자 질", ["amh", "난소기능", "난저", "난소 나이", "난소나이", "난자 질", "난자질", "prp", "dhea", "이노시톨"]),
    ("다낭성·배란유도", ["다낭성", "pcos", "배란유도", "클로미펜", "페마라", "브레트라", "무배란"]),
    ("자궁·내막 질환·시술", ["자궁", "내막", "선근증", "근종", "용종", "물혹", "유착"]),
    ("남성 난임·정자", ["정자", "정액", "남성", "무정자", "고환", "미세수정"]),
    ("약물·주사·보조제", ["주사", "질정", "프로게스테론", "프로기노바", "듀파스톤", "아스피린", "크녹산", "크렉산", "엽산", "비타민", "갑상선", "신지로이드", "tsh", "영양제", "약", "백신", "피임약"]),
    ("자극법·채취·주기", ["과배란", "채취", "장기요법", "단기요법", "저자극", "자연주기", "인공주기", "난포", "신선", "동결"]),
    ("부부관계·생활습관", ["운동", "식단", "음식", "커피", "술", "담배", "흡연", "비만", "체중", "다이어트", "부부관계", "성관계", "찜질", "사우나", "윤활제", "생활"]),
    ("반복 실패·검사·결정", ["반착", "반복", "실패", "전원", "인공수정", "난임검사", "난임 검사", "면역", "nk", "자연임신"]),
    ("기형·태아검사·출산", ["니프티", "니프트", "양수", "기형", "쌍둥이", "삼둥이", "출산", "분만", "조산", "제왕절개", "타이레놀"]),
    ("심리", ["심리", "우울", "스트레스", "불안", "마음"]),
]


def classify_by_keyword(title, default="시술 일반·성공률"):
    low = title.lower()
    for cat, kws in KEYWORD_RULES:
        if any(k in low for k in kws):
            return cat
    return default


def is_excluded(title, exclude_keywords):
    low = title.lower()
    return any(k.lower() in low for k in exclude_keywords)


def run_ytdlp(args):
    cmd = ["yt-dlp", "--no-warnings", "--extractor-args", "youtube:lang=ko"] + args
    proc = subprocess.run(cmd, capture_output=True, text=True)
    return proc.returncode, proc.stdout, proc.stderr


def fetch_playlist_ids(playlist_id, max_recent):
    url = "https://www.youtube.com/playlist?list=" + playlist_id
    rc, out, err = run_ytdlp([
        "--flat-playlist",
        "--playlist-end", str(max_recent),
        "--print", "%(id)s\t%(title)s",
        url,
    ])
    if rc != 0:
        print("WARN playlist %s failed: %s" % (playlist_id, err.strip()[:200]))
        return []
    rows = []
    for line in out.splitlines():
        parts = line.split("\t", 1)
        if len(parts) != 2:
            continue
        vid, title = parts[0].strip(), parts[1].strip()
        if not vid or title in ("", "NA", "[Deleted video]", "[Private video]"):
            continue
        rows.append((vid, title))
    return rows


def fetch_video_meta(vid):
    rc, out, _ = run_ytdlp([
        "--dump-single-json",
        "--skip-download",
        "https://www.youtube.com/watch?v=" + vid,
    ])
    if rc != 0 or not out.strip():
        return None
    try:
        m = json.loads(out)
    except json.JSONDecodeError:
        return None
    raw_date = str(m.get("upload_date") or "")
    date = ""
    if len(raw_date) == 8 and raw_date.isdigit():
        date = "%s-%s-%s" % (raw_date[:4], raw_date[4:6], raw_date[6:8])
    return {
        "title": (m.get("title") or "").strip(),
        "channel": (m.get("channel") or m.get("uploader") or "").strip(),
        "views": m.get("view_count"),
        "date": date,
        "duration": m.get("duration") or 0,
    }


def _vtt_time_to_sec(ts):
    parts = ts.split(":")
    if len(parts) == 3:
        h, m, s = parts
        return int(h) * 3600 + int(m) * 60 + int(float(s))
    m, s = parts
    return int(m) * 60 + int(float(s))


def parse_vtt_file(vtt_path, with_timestamps=False):
    text = vtt_path.read_text(encoding="utf-8", errors="ignore")
    blocks = re.split(r"\n\s*\n", text)
    entries = []
    prev_line = ""
    for b in blocks:
        lines = [l.strip() for l in b.splitlines() if l.strip()]
        ts_idx = next((i for i, l in enumerate(lines) if "-->" in l), -1)
        if ts_idx < 0:
            continue
        start_str = lines[ts_idx].split("-->")[0].strip().split()[0]
        try:
            sec = _vtt_time_to_sec(start_str)
        except Exception:
            continue
        body = " ".join(lines[ts_idx + 1:])
        body = re.sub(r"<[^>]+>", "", body)
        body = re.sub(r"\s+", " ", body).strip()
        if not body or body == prev_line:
            continue
        prev_line = body
        entries.append((sec, body))
    if not with_timestamps:
        return " ".join(b for _, b in entries)
    # 30초 단위 블록으로 묶기
    grouped = []
    cur_bucket = -1
    cur_texts = []
    for sec, body in entries:
        bucket = (sec // 30) * 30
        if bucket != cur_bucket:
            if cur_texts:
                grouped.append("[%ds] %s" % (cur_bucket, " ".join(cur_texts)))
            cur_bucket = bucket
            cur_texts = [body]
        else:
            cur_texts.append(body)
    if cur_texts:
        grouped.append("[%ds] %s" % (cur_bucket, " ".join(cur_texts)))
    return "\n".join(grouped)


def fetch_subtitle(vid, with_timestamps=False):
    with tempfile.TemporaryDirectory() as td:
        out_tmpl = str(Path(td) / "%(id)s.%(ext)s")
        run_ytdlp([
            "--skip-download",
            "--write-auto-subs",
            "--write-subs",
            "--sub-langs", "ko",
            "--sub-format", "vtt",
            "-o", out_tmpl,
            "https://www.youtube.com/watch?v=" + vid,
        ])
        vtts = list(Path(td).glob("*.vtt"))
        if not vtts:
            return ""
        return parse_vtt_file(vtts[0], with_timestamps=with_timestamps)


def get_gemini_client():
    if not os.environ.get("GEMINI_API_KEY"):
        return None
    try:
        from google import genai
        return genai.Client()
    except Exception as e:
        print("WARN google-genai init failed:", e)
        return None


def summarize_short_or_video(client, title, transcript, categories):
    schema = {
        "type": "object",
        "properties": {
            "is_infertility": {"type": "boolean"},
            "category": {"type": "string", "enum": categories},
            "summary": {"type": "string"},
            "low_info": {"type": "boolean"},
        },
        "required": ["is_infertility", "category", "summary", "low_info"],
    }
    prompt = "제목: %s\n\n자막:\n%s" % (title, transcript[:12000])
    interaction = client.interactions.create(
        model="gemini-3.5-flash-lite",
        system_instruction=SUMMARY_RULES,
        input=prompt,
        store=False,
        response_format=[{
            "type": "text",
            "mime_type": "application/json",
            "schema": schema,
        }],
    )
    return json.loads(interaction.output_text)


def extract_live_qas(client, title, transcript, categories):
    schema = {
        "type": "object",
        "properties": {
            "items": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "start_sec": {"type": "integer"},
                        "title": {"type": "string"},
                        "summary": {"type": "string"},
                        "category": {"type": "string", "enum": categories},
                        "low_info": {"type": "boolean"},
                    },
                    "required": ["start_sec", "title", "summary", "category", "low_info"],
                },
            }
        },
        "required": ["items"],
    }
    prompt = (
        "아래는 난임 전문의 유튜브 라이브 자막입니다. 각 줄의 [숫자s]는 시작 초입니다.\n"
        "시청자 질문과 의사 답변을 모두 찾아 start_sec(질문 시작 초), title(질문 정리), "
        "summary(규칙에 따른 1~2문장 답변 요약), category, low_info를 JSON으로 추출하세요.\n\n"
        "영상 제목: %s\n\n자막:\n%s" % (title, transcript[:45000])
    )
    interaction = client.interactions.create(
        model="gemini-4-hydrogen",
        system_instruction=SUMMARY_RULES,
        input=prompt,
        store=False,
        response_format=[{
            "type": "text",
            "mime_type": "application/json",
            "schema": schema,
        }],
    )
    return json.loads(interaction.output_text).get("items", [])


def main():
    cfg = json.loads(CFG_PATH.read_text(encoding="utf-8"))
    categories = cfg["categories"]
    exclude_kws = cfg["exclude_keywords"]
    items = json.loads(DATA_PATH.read_text(encoding="utf-8"))

    existing_vids = set(it.get("video_id") for it in items if it.get("video_id"))
    existing_ids = set(it["id"] for it in items)
    client = get_gemini_client()
    print("Existing items: %d (unique videos: %d), Gemini: %s" % (
        len(items), len(existing_vids), "ON" if client else "OFF (metadata only)"
    ))

    added = []
    for src in cfg["sources"]:
        expected_ch = src["channel"]
        kind = src["kind"]
        pl_id = src["playlist_id"]
        pl_name = src.get("playlist_name", "")
        recent = fetch_playlist_ids(pl_id, src.get("max_recent", 20))
        for vid, raw_title in recent:
            if vid in existing_vids or is_excluded(raw_title, exclude_kws):
                continue
            time.sleep(1.0)
            meta = fetch_video_meta(vid)
            if not meta or not meta["title"] or is_excluded(meta["title"], exclude_kws):
                continue
            # 타 채널 영상은 채널명 그대로 분리 (규칙 6)
            actual_ch = meta["channel"] or expected_ch

            if kind == "live":
                if not client:
                    print("SKIP live %s (GEMINI_API_KEY 미설정)" % vid)
                    continue
                transcript = fetch_subtitle(vid, with_timestamps=True)
                if not transcript:
                    print("SKIP live %s (자막 없음)" % vid)
                    continue
                try:
                    qas = extract_live_qas(client, meta["title"], transcript, categories)
                except Exception as e:
                    print("WARN live %s Gemini error: %s" % (vid, e))
                    continue
                for idx, qa in enumerate(qas, 1):
                    sec = max(0, int(qa.get("start_sec", 0)))
                    nid = "yt_%s_%d" % (vid, sec)
                    if nid in existing_ids:
                        nid = "%s_%d" % (nid, idx)
                    existing_ids.add(nid)
                    added.append({
                        "id": nid,
                        "legacy_id": "",
                        "kind": "live",
                        "channel": actual_ch,
                        "category": qa["category"] if qa.get("category") in categories else classify_by_keyword(qa.get("title", "")),
                        "tags": [],
                        "title": qa["title"].strip(),
                        "summary": qa["summary"].strip(),
                        "views": None,
                        "video_id": vid,
                        "start_sec": sec,
                        "date": meta["date"],
                        "playlists": [],
                        "low_info": bool(qa.get("low_info")),
                        "status": "published",
                    })
                existing_vids.add(vid)
                continue

            # short 또는 video
            summary = ""
            low_info = False
            category = classify_by_keyword(meta["title"])
            if client:
                transcript = fetch_subtitle(vid, with_timestamps=False)
                if transcript:
                    try:
                        res = summarize_short_or_video(client, meta["title"], transcript, categories)
                        if not res.get("is_infertility", True):
                            print("SKIP non-infertility %s: %s" % (vid, meta["title"]))
                            continue
                        summary = (res.get("summary") or "").strip()
                        low_info = bool(res.get("low_info"))
                        if res.get("category") in categories:
                            category = res["category"]
                    except Exception as e:
                        print("WARN summarize %s error: %s" % (vid, e))

            nid = ("yt_" + vid) if kind == "short" else ("yt_%s_0" % vid)
            if nid in existing_ids:
                continue
            existing_ids.add(nid)
            existing_vids.add(vid)
            added.append({
                "id": nid,
                "legacy_id": "",
                "kind": kind,
                "channel": actual_ch,
                "category": category,
                "tags": [],
                "title": meta["title"],
                "summary": summary,
                "views": meta["views"],
                "video_id": vid,
                "start_sec": 0,
                "date": meta["date"],
                "playlists": [pl_name] if pl_name else [],
                "low_info": low_info,
                "status": "published",
            })

    if not added:
        print("신규 영상 없음 (변경 없음)")
        return

    # 신규 항목을 앞쪽에 배치 (최신 우선)
    merged = added + items
    errors = validate(merged, set(categories))
    if errors:
        print("VALIDATION FAILED, aborting write:")
        print("\n".join(errors[:20]))
        sys.exit(1)

    DATA_PATH.write_text(json.dumps(merged, ensure_ascii=False, indent=1), encoding="utf-8")
    print("ADDED %d건 → 총 %d건" % (len(added), len(merged)))


if __name__ == "__main__":
    main()
