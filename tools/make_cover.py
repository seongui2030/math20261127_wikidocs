"""위키독스 표지 만들기: 「수학 비서 1권」·「수학 비서 2권」 공통 (922x1200 PNG).

    python tools/make_cover.py --book 2                 # 2권 -> assets/cover.png
    python tools/make_cover.py --book 1                 # 1권 (1권 저장소에서 실행)
    python tools/make_cover.py --book 2 --preview 작게.png   # 썸네일(154x200)도 함께

느낌: 크래프트지(베이지) 바탕 + 파란 볼펜 선화 + 점선 연결 + 짙은 갈색 입체 제목 + 연두 형광펜.
그림은 모두 이 스크립트가 선으로 직접 그린다(외부 그림 없음): 학습 사다리(하·중·상), 채점 휴대폰, 포물선 그래프,
삼각자·각도기, 공책과 연필. 하단은 상자 없이 '초등학교 ∞ 중학교 ∞ 고등학교'.
필요: pip install pillow, Windows 글꼴 맑은 고딕(malgun.ttf, malgunbd.ttf). 1권·2권 저장소에 같은 파일을 둔다.
"""
from __future__ import annotations

import argparse
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
W, H = 922, 1200
PAPER = (232, 192, 134)       # 크래프트지 바탕
PAPER_LIGHT = (244, 214, 160)
PEN = (52, 60, 178)           # 파란 볼펜
INK = (66, 44, 50)            # 제목: 짙은 갈색
SHADOW = (150, 112, 84)       # 제목 입체 그림자
LIME = (150, 222, 70)         # 형광펜
CHECK = (40, 150, 70)         # 채점 체크
FONT_B = "C:/Windows/Fonts/malgunbd.ttf"
FONT_R = "C:/Windows/Fonts/malgun.ttf"

SUB = ["적응형 문항 엔진과 결정형 채점으로", "만드는 학교 AI 튜터"]
BOOKS = {
    1: {"label": "데이터부터 배포까지", "title": "수학 비서", "badge": "1권", "sub": SUB},
    2: {"label": "압축파일 하나로 따라 하는 교사 연수", "title": "수학 비서", "badge": "2권", "sub": SUB},
}

rnd = random.Random(2026)


def font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size)


# ------------------------------------------------------------------ 손그림 선
def wobble(pts, amp=1.4, step=10):
    """직선 조각들을 잘게 나누고 조금씩 흔들어 볼펜으로 그은 느낌을 낸다."""
    out = []
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        n = max(1, int(math.hypot(x2 - x1, y2 - y1) / step))
        for i in range(n):
            t = i / n
            out.append((x1 + (x2 - x1) * t + rnd.uniform(-amp, amp), y1 + (y2 - y1) * t + rnd.uniform(-amp, amp)))
    out.append(pts[-1])
    return out


def pen(d, pts, w=4, color=PEN, amp=1.4):
    d.line(wobble(pts, amp), fill=color, width=w, joint="curve")


def pen_rect(d, x1, y1, x2, y2, w=4):
    pen(d, [(x1, y1), (x2, y1), (x2, y2), (x1, y2), (x1, y1)], w)


def pen_curve(d, f, x1, x2, w=4, color=PEN, n=40):
    pen(d, [(x1 + (x2 - x1) * i / n, f(x1 + (x2 - x1) * i / n)) for i in range(n + 1)], w, color, amp=0.8)


def dashed(d, a, b, dash=12, gap=9, w=3):
    (x1, y1), (x2, y2) = a, b
    L = math.hypot(x2 - x1, y2 - y1)
    t = 0.0
    while t < L:
        s, e = t / L, min(t + dash, L) / L
        d.line([(x1 + (x2 - x1) * s, y1 + (y2 - y1) * s), (x1 + (x2 - x1) * e, y1 + (y2 - y1) * e)], fill=PEN, width=w)
        t += dash + gap


