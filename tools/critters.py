"""하찮은 귀여움 동물 부품: Pillow 로 직접 그린 창작 캐릭터를 투명 PNG 로 만든다.

    python tools/critters.py --parts assets/critters          # 동물마다 투명 PNG 한 장 (표지 합성용 부품)
    python tools/critters.py --sheet 미리보기.png              # 모두 한 장에 (확인용)

- 사람이 아닌 창작 동물만 그린다. 알려진 캐릭터를 따라 하지 않는다.
- 곡선은 3차 베지어를 직접 계산해 점 목록으로 바꾼 뒤 선·다각형으로 그린다.
- 3배(S)로 크게 그린 뒤 줄여서 선을 부드럽게 한다(안티에일리어싱).
- 같은 입력이면 같은 그림: 선의 떨림 난수는 동물 이름으로 씨앗을 고정한다.
- 표지 스크립트(make_cover.py)는 이 파일을 부르지 않고 부품 PNG 만 읽는다.
  그래서 부품을 더 좋은 그림(사람이 그린 그림 포함)으로 바꿔도 같은 이름·형식이면 표지 코드는 그대로다.

동물 하나 더하기: 아래 '동물' 절에 함수를 하나 쓰고 ANIMALS 에 한 줄 더한다(tests/test_critters.py 먼저).
필요: pip install pillow
"""
from __future__ import annotations

import argparse
import math
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from PIL import Image, ImageDraw, ImageFont

S = 3                                      # 크게 그린 뒤 줄이는 배율
PEN = (52, 60, 178)                        # 파란 볼펜 (표지와 같은 색)
FILL = (250, 238, 214)                     # 몸: 밝은 크림
BLUSH = (242, 150, 140)                    # 볼터치
TEAR = (120, 170, 230)                     # 눈물
WHITE = (255, 255, 255)
INK = (66, 44, 50)                         # 이름표 글자 (표지 제목 색)
PAPER = (232, 192, 134)                    # 미리보기 바탕 (표지 크래프트지)
KAPPA = 0.5523                             # 원을 3차 베지어 4개로 나눌 때 조절점 거리 = 반지름 x 0.5523


# ------------------------------------------------------------------ 곡선 계산
def bezier(p0, p1, p2, p3, n: int = 24) -> list[tuple[float, float]]:
    """3차 베지어 곡선 위의 점 n+1 개.
    B(t) = (1-t)^3 P0 + 3(1-t)^2 t P1 + 3(1-t) t^2 P2 + t^3 P3,  t = 0, 1/n, …, 1
    P0·P3 은 곡선이 지나는 끝점, P1·P2 는 곡선을 끌어당기는 조절점이다."""
    pts = []
    for i in range(n + 1):
        t = i / n
        a, b, c, d = (1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t ** 2, t ** 3
        pts.append((a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0],
                    a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]))
    return pts


def ellipse(cx, cy, rx, ry, n: int = 16) -> list[tuple[float, float]]:
    """타원을 베지어 4조각으로 (오른쪽 -> 아래 -> 왼쪽 -> 위 -> 오른쪽). 처음과 끝 점이 같다."""
    kx, ky = rx * KAPPA, ry * KAPPA
    segs = [((cx + rx, cy), (cx + rx, cy + ky), (cx + kx, cy + ry), (cx, cy + ry)),
            ((cx, cy + ry), (cx - kx, cy + ry), (cx - rx, cy + ky), (cx - rx, cy)),
            ((cx - rx, cy), (cx - rx, cy - ky), (cx - kx, cy - ry), (cx, cy - ry)),
            ((cx, cy - ry), (cx + kx, cy - ry), (cx + rx, cy - ky), (cx + rx, cy))]
    pts = []
    for s in segs:
        pts += bezier(*s, n=n)[(1 if pts else 0):]       # 이음매 점은 한 번만
    return pts


