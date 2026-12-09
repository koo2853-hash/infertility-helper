"""youtube/data/videos.json 구문·규격·중복 ID 검증기."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "youtube" / "data" / "videos.json"
CFG_PATH = ROOT / "pipeline" / "channels.json"
KINDS = {"short", "live", "video"}
STATUSES = {"published", "draft", "hidden"}


def validate(items, categories):
    errors = []
    seen = set()
    if not isinstance(items, list) or not items:
        return ["데이터가 비어 있거나 리스트가 아닙니다."]
    for i, it in enumerate(items):
        iid = it.get("id")
        if not iid or not isinstance(iid, str):
            errors.append("[%d] id 누락" % i)
        elif iid in seen:
            errors.append("[%d] 중복 id: %s" % (i, iid))
        else:
            seen.add(iid)
        if it.get("kind") not in KINDS:
            errors.append("%s: 잘못된 kind=%r" % (iid, it.get("kind")))
        if it.get("category") not in categories:
            errors.append("%s: 잘못된 category=%r" % (iid, it.get("category")))
        if not it.get("channel"):
            errors.append("%s: channel 누락" % iid)
        if not it.get("title"):
            errors.append("%s: title 누락" % iid)
        if it.get("status") not in STATUSES:
            errors.append("%s: 잘못된 status=%r" % (iid, it.get("status")))
        d = it.get("date") or ""
        if d and not re.match(r"^\d{4}-\d{2}-\d{2}$", d):
            errors.append("%s: 잘못된 date=%r" % (iid, d))
        if not isinstance(it.get("start_sec", 0), int) or it.get("start_sec", 0) < 0:
            errors.append("%s: 잘못된 start_sec=%r" % (iid, it.get("start_sec")))
    return errors


def main():
    cfg = json.loads(CFG_PATH.read_text(encoding="utf-8"))
    items = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    errors = validate(items, set(cfg["categories"]))
    if errors:
        print("VALIDATION FAILED (%d):" % len(errors))
        print("\n".join(errors[:30]))
        sys.exit(1)
    print("VALIDATION OK: %d건" % len(items))


if __name__ == "__main__":
    main()