def pen_circle(d, cx, cy, r, w=4, a0=0, a1=360):
    n = max(12, int(r * abs(a1 - a0) / 90))
    pts = [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
            cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
    pen(d, pts, w, amp=0.9)


# ------------------------------------------------------------------ 아이콘
def icon_ladder(d, x, y):
    """적응형 학습 사다리: 하·중·상과 위로 가는 화살표."""
    h = 200
    pen(d, [(x, y + h), (x + 12, y)], 5)                 # 왼쪽 기둥
    pen(d, [(x + 96, y + h), (x + 108, y)], 5)           # 오른쪽 기둥
    f = font(FONT_B, 28)
    for i, lv in enumerate(["하", "중", "상"]):
        yy = y + 160 - i * 60
        lean = 12 * (1 - (yy - y) / h)
        pen(d, [(x + lean, yy), (x + 96 + lean, yy)], 5)
        d.text((x + 128, yy - 20), lv, font=f, fill=PEN)
    pen(d, [(x + 176, y + 176), (x + 176, y + 30)], 3)  # 위로 가는 화살표
    pen(d, [(x + 166, y + 46), (x + 176, y + 30), (x + 186, y + 46)], 3)


def icon_phone(d, x, y):
    """채점하는 휴대폰: 보기 다섯 개와 체크 표시."""
    pen_rect(d, x, y, x + 120, y + 210, 5)
    pen(d, [(x + 45, y + 16), (x + 75, y + 16)], 4)
    f = font(FONT_R, 18)
    for i, c in enumerate("①②③④⑤"):
        d.text((x + 16, y + 34 + i * 28), c, font=f, fill=PEN)
        pen(d, [(x + 44, y + 47 + i * 28), (x + 100, y + 47 + i * 28)], 2)
    pen(d, [(x + 6, y + 102), (x + 22, y + 118), (x + 50, y + 82)], 6, CHECK)
    pen_circle(d, x + 60, y + 190, 9, 3)


def icon_graph(d, x, y):
    """좌표축과 포물선 y = x²."""
    pen(d, [(x, y + 150), (x + 200, y + 150)], 4)
    pen(d, [(x + 100, y + 170), (x + 100, y)], 4)
    pen(d, [(x + 190, y + 144), (x + 200, y + 150), (x + 190, y + 156)], 3)
    pen(d, [(x + 94, y + 10), (x + 100, y), (x + 106, y + 10)], 3)
    pen_curve(d, lambda t: y + 150 - ((t - x - 100) / 32) ** 2 * 12, x + 26, x + 174, 4)
    d.text((x + 134, y + 4), "y=x²", font=font(FONT_B, 24), fill=PEN)


def icon_tools(d, x, y):
    """삼각자와 각도기."""
    pen(d, [(x, y + 120), (x + 150, y + 120), (x, y), (x, y + 120)], 5)
    pen(d, [(x + 18, y + 102), (x + 70, y + 102), (x + 18, y + 52), (x + 18, y + 102)], 3)
    pen_circle(d, x + 240, y + 120, 70, 5, 180, 360)
    pen(d, [(x + 170, y + 120), (x + 310, y + 120)], 5)
    for a in range(200, 360, 20):
        r1, r2 = 58, 70
        pen(d, [(x + 240 + r1 * math.cos(math.radians(a)), y + 120 + r1 * math.sin(math.radians(a))),
                (x + 240 + r2 * math.cos(math.radians(a)), y + 120 + r2 * math.sin(math.radians(a)))], 2)


def icon_note(d, x, y):
    """공책과 연필."""
    pen_rect(d, x, y, x + 150, y + 110, 5)
    pen(d, [(x + 75, y), (x + 75, y + 110)], 3)
    for i in range(3):
        pen(d, [(x + 12, y + 30 + i * 24), (x + 62, y + 30 + i * 24)], 2)
    d.text((x + 88, y + 22), "∑", font=font(FONT_B, 44), fill=PEN)
    pen(d, [(x + 130, y + 150), (x + 220, y + 60)], 7)                    # 연필
    pen(d, [(x + 120, y + 160), (x + 130, y + 150)], 4)


def infinity(d, cx, cy, s=20, w=5):
    """수학 기호 ∞ 를 볼펜으로 그린다(학교급을 잇는 고리)."""
    pts = []
    for i in range(73):
        t = 2 * math.pi * i / 72
        den = 1 + math.sin(t) ** 2
        pts.append((cx + s * 1.6 * math.cos(t) / den, cy + s * 1.6 * math.sin(t) * math.cos(t) / den))
    pen(d, pts, w, amp=0.5)


# ------------------------------------------------------------------ 바탕·글자
def paper() -> Image.Image:
    noise = Image.effect_noise((W, H), 18).convert("L")
    base = Image.new("RGB", (W, H), PAPER)
    light = Image.new("RGB", (W, H), PAPER_LIGHT)
    img = Image.composite(light, base, noise.point(lambda v: 60 if v > 140 else 0))
    img = img.filter(ImageFilter.GaussianBlur(0.8))
    d = ImageDraw.Draw(img)
    for x0 in (W // 3, 2 * W // 3):                                    # 접힌 자국
        d.line([(x0, 0), (x0 + 6, H)], fill=PAPER_LIGHT, width=2)
    d.line([(0, H // 2 - 40), (W, H // 2 - 34)], fill=PAPER_LIGHT, width=2)
    return img


def block_text(d, xy, text, f, depth=7):
    """입체 글자: 오른쪽 아래로 그림자를 겹쳐 쌓는다."""
    x, y = xy
    for k in range(depth, 0, -1):
        d.text((x + k, y + k), text, font=f, fill=SHADOW)
    d.text((x, y), text, font=f, fill=INK)


def highlighter(d, x1, y1, x2, y2):
    d.polygon([(x1, y1 + 4), (x2, y1), (x2 + 6, y2), (x1 - 4, y2 + 4)], fill=LIME)


def make(book: int) -> Image.Image:
    cfg = BOOKS[book]
    img = paper()
    d = ImageDraw.Draw(img)

    # 위쪽 라벨
    f_lab = font(FONT_B, 28)
    tw = d.textlength(cfg["label"], font=f_lab)
    d.rounded_rectangle([60, 52, 60 + tw + 48, 104], radius=26, fill=INK)
    d.text((84, 58), cfg["label"], font=f_lab, fill=PAPER_LIGHT)

    # 그림 영역: 방 안의 선(원근) + 아이콘 + 가운데로 모이는 점선
    pen(d, [(30, 150), (110, 200), (812, 200), (892, 150)], 4)
    pen(d, [(110, 200), (110, 560)], 4)
    pen(d, [(812, 200), (812, 560)], 4)
    icon_graph(d, 140, 222)          # 왼쪽 위
    icon_ladder(d, 410, 222)         # 가운데 위
    icon_phone(d, 660, 226)          # 오른쪽 위
    icon_note(d, 150, 420)           # 왼쪽 아래 (연필 포함)
    icon_tools(d, 430, 418)          # 가운데·오른쪽 아래
    for a, b in [((345, 300), (400, 300)), ((605, 330), (652, 330)), ((300, 400), (330, 440)),
                 ((470, 432), (470, 412)), ((720, 446), (720, 490))]:
        dashed(d, a, b)                                        # 아이콘끼리 잇는 짧은 점선

    # 제목 + 배지('1권'·'2권')
    f_title = font(FONT_B, 140)
    block_text(d, (60, 592), cfg["title"], f_title, depth=8)
    if cfg["badge"]:
        f_badge = font(FONT_B, 72)
        bx = 60 + d.textlength(cfg["title"], font=f_title) + 30
        highlighter(d, bx - 10, 716, bx + d.textlength(cfg["badge"], font=f_badge) + 10, 764)
        block_text(d, (bx, 678), cfg["badge"], f_badge, depth=4)

    # 부제목 (첫 줄에 형광펜)
    f_sub = font(FONT_B, 38)
    y = 830
    for i, line in enumerate(cfg["sub"]):
        lw = d.textlength(line, font=f_sub)
        if i == 0:
            highlighter(d, 56, y + 24, 64 + lw, y + 52)
        d.text((60, y), line, font=f_sub, fill=INK)
        y += 56

    # 아래 물결선
    pen(d, [(i, 1000 + 12 * math.sin(i / 46)) for i in range(0, W + 1, 6)], 5, amp=0.5)

    # 하단: 초등학교 ∞ 중학교 ∞ 고등학교 (상자 없음)
    f_sch = font(FONT_B, 46)
    words = ["초등학교", "중학교", "고등학교"]
    gap = 100
    widths = [d.textlength(w_, font=f_sch) for w_ in words]
    x = (W - (sum(widths) + gap * 2)) / 2
    for i, (w_, ww) in enumerate(zip(words, widths)):
        d.text((x, 1068), w_, font=f_sch, fill=INK)
        x += ww
        if i < 2:
            infinity(d, x + gap / 2, 1100, 20, 5)
            x += gap
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--book", type=int, choices=[1, 2], default=2)
    ap.add_argument("--out", type=Path, default=ROOT / "assets" / "cover.png")
    ap.add_argument("--preview", type=Path)
    a = ap.parse_args()
    img = make(a.book)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    img.save(a.out, optimize=True)
    print("저장:", a.out, img.size)
    if a.preview:
        img.resize((154, 200), Image.LANCZOS).save(a.preview)
        print("썸네일:", a.preview)


if __name__ == "__main__":
    main()