# ------------------------------------------------------------------ 볼펜
class Pen:
    """동물 좌표(단위: 부품 상자 안의 점)를 S 배 그림 좌표로 바꿔 그린다. 떨림은 씨앗 고정 난수."""

    def __init__(self, d: ImageDraw.ImageDraw, k: float, seed: str):
        self.d, self.k, self.rng = d, k, random.Random(seed)

    def _p(self, pts, amp=0.0):
        k, r = self.k, self.rng
        return [((x + r.uniform(-amp, amp)) * k, (y + r.uniform(-amp, amp)) * k) for x, y in pts]

    def stroke(self, pts, w=3.0, color=PEN, amp=0.35):
        self.d.line(self._p(pts, amp), fill=color, width=max(1, round(w * self.k)), joint="curve")

    def curve(self, p0, p1, p2, p3, w=3.0, color=PEN):
        self.stroke(bezier(p0, p1, p2, p3), w, color)

    def shape(self, pts, w=4.0, fill=FILL, amp=0.45):
        """닫힌 모양: 크림으로 채우고 볼펜으로 테두리."""
        q = self._p(pts, amp)
        self.d.polygon(q, fill=fill)
        self.d.line(q + [q[0]], fill=PEN, width=max(1, round(w * self.k)), joint="curve")

    def blob(self, cx, cy, rx, ry, w=4.0, fill=FILL):
        self.shape(ellipse(cx, cy, rx, ry), w, fill)

    def solid(self, cx, cy, rx, ry, color=PEN):
        k = self.k
        self.d.ellipse([(cx - rx) * k, (cy - ry) * k, (cx + rx) * k, (cy + ry) * k], fill=color)

    def blush(self, x, y):
        self.solid(x, y, 9, 5, BLUSH)

    def fur(self, x, y, angle, length=9):
        """털 한 가닥: 살짝 휜 짧은 곡선."""
        a = math.radians(angle)
        dx, dy = math.cos(a) * length, math.sin(a) * length
        bend = (-dy * 0.25, dx * 0.25)
        self.curve((x, y), (x + dx / 3 + bend[0], y + dy / 3 + bend[1]),
                   (x + 2 * dx / 3 + bend[0], y + 2 * dy / 3 + bend[1]), (x + dx, y + dy), w=2)


# ------------------------------------------------------------------ 동물
def hamster(p: Pen):
    """멍함: 너무 멀리 떨어진 점 눈, 작은 ㅅ 입, 머리 위 '...'"""
    for ex in (68, 192):                                             # 작은 귀
        p.blob(ex, 62, 18, 14)
    p.shape(bezier((130, 52), (215, 52), (230, 118), (228, 140))     # 찹쌀떡 몸: 위는 둥글고 아래는 납작
            + bezier((228, 140), (226, 196), (190, 214), (130, 214))[1:]
            + bezier((130, 214), (70, 214), (34, 196), (32, 140))[1:]
            + bezier((32, 140), (30, 118), (45, 52), (130, 52))[1:-1])
    for x, a in ((118, -110), (130, -90), (142, -70)):               # 정수리 털 세 가닥
        p.fur(x, 54, a, 10)
    p.solid(82, 128, 5, 5)                                           # 멀리 떨어진 눈
    p.solid(178, 128, 5, 5)
    p.stroke([(124, 150), (130, 144), (136, 150)], w=3)              # ㅅ 입
    p.blush(66, 152)
    p.blush(194, 152)
    for i in range(3):                                               # 멍 ...
        p.solid(196 + i * 16, 26, 3, 3)
    for fx in (100, 160):                                            # 짧은 앞발
        p.blob(fx, 210, 14, 10, w=3)


def cat(p: Pen):
    """억울함: 안쪽이 올라간 눈썹, 물기 어린 큰 눈, 물결 입, 눈물 한 방울, 처진 수염"""
    for sx in (-1, 1):                                               # 귀: 바깥 변이 살짝 휜 세모
        bx, tx, ix = 130 + sx * 80, 130 + sx * 66, 130 + sx * 26
        p.shape(bezier((bx, 118), (bx + sx * 4, 90), (tx + sx * 4, 50), (tx, 40))
                + bezier((tx, 40), (tx - sx * 14, 52), (ix + sx * 10, 74), (ix, 84))[1:], w=4)
        p.fur(tx - sx * 18, 70, -90 - sx * 20, 8)                    # 귀 안 털 한 가닥
    p.blob(130, 150, 92, 76)
    for sx in (-1, 1):
        ex = 130 + sx * 34
        p.solid(ex, 146, 11, 12)                                     # 큰 눈
        p.solid(ex + sx * 2 - 1, 141, 4, 4, WHITE)                   # 눈의 빛(물기)
        p.curve((ex - sx * 17, 113), (ex - sx * 6, 112), (ex + sx * 4, 118), (ex + sx * 13, 124), w=4)  # 억울 눈썹
    p.stroke([(112 + i * 6, 182 + (4 if i % 2 else 0)) for i in range(7)], w=3)   # 물결 입
    p.blush(72, 170)
    p.blush(188, 170)
    tx, ty = 170, 172                                                # 눈물
    p.shape(bezier((tx, ty - 10), (tx - 3, ty - 3), (tx - 8, ty + 2), (tx - 7, ty + 6))
            + bezier((tx - 7, ty + 6), (tx - 6, ty + 13), (tx + 6, ty + 13), (tx + 7, ty + 6))[1:]
            + bezier((tx + 7, ty + 6), (tx + 8, ty + 2), (tx + 3, ty - 3), (tx, ty - 10))[1:-1],
            w=0.01, fill=TEAR, amp=0)
    for sx in (-1, 1):                                               # 수염: 아래로 축 처짐
        for dy in (0, 12):
            x0, y0 = 130 + sx * 66, 158 + dy
            p.curve((x0, y0), (x0 + sx * 14, y0 + 2), (x0 + sx * 28, y0 + 8 + dy * 0.4), (x0 + sx * 40, y0 + 14 + dy * 0.6), w=2)


