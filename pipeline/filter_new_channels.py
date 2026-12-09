"""차병원(@chahospital) · 행복한기다림 미희TV(@MIRAE_HUIMANG_TV) 목록에서
난임 관련 영상만 선별(출산·산후·홍보·뮤직비디오·타 진료과 제외)하여 JSON으로 저장한다."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sync_weekly import classify_by_keyword

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "work" / "channels_raw"
OUT_PATH = ROOT / "data" / "work" / "new_channels_filtered.json"

INCLUDE_KWS = [
    "난임", "불임", "시험관", "ivf", "체외수정", "인공수정", "iui",
    "배아", "착상", "채취", "과배란", "난자", "난포", "정자", "정액", "무정자", "기형정자",
    "pgt", "모자이크", "모자이시즘", "통과배아", "통배", "배양", "포배", "상실배", "수정란",
    "동결", "냉동난자", "냉동배아", "신선이식", "해동", "보조부화",
    "amh", "난소기능", "난소 기능", "난소예비력", "난소 예비력", "난소저반응", "난소 나이", "난소나이", "난저",
    "다낭성", "pcos", "배란유도", "배란", "클로미펜", "페마라", "레트로졸",
    "자궁내막", "내막증", "선근증", "자궁근종", "근종", "용종", "자궁경", "자궁기형", "중격자궁",
    "나팔관", "난관", "조영술", "자궁외임신", "자궁외 임신",
    "질정", "프로게스테론", "프로기노바", "크녹산", "크렉산", "오비드렐", "과자극", "ohss",
    "유산", "화유", "화학적 임신", "화학적임신", "계류", "습관성", "반복착상", "반착",
    "착상혈", "임테기", "hcg", "피검사", "피고임", "아기집", "난황",
    "가임력", "가임기", "임신 준비", "임신준비", "임신 성공", "자연임신", "자연 임신",
    "소파술", "난소물혹", "난소 물혹", "난소낭종", "난소 낭종",
]

EXCLUDE_KWS = [
    "출산", "분만", "산후", "신생아", "육아", "모유", "수유", "조리원", "nicu",
    "제왕절개", "자연분만", "진통", "양수터", "태교", "아기 성별", "성별", "만삭", "임신 후기", "임신 중기",
    "뮤직비디오", "자작곡", "오케스트라", "노래", "브이로그", "vlog", "홍보", "기념",
    "anniversary", "conference", "토크 콘서트", "콘서트", "병원 소개", "개원", "채용", "인턴", "레지던트",
    "무릎", "관절", "대장내시경", "치매", "임플란트", "치아", "입냄새", "괄약근", "협심증", "심근경색",
    "유방암", "갑상선암", "위암", "대장암", "폐암", "간암", "췌장암", "척추", "디스크", "백내장", "녹내장",
    "폐경", "갱년기", "요실금", "방광염", "질염", "자궁경부암", "hpv", "가다실",
    "숏츠 모음", "라이브 다시보기", "이벤트", "구독자",
]

# 난임 핵심어가 같이 있으면 예외적으로 허용할 단어들 (예: 시험관 + 제왕절개/유방암 등)
STRONG_INFERTILITY = ["난임", "시험관", "ivf", "인공수정", "배아", "착상", "난자채취", "난자 채취", "과배란", "pgt", "amh"]

CHANNELS = [
    ("chahospital_videos.tsv", "차병원"),
    ("mirae_videos.tsv", "행복한기다림 미희TV"),
]


def is_infertility_video(title):
    low = title.lower()
    if not any(k in low for k in INCLUDE_KWS):
        return False
    # 무조건 제외 (홍보/뮤비/출산·산후/타과)
    hard_exclude = ["뮤직비디오", "자작곡", "오케스트라", "anniversary", "conference", "홍보", "기념", "신생아", "육아", "모유", "수유", "조리원", "nicu", "산후", "출산", "분만", "아기 성별"]
    if any(k in low for k in hard_exclude):
        return False
    if any(k in low for k in EXCLUDE_KWS):
        # 난임 핵심어가 직접 들어가면 허용
        if not any(k in low for k in STRONG_INFERTILITY):
            return False
    return True


def main():
    existing = json.loads((ROOT / "youtube" / "data" / "videos.json").read_text(encoding="utf-8"))
    existing_vids = set(x.get("video_id") for x in existing if x.get("video_id"))

    kept = []
    for fname, ch_name in CHANNELS:
        p = RAW_DIR / fname
        if not p.exists():
            continue
        ch_kept, ch_total = 0, 0
        for line in p.read_text(encoding="utf-8").splitlines():
            parts = line.split("\t")
            if len(parts) < 2:
                continue
            vid, title = parts[0].strip(), parts[1].strip()
            views_raw = parts[2].strip() if len(parts) > 2 else "NA"
            dur_raw = parts[3].strip() if len(parts) > 3 else "NA"
            if not vid or title in ("", "NA", "[Deleted video]", "[Private video]"):
                continue
            ch_total += 1
            if vid in existing_vids:
                continue
            if not is_infertility_video(title):
                continue
            views = int(views_raw) if views_raw.isdigit() else None
            dur = int(float(dur_raw)) if dur_raw.replace(".", "", 1).isdigit() else 0
            kind = "short" if (0 < dur <= 65) else "video"
            nid = ("yt_" + vid) if kind == "short" else ("yt_%s_0" % vid)
            existing_vids.add(vid)
            kept.append({
                "id": nid,
                "legacy_id": "",
                "kind": kind,
                "channel": ch_name,
                "category": classify_by_keyword(title),
                "tags": [],
                "title": title,
                "summary": "",
                "views": views,
                "video_id": vid,
                "start_sec": 0,
                "date": "",
                "playlists": [],
                "low_info": False,
                "status": "published",
            })
            ch_kept += 1
        print("%s: %d / %d kept" % (ch_name, ch_kept, ch_total))

    OUT_PATH.write_text(json.dumps(kept, ensure_ascii=False, indent=1), encoding="utf-8")
    print("TOTAL new channel videos:", len(kept))
    for ch in ("차병원", "행복한기다림 미희TV"):
        sample = [x["title"] for x in kept if x["channel"] == ch][:8]
        print("  Sample %s:" % ch)
        for s in sample:
            print("   -", s)


if __name__ == "__main__":
    main()
