"""메인·목록 카드용 사진 만들기 (배지 없는 사진).

현장 사진에는 위쪽 모델 배지, 아래쪽 BEFORE/AFTER 배지가 있다.
카드에는 배지가 보이지 않도록 위·아래 띠를 잘라낸 사진을 쓴다.
각 현장의 첫 번째 공간 사진(전·후)을 img/cases/z/ 큰 사진에서 만들어
img/cases/t/<이름>.jpg/.webp 로 저장한다.

실행: python tools/card_thumbs.py   (그 다음 python tools/build_cases.py)
"""
import json
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
TOP, BOTTOM = 0.15, 0.18  # 잘라낼 위·아래 비율 (배지 높이보다 넉넉하게)
WIDTH = 600


def make(name):
    out = ROOT / f"img/cases/t/{name}"
    im = Image.open(ROOT / f"img/cases/z/{name}.webp").convert("RGB")
    w, h = im.size
    im = im.crop((0, round(h * TOP), w, round(h * (1 - BOTTOM))))
    if im.width > WIDTH:
        im = im.resize((WIDTH, round(im.height * WIDTH / im.width)), Image.LANCZOS)
    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(f"{out}.jpg", "JPEG", quality=84, progressive=True, optimize=True)
    im.save(f"{out}.webp", "WEBP", quality=80, method=6)
    return f"img/cases/t/{name}", im.size


def main():
    p = ROOT / "cases/cases.json"
    cases = json.loads(p.read_text(encoding="utf-8"))
    for c in cases:
        s = c["spaces"][0]
        t = {}
        for k in ("before", "after"):
            if s[k]:
                t[k], (t[k + "_w"], t[k + "_h"]) = make(s[k].rsplit("/", 1)[-1])
        c["thumb"] = t
    p.write_text(json.dumps(cases, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    print(f"카드 사진 {len(cases)}곳 완료")


if __name__ == "__main__":
    main()