def bear(p: Pen):
    """귀찮음: 바닥에 납작 엎드림, 반쯤 감은 일자 눈, 무표정 입, 한숨 구름"""
    for ex in (90, 230):                                             # 귀
        p.blob(ex, 82, 20, 18)
        p.stroke(ellipse(ex, 82, 9, 8, n=8), w=2)
    for x, a in ((150, -115), (160, -90), (170, -65)):               # 정수리 털
        p.fur(x, 70, a, 9)
    p.blob(160, 126, 118, 58)                                        # 납작한 몸
    for sx in (-1, 1):
        ex = 160 + sx * 30
        p.stroke([(ex - 13, 118), (ex + 13, 118)], w=4)              # 일자 눈
        p.curve((ex - 12, 120), (ex - 6, 126), (ex + 6, 126), (ex + 12, 120), w=2)   # 무거운 눈꺼풀
    p.stroke([(150, 146), (170, 146)], w=3)                          # 무표정 입
    p.blush(98, 140)
    p.blush(222, 140)
    for fx in (74, 246):                                             # 늘어진 앞발
        p.blob(fx, 176, 26, 13)
    cx, cy = 268, 36                                                 # 한숨 구름
    for dx, dy, r in ((0, 0, 13), (16, -6, 10), (28, 4, 8)):
        p.stroke(ellipse(cx + dx, cy + dy, r, r * 0.8, n=8), w=2)


@dataclass(frozen=True)
class Animal:
    draw: Callable[[Pen], None]
    mood: str
    box: tuple[int, int]                   # 부품 상자(동물 좌표 단위): 가로, 세로


ANIMALS: dict[str, Animal] = {
    "hamster": Animal(hamster, "멍함", (260, 236)),
    "cat": Animal(cat, "억울함", (260, 236)),
    "bear": Animal(bear, "귀찮음", (320, 200)),
}


# ------------------------------------------------------------------ 부품·미리보기
def part(name: str, width: int = 240) -> Image.Image:
    """동물 하나를 투명 배경 RGBA 로. 가로 width, 세로는 부품 상자 비율대로."""
    if name not in ANIMALS:
        raise KeyError(f"모르는 동물 '{name}'. 고를 수 있는 이름: {', '.join(ANIMALS)}")
    a = ANIMALS[name]
    height = round(width * a.box[1] / a.box[0])
    k = width * S / a.box[0]
    big = Image.new("RGBA", (width * S, height * S), (0, 0, 0, 0))
    a.draw(Pen(ImageDraw.Draw(big), k, name))
    return big.resize((width, height), Image.LANCZOS)


def save_parts(folder: Path, width: int = 240) -> list[Path]:
    folder.mkdir(parents=True, exist_ok=True)
    paths = []
    for name in ANIMALS:
        p = folder / f"{name}.png"
        part(name, width).save(p)
        paths.append(p)
    return paths


def sheet(width: int = 240) -> Image.Image:
    """모든 동물을 크래프트지 위에 나란히, 아래에 표정 이름."""
    parts = [(n, part(n, width)) for n in ANIMALS]
    pad, label = 30, 50
    h = max(im.height for _, im in parts) + pad * 2 + label
    out = Image.new("RGB", (len(parts) * (width + pad) + pad, h), PAPER)
    d = ImageDraw.Draw(out)
    try:
        f = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 24)
    except OSError:
        f = ImageFont.load_default()
    for i, (n, im) in enumerate(parts):
        x = pad + i * (width + pad)
        out.paste(im, (x, h - label - im.height - 6), im)
        t = ANIMALS[n].mood
        d.text((x + (width - d.textlength(t, font=f)) / 2, h - label + 8), t, font=f, fill=INK)
    return out


def main():
    ap = argparse.ArgumentParser(description="하찮은 귀여움 동물 부품 만들기")
    ap.add_argument("--parts", type=Path, help="부품 PNG 를 저장할 폴더 (예: assets/critters)")
    ap.add_argument("--sheet", type=Path, help="모든 동물을 한 장에 그린 미리보기 PNG")
    ap.add_argument("--width", type=int, default=240)
    a = ap.parse_args()
    if not a.parts and not a.sheet:
        ap.error("--parts 나 --sheet 중 하나는 주세요")
    if a.parts:
        for p in save_parts(a.parts, a.width):
            print("부품:", p)
    if a.sheet:
        sheet(a.width).save(a.sheet)
        print("미리보기:", a.sheet)


if __name__ == "__main__":
    main()
