"""위키독스 표지 만들기: 「수학 비서 1권」·「수학 비서 2권」 공통 (922x1200 PNG).

    python tools/make_cover.py --book 2                 # 2권 -> assets/cover.png
    python tools/make_cover.py --book 1                 # 1권 (1권 저장소에서 실행)
    python tools/make_cover.py --book 2 --preview 작게.png   # 썸네일(154x200)도 함께
    python tools/make_cover.py --book 1 --out assets/cover-v2.png --critters assets/critters --qr 〈책 주소〉
        # 캐릭터 부품(tools/critters.py --parts 로 만든 투명 PNG)을 얹고, 오른쪽 아래에 책 주소 QR 을 넣는다.
        # QR 은 만든 뒤 zxing-cpp 로 다시 읽어 같은지 확인한다. 두 옵션이 없으면 표지는 예전과 같다.
    python tools/make_cover.py --book 1 --a4 --out 〈저장소 밖〉/book1-a4.png --critters assets/critters --qr 〈책 주소〉
        # 판매용 A4(2480x3508). 같은 그림을 확대하지 않고 모든 좌표·굵기·글자 크기에 2480/922 를 곱해 처음부터 그린다.
        # 남는 위아래는 같은 크래프트지 바탕. 글자 자리·겹침 검사는 원래(922x1200) 단위 그대로.

느낌: 크래프트지(베이지) 바탕 + 파란 볼펜 선화 + 점선 연결 + 짙은 갈색 입체 제목 + 연두 형광펜.
그림은 모두 이 스크립트가 선으로 직접 그린다(외부 그림 없음): 학습 사다리(하·중·상), 채점 휴대폰, 포물선 그래프,
삼각자·각도기, 공책과 연필. 하단은 상자 없이 '초등학교 ∞ 중학교 ∞ 고등학교'.
캐릭터는 이 스크립트가 그리지 않는다. 부품 폴더의 PNG 만 읽어 글자와 겹치지 않는 자리에 붙인다(겹치면 멈춤).
필요: pip install pillow (QR 을 넣을 때만 qrcode zxing-cpp 도), Windows 글꼴 맑은 고딕(malgun.ttf, malgunbd.ttf). 1권·2권 저장소에 같은 파일을 둔다. 동물 자리는 책마다 PLACES_BY_BOOK.
"""
from __future__ import annotations

import argparse
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
W, H = 922, 1200
A4 = (2480, 3508)                 # 판매용 전자책 표지 (A4, 300dpi)
A4_SCALE = A4[0] / W              # 가로를 꽉 채우는 배율 (약 2.69)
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


class ScaledDraw:
    """ImageDraw 를 감싸 좌표·선 굵기·글자 크기를 s 배로 키우고 (ox, oy) 만큼 옮겨 그린다.
    그리는 코드는 922x1200 좌표 그대로 쓰고, 길이·상자(textlength·textbbox)도 그 단위로 돌려준다."""

    def __init__(self, d: ImageDraw.ImageDraw, s: float, ox: float = 0.0, oy: float = 0.0):
        self.d, self.s, self.ox, self.oy = d, s, ox, oy
        self._fonts: dict = {}

    def _pt(self, x, y):
        return (self.ox + x * self.s, self.oy + y * self.s)

    def _pts(self, xy):
        xy = list(xy)
        if xy and not isinstance(xy[0], (tuple, list)):            # [x1, y1, x2, y2] 꼴
            xy = list(zip(xy[0::2], xy[1::2]))
        return [self._pt(x, y) for x, y in xy]

    def _w(self, width):
        return max(1, round(width * self.s)) if width else width

    def _f(self, f):
        key = (f.path, f.size)
        if key not in self._fonts:
            self._fonts[key] = ImageFont.truetype(f.path, round(f.size * self.s))
        return self._fonts[key]

    def line(self, xy, fill=None, width=0, joint=None):
        self.d.line(self._pts(xy), fill=fill, width=self._w(width), joint=joint)

    def polygon(self, xy, fill=None, outline=None, width=1):
        self.d.polygon(self._pts(xy), fill=fill, outline=outline, width=self._w(width))

    def rounded_rectangle(self, xy, radius=0, fill=None, outline=None, width=1):
        (x1, y1), (x2, y2) = self._pts(xy)
        self.d.rounded_rectangle([x1, y1, x2, y2], radius=radius * self.s, fill=fill, outline=outline,
                                 width=self._w(width))

    def text(self, xy, text, font=None, fill=None):
        self.d.text(self._pt(*xy), text, font=self._f(font), fill=fill)

    def textlength(self, text, font=None):
        return self.d.textlength(text, font=self._f(font)) / self.s

    def textbbox(self, xy, text, font=None):
        x1, y1, x2, y2 = self.d.textbbox(self._pt(*xy), text, font=self._f(font))
        return ((x1 - self.ox) / self.s, (y1 - self.oy) / self.s, (x2 - self.ox) / self.s, (y2 - self.oy) / self.s)


