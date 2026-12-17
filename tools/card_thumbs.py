"""메인·목록 카드용 사진 만들기 (배지 없는 사진).

현장 사진에는 위쪽 모델 배지, 아래쪽 BEFORE/AFTER 배지가 있다.
카드에는 배지가 보이지 않도록 위·아래 띠를 잘라낸 사진을 쓴다.
카드 칸 비율에 맞춰 창호가 가장 많이 보이는 위치로 자르고 (여백 없음),
각 현장에서 칸에 잘 맞는 공간 사진(전·후)을 img/cases/z/ 큰 사진에서 만들어
img/cases/t/<이름>.jpg/.webp 로 저장한다.

실행: python tools/card_thumbs.py   (그 다음 python tools/build_cases.py)
"""
import json
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
TOP, BOTTOM = 0.15, 0.18  # 잘라낼 위·아래 비율 (배지 높이보다 넉넉하게)
WIDTH = 600


PAIR, ONE = 5 / 3 / 2, 5 / 3  # 카드 칸 비율 (전후 반반 / 한 장)


def band(name):
    """위·아래 배지 띠를 잘라낸 사진."""
    im = Image.open(ROOT / f"img/cases/z/{name}.webp").convert("RGB")
    w, h = im.size
    return im.crop((0, round(h * TOP), w, round(h * (1 - BOTTOM))))


def window_crop(im, aspect):
    """칸 비율(aspect)로 자르되, 창호(바깥 풍경이 보여 무늬가 많은 곳)가 가장 많이 들어가는 위치를 고른다.
    틀에 꼭 맞게 잘라 여백은 생기지 않는다."""
    g = np.asarray(im.convert("L"), dtype=float)
    edge = np.abs(np.diff(g, axis=1))[:-1, :] + np.abs(np.diff(g, axis=0))[:, :-1]
    w, h = im.size
    if w / h > aspect:  # 옆을 자름
        cw = round(h * aspect)
        prof = np.convolve(edge.sum(0), np.ones(cw), "valid")
        x = int(prof.argmax())
        return im.crop((x, 0, x + cw, h))
    ch = round(w / aspect)  # 위아래를 자름
    prof = np.convolve(edge.sum(1), np.ones(ch), "valid")
    y = int(prof.argmax())
    return im.crop((0, y, w, y + ch))


def make(name, aspect):
    out = ROOT / f"img/cases/t/{name}"
    im = window_crop(band(name), aspect)
    if im.width > WIDTH:
        im = im.resize((WIDTH, round(im.height * WIDTH / im.width)), Image.LANCZOS)
    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(f"{out}.jpg", "JPEG", quality=84, progressive=True, optimize=True)
    im.save(f"{out}.webp", "WEBP", quality=80, method=6)
    return f"img/cases/t/{name}", im.size


def pick(c):
    """카드에 쓸 공간: 첫 공간이 칸에 잘 맞으면 그대로, 아니면 사진이 덜 잘리는 공간."""
    def r(w, h):
        return w / (h * (1 - TOP - BOTTOM))
    def worst(s):
        rs = [r(s["w"], s["h"])] + ([r(s["bw"], s["bh"])] if s["before"] else [])
        return max(rs)
    sp = [s for s in c["spaces"] if s["before"]]
    if not sp:  # 시공 후 한 장: 가로가 긴 사진이 칸(5:3)에 잘 맞음
        return next((s for s in c["spaces"] if r(s["w"], s["h"]) >= ONE), c["spaces"][0])
    return sp[0] if worst(sp[0]) <= 1.3 else min(sp, key=worst)


def main():
    p = ROOT / "cases/cases.json"
    cases = json.loads(p.read_text(encoding="utf-8"))
    for c in cases:
        s = pick(c)
        aspect = PAIR if s["before"] else ONE
        t = {}
        for k in ("before", "after"):
            if s[k]:
                t[k], (t[k + "_w"], t[k + "_h"]) = make(s[k].rsplit("/", 1)[-1], aspect)
        c["thumb"] = t
    p.write_text(json.dumps(cases, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    print(f"카드 사진 {len(cases)}곳 완료")


if __name__ == "__main__":
    main()
