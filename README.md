# 난임 도우미 (Vercel 정적 배포)

```
infertility_1/
├─ index.html          홈(두 페이지로 이동)
├─ vercel.json         배포 설정
├─ schedule/           📅 난임 시술 일정 시뮬레이션 (독립 폴더)
├─ youtube/            ▶ 난임 영상 찾기 (독립 폴더, PWA)
│  ├─ index.html · app.js · style.css · sw.js · manifest.webmanifest
│  └─ data/videos.json   ← 화면이 읽는 유일한 데이터
├─ pipeline/           데이터 작업 스크립트 (배포 안 됨)
│  └─ migrate_legacy.py  Claude 아티팩트 750건 → videos.json 변환
└─ data/raw/           원본 보관 (배포 안 됨)
```

- 두 페이지는 서로 코드·데이터를 공유하지 않는 독립 폴더입니다.
- 빌드 과정 없음: Vercel에서 Framework Preset = **Other**, Build Command 비움, Output = 루트.
- 주소: `/schedule/`, `/youtube/` (검색 상태가 URL에 남아 그대로 공유 가능, 예: `/youtube/?q=착상&kind=live`)

## 데이터 수정 후 배포 전 확인
```
python3 -c "import json;json.load(open('youtube/data/videos.json'))" && echo OK
```