def _canvas(img: Image.Image, s: float):
    """img 위에 922x1200 좌표로 그릴 붓. s 가 1 이고 크기가 원래와 같으면 그냥 ImageDraw (예전과 똑같음)."""
    d = ImageDraw.Draw(img)
    if s == 1 and img.size == (W, H):
        return d
    return ScaledDraw(d, s, (img.width - W * s) / 2, (img.height - H * s) / 2)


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
def paper(size: tuple[int, int] = (W, H), s: float = 1.0) -> Image.Image:
    """크래프트지 바탕. size 는 그림판 크기, s 는 배율(A4 일 때 결이 너무 잘아지지 않게)."""
    pw, ph = size
    if s == 1:
        noise = Image.effect_noise((pw, ph), 18).convert("L")
    else:                                                              # 원래 결 크기를 유지
        noise = Image.effect_noise((round(pw / s), round(ph / s)), 18).convert("L").resize((pw, ph), Image.BICUBIC)
    base = Image.new("RGB", (pw, ph), PAPER)
    light = Image.new("RGB", (pw, ph), PAPER_LIGHT)
    img = Image.composite(light, base, noise.point(lambda v: 60 if v > 140 else 0))
    img = img.filter(ImageFilter.GaussianBlur(0.8 * s))
    d = ImageDraw.Draw(img)
    lw = max(1, round(2 * s))
    for x0 in (pw // 3, 2 * pw // 3):                                  # 접힌 자국
        d.line([(x0, 0), (x0 + round(6 * s), ph)], fill=PAPER_LIGHT, width=lw)
    d.line([(0, ph // 2 - round(40 * s)), (pw, ph // 2 - round(34 * s))], fill=PAPER_LIGHT, width=lw)
    return img


def block_text(d, xy, text, f, depth=7):
    """입체 글자: 오른쪽 아래로 그림자를 겹쳐 쌓는다."""
    x, y = xy
    n = max(1, round(getattr(d, "s", 1)))              # 크게 그릴 때는 더 촘촘히 겹쳐 계단이 안 보이게
    for i in range(depth * n, 0, -1):
        k = i / n
        d.text((x + k, y + k), text, font=f, fill=SHADOW)
    d.text((x, y), text, font=f, fill=INK)


def highlighter(d, x1, y1, x2, y2):
    d.polygon([(x1, y1 + 4), (x2, y1), (x2 + 6, y2), (x1 - 4, y2 + 4)], fill=LIME)


def _grow(boxes: dict | None, name: str, box) -> None:
    """글자가 차지한 사각형을 boxes[name] 에 더한다(합집합). 동물·QR 이 글자를 가리지 않게 검사할 때 씀."""
    if boxes is None:
        return
    x1, y1, x2, y2 = (round(v) for v in box)
    if name in boxes:
        a = boxes[name]
        x1, y1, x2, y2 = min(a[0], x1), min(a[1], y1), max(a[2], x2), max(a[3], y2)
    boxes[name] = (x1, y1, x2, y2)


def make(book: int, boxes: dict | None = None, scale: float = 1.0,
         size: tuple[int, int] | None = None) -> Image.Image:
    """표지 한 장. boxes 를 주면 글자 영역(label·title·sub1·sub2·school)을 922x1200 단위로 적어 준다.
    scale·size 를 주면(예: A4_SCALE, A4) 같은 그림을 그 배율로 처음부터 그리고, 남는 위아래는 바탕으로 채운다."""
    cfg = BOOKS[book]
    rnd.seed(2026)                                     # 볼펜 떨림을 매번 같게 (배율이 달라도 같은 선)
    size = size or (round(W * scale), round(H * scale))
    img = paper(size, scale)
    d = _canvas(img, scale)

    # 위쪽 라벨
    f_lab = font(FONT_B, 28)
    tw = d.textlength(cfg["label"], font=f_lab)
    d.rounded_rectangle([60, 52, 60 + tw + 48, 104], radius=26, fill=INK)
    d.text((84, 58), cfg["label"], font=f_lab, fill=PAPER_LIGHT)
    _grow(boxes, "label", (60, 52, 60 + tw + 48, 104))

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
    tb = d.textbbox((60, 592), cfg["title"], font=f_title)
    _grow(boxes, "title", (tb[0], tb[1], tb[2] + 8, tb[3] + 8))
    if cfg["badge"]:
        f_badge = font(FONT_B, 72)
        bx = 60 + d.textlength(cfg["title"], font=f_title) + 30
        highlighter(d, bx - 10, 716, bx + d.textlength(cfg["badge"], font=f_badge) + 10, 764)
        block_text(d, (bx, 678), cfg["badge"], f_badge, depth=4)
        bb = d.textbbox((bx, 678), cfg["badge"], font=f_badge)
        _grow(boxes, "title", (bx - 14, bb[1], bb[2] + 16, 768))

    # 부제목 (첫 줄에 형광펜)
    f_sub = font(FONT_B, 38)
    y = 830
    for i, line in enumerate(cfg["sub"]):
        lw = d.textlength(line, font=f_sub)
        if i == 0:
            highlighter(d, 56, y + 24, 64 + lw, y + 52)
            _grow(boxes, "sub1", (52, y + 24, 70 + lw, y + 56))
        d.text((60, y), line, font=f_sub, fill=INK)
        _grow(boxes, f"sub{i + 1}", d.textbbox((60, y), line, font=f_sub))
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
        _grow(boxes, "school", d.textbbox((x, 1068), w_, font=f_sch))
        x += ww
        if i < 2:
            infinity(d, x + gap / 2, 1100, 20, 5)
            _grow(boxes, "school", (x + gap / 2 - 36, 1080, x + gap / 2 + 36, 1120))
            x += gap
    return img


# ------------------------------------------------------------------ 동물 부품·QR 얹기
# 동물 부품(tools/critters.py --parts 로 만든 투명 PNG, 또는 같은 이름·형식의 다른 그림)을 놓을 자리.
# (왼쪽 x, 아래 y, 가로) — 아래 y 를 기준으로 두어 부품 세로가 달라져도 '앉은 자리'가 같다.
PLACES = {
    "cat": (500, 206, 128),        # 방 윗선 너머로 빼꼼
    "hamster": (676, 206, 112),    # 방 오른쪽 위, 윗선에 걸터앉음
    "bear": (520, 1008, 190),      # 부제 둘째 줄 오른쪽, 물결선 위에 엎드림
}
PLACES_BY_BOOK = {
    1: PLACES,
    2: {                           # 2권은 위쪽 라벨이 x 578 까지 길어 고양이·햄스터를 오른쪽으로
        "cat": (600, 206, 120),
        "hamster": (744, 206, 104),
        "bear": (520, 1008, 190),
    },
}
QR_BOX = (752, 792)                # QR 왼쪽 위 (크기는 140px 이상, 아래에 '책 읽기')
QR_MIN = 140
QR_LABEL = "책 읽기"


def _paste_part(img: Image.Image, path: Path, left: int, bottom: int, width: int,
                s: float = 1.0, ox: float = 0.0, oy: float = 0.0):
    """부품을 (left, bottom, width) 자리에 붙인다. 돌려주는 사각형은 922x1200 단위."""
    with Image.open(path) as p:
        p = p.convert("RGBA")
        wpx = round(width * s)
        h = round(p.height * wpx / p.width)
        p = p.resize((wpx, h), Image.LANCZOS)
        bottom_px = round(oy + bottom * s)
        img.paste(p, (round(ox + left * s), bottom_px - h), p)
        return (left, round(bottom - h / s), left + width, bottom)


def make_qr(url: str, min_px: int = QR_MIN) -> Image.Image:
    """QR 코드를 코드로 만든다(오류 정정 M, 여백 4칸). 짙은 갈색 점, 크림 바탕. 한 변 min_px 이상."""
    try:
        import qrcode
    except ImportError:
        raise SystemExit("QR 을 만들려면 먼저: pip install qrcode")
    q = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, border=4, box_size=1)
    q.add_data(url)
    q.make(fit=True)
    m = q.get_matrix()                                  # 여백 포함 칸 목록 (True = 검은 칸)
    n = len(m)
    cell = max(1, -(-min_px // n))                      # 올림: n 칸 x cell >= min_px
    im = Image.new("RGB", (n * cell, n * cell), (250, 238, 214))
    d = ImageDraw.Draw(im)
    for r, row in enumerate(m):
        for c, v in enumerate(row):
            if v:
                d.rectangle([c * cell, r * cell, (c + 1) * cell - 1, (r + 1) * cell - 1], fill=INK)
    return im


def read_qr(img: Image.Image) -> list[str]:
    """표지에서 QR 을 다시 읽는다(zxing-cpp). 표지에 넣은 주소가 그대로 읽히는지 확인용."""
    try:
        import zxingcpp
    except ImportError:
        raise SystemExit("QR 을 다시 읽으려면: pip install zxing-cpp")
    return [r.text for r in zxingcpp.read_barcodes(img)]


def add_extras(img: Image.Image, boxes: dict, critters_dir: Path | None = None,
               qr: str | None = None, places: dict | None = None,
               scale: float = 1.0) -> tuple[Image.Image, dict]:
    """make() 결과 위에 동물 부품과 QR 을 얹는다. 둘 다 없으면 그림을 한 점도 바꾸지 않는다.
    scale 은 make() 에 준 배율과 같아야 한다(A4 면 A4_SCALE). 자리는 그림판 가운데 기준으로 맞춘다.
    돌려주는 것: (표지, 얹은 것들의 사각형 {이름: (x1, y1, x2, y2)}, 922x1200 단위)."""
    placed: dict = {}
    places = PLACES if places is None else places
    s = scale
    ox, oy = (img.width - W * s) / 2, (img.height - H * s) / 2
    if critters_dir is not None:
        missing = [n for n in places if not (Path(critters_dir) / f"{n}.png").exists()]
        if missing:
            raise SystemExit(f"동물 부품이 없습니다: {', '.join(missing)} ({critters_dir}). "
                             f"먼저 만드세요: python tools/critters.py --parts {critters_dir}")
        for name, (left, bottom, width) in places.items():
            placed[name] = _paste_part(img, Path(critters_dir) / f"{name}.png", left, bottom, width, s, ox, oy)
    if qr:
        code = make_qr(qr, round(QR_MIN * s))
        cw = code.width / s                                            # 922x1200 단위의 QR 한 변
        x, y = QR_BOX
        d = _canvas(img, s)
        d.rounded_rectangle([x - 8, y - 8, x + cw + 8, y + cw + 44], radius=12,
                            fill=(250, 238, 214), outline=PEN, width=3)
        img.paste(code, (round(ox + x * s), round(oy + y * s)))
        f = font(FONT_B, 24)
        tw = d.textlength(QR_LABEL, font=f)
        d.text((x + (cw - tw) / 2, y + cw + 6), QR_LABEL, font=f, fill=INK)
        placed["qr"] = (x - 8, y - 8, round(x + cw + 8), round(y + cw + 44))
    for name, box in placed.items():                                   # 마지막 점검: 글자를 가리면 멈춤
        for tname, tb in boxes.items():
            if box[0] < tb[2] and tb[0] < box[2] and box[1] < tb[3] and tb[1] < box[3]:
                raise SystemExit(f"{name} 가 {tname} 글자를 가립니다. PLACES·QR_BOX 를 고치세요.")
    return img, placed


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--book", type=int, choices=[1, 2], default=2)
    ap.add_argument("--out", type=Path, default=ROOT / "assets" / "cover.png")
    ap.add_argument("--preview", type=Path)
    ap.add_argument("--critters", type=Path, help="동물 부품 폴더 (예: assets/critters). 없으면 동물 없이")
    ap.add_argument("--qr", help="QR 에 넣을 주소 (위키독스 책 주소). 없으면 QR 없이")
    ap.add_argument("--a4", action="store_true", help="판매용 A4(2480x3508)로 처음부터 크게 그리기")
    a = ap.parse_args(argv)
    scale, size = (A4_SCALE, A4) if a.a4 else (1.0, None)
    boxes: dict = {}
    img = make(a.book, boxes, scale, size)
    img, placed = add_extras(img, boxes, a.critters, a.qr, PLACES_BY_BOOK[a.book], scale)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    img.save(a.out, optimize=True)
    print("저장:", a.out, img.size)
    if a.qr:
        got = read_qr(img) if _has("zxingcpp") else None
        if got is None:
            print("QR 다시 읽기: 건너뜀 (pip install zxing-cpp)")
        elif got != [a.qr]:
            raise SystemExit(f"QR 을 다시 읽으니 {got} — 넣은 주소와 다릅니다.")
        else:
            print("QR 다시 읽기: 같음")
    if a.preview:
        img.resize((154, round(154 * img.height / img.width)), Image.LANCZOS).save(a.preview)
        print("썸네일:", a.preview)


def _has(module: str) -> bool:
    import importlib.util
    return importlib.util.find_spec(module) is not None


if __name__ == "__main__":
    main()
