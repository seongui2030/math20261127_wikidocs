이름을 정리한 문제지 PDF 하나에는 30문항이 들어 있습니다. 이 쪽에서는 PDF 를 **문항 30개로 자르는** 첫 변환기 `10_ebsi_chunk.py` 를 봅니다. 문서를 의미 있는 조각으로 자르는 일을 흔히 **청킹(chunking)** 이라고 부릅니다. 여기서는 조각 하나가 문항 하나입니다.

사람 눈에는 쉬운 일입니다. "1." 부터 "2." 앞까지가 1번입니다. 그런데 PDF 에는 "문단"이나 "문항" 같은 구조가 없습니다. **글자 하나하나와 그 좌표**만 있습니다. 이 쪽의 요점은 그 좌표로 구조를 되살리는 방법입니다.

## 이 장에서 배울 것

- PDF 에서 글자와 좌표를 읽는 법(pdfplumber)
- 2단 편집 쪽을 왼쪽 단 → 오른쪽 단 순서로 읽기
- 문항 번호 위치로 문항 경계 찾기, 쪽 번호 거르기
- 줄이 아니라 **글자 단위**로 문항에 배정하는 까닭(분수)
- 그림 영역과 그림 이름표 찾기
- 결과를 스스로 검사하기(`validate`)

## 다룰 소스코드

앱 저장소(`math20261127`) 기준 경로입니다.

- `scripts/10_ebsi_chunk.py` 의 `page_chars`, `words_of`, `_assign`, `assign_chars`, `page_number_idx`, `find_figures`, `chunk`, `validate`

## 1. PDF 는 글자와 좌표의 목록이다

`pdfplumber` 로 PDF 를 열면 쪽마다 `chars` 목록이 나옵니다. 글자 하나가 사전(dict) 하나입니다.

```python
# scripts/10_ebsi_chunk.py
def page_chars(pdf: Path):
    """쪽마다 (폭, 높이, [글자...]) . 글자는 pdfplumber 의 dict (text, x0, x1, top, bottom, ...)"""
    import pdfplumber
    with pdfplumber.open(str(pdf)) as doc:
        for page in doc.pages:
            yield float(page.width), float(page.height), [c for c in page.chars]
```

글자 사전에서 이 장이 쓰는 값은 다음과 같습니다. 단위는 pt(1pt = 1/72인치, 약 0.35mm)이고, 원점은 쪽 **왼쪽 위**입니다.

| 키 | 뜻 |
|---|---|
| `text` | 글자 하나 |
| `x0`, `x1` | 글자의 왼쪽·오른쪽 끝 가로 위치 |
| `top`, `bottom` | 글자의 위·아래 끝 세로 위치(위에서부터 잰 값) |
| `fontname` | 글꼴 이름. 수식은 `HyhwpEQ`(한글 수식 글꼴) |
| `page_number` | 쪽 번호(1부터) |

필자 자료 98회차의 쪽 크기를 세어 보니 두 가지였습니다.

| 쪽 크기(pt) | 종이 | 회차 |
|---|---|---:|
| 841 x 1190 (842 x 1191 포함) | A3 세로 | 84 |
| 595 x 841 (593 x 840 포함) | A4 세로 | 14 |

크기가 다르면 단 경계와 아래 여백의 위치도 달라집니다. 그래서 코드 곳곳에 고정 숫자 대신 **쪽 폭·높이에 대한 비율**(`w / 2`, `h * 0.915`)을 씁니다.

### 1-1. 수식은 깨진 글자로 나온다

2024년 3월 고1 1번을 이 단계에서 뽑으면 이렇습니다.

```
raw_text : "□□□□ □□□□ 의 값은? [2점] \u2460 □□□□ \u2461 □□□□ \u2462 □□□□ \u2463 □□□□ \u2464 □□□□"
pua_codes: ["E035", "E036", "E037", "E038", "E039", "E03D", "E048", "E05C", "E06D"]
```

`□` 로 적은 자리는 실제로 U+E000~U+F8FF 범위의 글자입니다. 이 범위를 유니코드 **사용자 정의 영역(PUA, Private Use Area)** 이라고 합니다. 한글 수식 글꼴은 숫자·문자·기호를 이 영역의 자기만의 코드로 찍습니다. 예를 들어 이 글꼴에서 `E035` 는 숫자 2 이고 `E05C` 는 근호(√)입니다. 글꼴이 있어야만 제 모양으로 보이고, 글자만 뽑으면 의미를 잃습니다.

이 단계에서는 코드를 **그대로 보존**하고, 어떤 코드가 쓰였는지만 기록합니다.

```python
PUA = re.compile(r"[\uE000-\uF8FF]")
...
        out.append({"number": n, "raw_text": text, "pages": sorted(q["pages"]),
                    "pua_codes": sorted({f"{ord(c):04X}" for c in PUA.findall(text)})})
```

코드를 LaTeX 로 바꾸는 일은 14-3 에서 합니다. 일을 나누면 각 단계를 따로 검사할 수 있습니다. 이 단계는 "문항 경계가 맞는가"만 책임집니다.

## 2. 낱말 만들기: `words_of`

글자를 바로 다루면 "12." 같은 문항 번호도 '1', '2', '.' 세 글자로 흩어집니다. 그래서 먼저 가로로 붙어 있는 글자를 낱말로 묶습니다.

```python
# scripts/10_ebsi_chunk.py 의 words_of (발췌)
    for i, c in enumerate(chars):
        t = c["text"]
        if not t.strip():
            flush()
            continue
        if cur and (c["x0"] - cur[-1][1]["x1"] > 1.5 or c["x0"] < cur[-1][1]["x0"] - 2):
            flush()
        if t == "." and cur and len(cur) <= 2 and all(x["text"].isdigit() for _, x in cur):
            cur.append((i, c))
            flush()
            continue
        cur.append((i, c))
```

- **공백이거나, 앞 글자와 1.5pt 넘게 떨어졌거나, 앞 글자보다 왼쪽으로 돌아가면**(줄이 바뀜) 낱말을 끊습니다.
- **"숫자 1~2개 + 마침표"** 를 만나면 바로 끊습니다. PDF 에 따라 "3.함수"처럼 번호와 본문이 붙어 나오기 때문입니다. 이렇게 해야 문항 번호가 `"3."` 이라는 낱말 하나로 떨어집니다.

문항 번호인지는 이 정규식으로 봅니다.

```python
NUM = re.compile(r"^(\d{1,2})\.$")
```

## 3. 문항 경계 찾기: `_assign`

`_assign` 이 이 파일의 핵심입니다. 쪽마다, 단마다 세 가지를 차례로 정합니다.

### 3-1. 본문 영역과 단 경계

```python
# scripts/10_ebsi_chunk.py 의 _assign (발췌)
        mid = mid_override if mid_override is not None else w / 2
        ...
        body_bot = h * 0.915
        for col in (0, 1):
            in_col = lambda x0: (x0 < mid) == (col == 0)
```

- **단 경계 `mid`** 는 기본적으로 쪽 폭의 절반입니다. 2024년 3월 고1 1쪽을 재어 보면 왼쪽 단 번호는 x = 87, 오른쪽 단 번호는 x = 429 이고, 쪽 폭 841 의 절반은 420 입니다.
- **본문 아래 경계 `body_bot`** 는 쪽 높이의 91.5% 입니다. 그 아래는 쪽 번호·저작권 안내 같은 바닥글입니다.
- **본문 위 경계 `body_top`** 은 2쪽부터 가장 위에 있는 문항 번호보다 8pt 위입니다. 그 위는 "수학 영역" 같은 머리글입니다. 1쪽은 시험 제목이 크게 들어가므로 1쪽의 첫 번호를 따로 잽니다.

A4 판 한 회차(2025년 3월 고2, 폭 593pt)에서는 오른쪽 단 번호가 x = 291 에서 시작해 쪽 절반(296)보다 왼쪽에 있었습니다. 그대로 두면 오른쪽 단 문항이 왼쪽 단으로 들어갑니다. 그래서 오른쪽 단 번호가 절반보다 왼쪽에 있으면 **그 번호 위치 - 3pt** 를 단 경계로 씁니다.

```python
    rnum = [t[0] for (w0, _h, _c), ws in zip(pages, pw) for t in ws if NUM.match(t[4]) and t[0] > w0 * 0.4]
    W0 = pages[0][0] if pages else 0
    mid_override = (min(rnum) - 3) if rnum and min(rnum) < W0 / 2 else None
```

이런 예외는 처음부터 알 수 없습니다. 학년을 늘려 갈 때마다 모든 회차를 돌리고, 이상한 결과가 나온 회차를 열어 보며 찾았습니다. 코드 주석에 회차 이름이 적혀 있는 까닭입니다.

### 3-2. 문항 시작점: 번호는 1씩 커져야 한다

```python
            cand = [t[0] for t in ws if in_col(t[0]) and NUM.match(t[4])]
            left_x = min(cand) if cand else None
            starts, number_chars = [], set()
            for x0, top, x1, bot, txt, idxs in sorted((t for t in ws if in_col(t[0]) and body_top <= t[1] and t[3] <= body_bot), key=lambda t: t[1]):
                m = NUM.match(txt)
                if m and left_x is not None and abs(x0 - left_x) < 4 and int(m.group(1)) == last + 1:
                    last = int(m.group(1))
                    starts.append(((top + bot) / 2, last, top))
```

"숫자." 모양의 낱말은 문항 번호 말고도 많습니다. 본문 속 "1. 2." 같은 조건 번호, 소수 "0.5" 의 일부, 보기 안의 번호가 있습니다. 진짜 문항 번호만 고르는 조건은 세 가지입니다.

1. **단의 맨 왼쪽**(`left_x` 와 4pt 이내)에 있어야 합니다. 문항 번호는 단의 왼쪽 끝에 붙어 있습니다.
2. **바로 앞 번호보다 1 커야** 합니다(`== last + 1`). 위에서 아래로 훑으면서 1, 2, 3 … 순서가 맞을 때만 받습니다.
3. **본문 영역 안**에 있어야 합니다.

`last` 는 쪽과 단을 넘어 이어집니다. 그래서 왼쪽 단 → 오른쪽 단 → 다음 쪽 왼쪽 단 순서로 읽는 것이 저절로 지켜집니다. 순서가 어긋난 번호는 받지 않으므로, 한 번 놓친 번호가 있으면 그 뒤가 모두 이어지지 않고 `validate` 에서 바로 드러납니다.

### 3-3. 글자를 하나씩 배정한다

시작점을 찾았으면 이제 글자 하나하나를 "어느 문항 것인가"로 나눕니다.

```python
            pn_idx = page_number_idx(w, h, chars)
            for i, c in enumerate(chars):
                if i in number_chars or i in pn_idx or not in_col(c["x0"]):
                    continue
                if c["top"] < body_top or c["bottom"] > body_bot:
                    continue
                cy = (c["top"] + c["bottom"]) / 2
                owner = cur
                # 수식 글자는 분수 분자가 문항 번호보다 위로 올라올 수 있어 허용 오차를 크게 둔다
                is_eq = (c.get("fontname", "").split("+")[-1].startswith(("HyhwpEQ", "HancomEQN")))
                tol = 18 if is_eq else 6
                for sy, n in starts:
                    if sy <= cy + tol:
                        owner = n
                if owner is None:
                    continue
                qs[owner]["chars"].append(c)
```

- 글자의 **세로 중심**이 어떤 문항 시작점보다 아래면 그 문항 것입니다. 시작점이 여럿이면 가장 아래 것을 고릅니다.
- `owner = cur` 로 시작하는 것이 중요합니다. `cur` 는 **앞 단에서 이어지는 문항**입니다. 단 위쪽에 있지만 이 단의 첫 번호보다 위에 있는 글자는 앞 단 마지막 문항의 뒷부분입니다.
- **허용 오차** — 문항 첫 줄에 분수가 있으면 분자가 번호보다 위로 올라갑니다. 줄 단위로 자르면 분자가 앞 문항에 붙습니다. 일반 글자는 6pt, 수식 글꼴 글자는 18pt 까지 위로 올라가도 이 문항 것으로 봅니다.

**왜 줄이 아니라 글자인가.** 글자를 먼저 줄로 묶고 줄 단위로 자르는 방법도 있습니다. 하지만 분수·지수·근호가 있는 곳에서는 분자가 윗줄, 분모가 아랫줄로 묶여 갈라지기 쉽습니다. 수식은 세로로 여러 층이라 "줄"이라는 개념이 잘 맞지 않습니다. 글자마다 좌표로 배정하면 이 문제가 사라집니다. 이렇게 모은 글자 목록(좌표 포함)은 14-3 의 수식 복원이 그대로 받아 씁니다.

### 3-4. 문항이 차지하는 영역(`regions`)

```python
            cx0, cx1 = (0.0, mid) if col == 0 else (mid, w)
            ys = [body_top] + [s[2] - 6 for s in starts] + [body_bot]
            for k, o in enumerate([cur] + [s[1] for s in starts]):
                if o is not None and ys[k + 1] - ys[k] > 5:
                    qs[o]["regions"].append((pno, col, cx0, cx1, ys[k], ys[k + 1]))
```

문항마다 (쪽, 단, 가로 범위, 세로 범위) 직사각형 목록도 남깁니다. 다음 문항 시작 6pt 위까지가 한 문항입니다. 단이나 쪽을 넘어가는 문항은 직사각형이 두 개가 됩니다. 이 영역은 그림 찾기(5절)와 문항 이미지 자르기(14-5)에 씁니다.

2024년 3월 고1 의 앞 문항 영역을 실제로 찍어 보면 이렇습니다(소수점 아래 반올림).

```
1번: 1쪽 왼쪽 단  x 0~420   y 251~588    글자 48개
2번: 1쪽 왼쪽 단  x 0~420   y 588~1089   글자 42개
3번: 1쪽 오른쪽 단 x 420~841 y 210~588   글자 85개
4번: 1쪽 오른쪽 단 x 420~841 y 588~1089  글자 94개
5번: 2쪽 왼쪽 단  x 0~420   y 164~588    글자 149개
6번: 2쪽 왼쪽 단  x 0~420   y 588~1089   글자 84개
7번: 2쪽 오른쪽 단 x 420~841 y 164~1089  글자 84개
```

1쪽은 위에 시험 제목이 있어서 본문이 y = 210 근처에서 시작하고, 2쪽은 y = 164 에서 시작합니다. 아래 경계 1089 는 1190 x 0.915 입니다.

## 4. 쪽 번호 거르기: `page_number_idx`

바닥글의 쪽 번호가 본문 영역에 들어오면 문항 끝에 숫자가 붙습니다. 필자 자료의 A4 판이 그랬습니다. 쪽 번호가 "1 12"(전체 12쪽 중 1쪽)처럼 찍히는데, 이 줄이 본문 아래 경계(0.915h) 안쪽에 있었습니다.

```python
# scripts/10_ebsi_chunk.py
def page_number_idx(w: float, h: float, chars) -> set[int]:
    """쪽 번호 글자의 번호들: 아래쪽 12% 안, 가운데 근처, 같은 높이(±3pt)에 숫자만 있는 줄.
    (A4 판(높이 840pt)은 쪽 번호 '1 12' 가 본문 아래 경계(0.915h) 안에 들어와 문항 끝에 붙었음: 2025_03_hs2)"""
    out = set()
    for i, c in enumerate(chars):
        t = c["text"].strip()
        if not (t.isdigit() and c["top"] > h * 0.88 and abs((c["x0"] + c["x1"]) / 2 - w / 2) < w * 0.12):
            continue
        cy = (c["top"] + c["bottom"]) / 2
        if all(d["text"].strip().isdigit() for d in chars if d["text"].strip() and abs((d["top"] + d["bottom"]) / 2 - cy) < 3):
            out.add(i)
    return out
```

세 조건을 모두 만족하는 숫자만 쪽 번호로 봅니다.

1. 쪽 **아래 12%** 안에 있다.
2. 쪽 **가운데 근처**(폭의 ±12%)에 있다.
3. 같은 높이(±3pt)의 다른 글자가 **모두 숫자**다. 본문 마지막 줄에 숫자가 있어도 한글이 섞여 있으면 쪽 번호가 아닙니다.

이 함수를 넣기 전에 만든 2025년 3월 고2 결과가 필자 PC 에 남아 있어서 비교할 수 있었습니다. 옛 결과는 7번과 23번 본문에 쪽 번호 글자(`2`, `12`)가 끼어 있었습니다. 지금 코드로 다시 돌리면 둘 다 사라집니다. 98회차 가운데 결과가 달라진 회차는 이 하나뿐이었습니다.

## 5. 그림과 상자 찾기: `find_figures`

문항 안의 그림은 14-5 에서 잘라 이미지로 만듭니다. 그 전에 이 단계에서 **어디에 그림이 있는지**와 **그림 위의 글자(이름표)** 를 찾아 둡니다.

```python
# scripts/10_ebsi_chunk.py 의 find_figures (발췌)
                objs = [dict(o, kind="image") for o in page.images
                        if inside(o) and o["x1"] - o["x0"] > 12 and o["bottom"] - o["top"] > 12]
                for t in ("curves", "lines", "rects"):
                    for o in getattr(page, t):
                        if not inside(o):
                            continue
                        if t == "lines" and abs(o["x1"] - o["x0"]) < 1.2 and o["bottom"] - o["top"] > 300:
                            continue          # 단 구분선
                        objs.append(dict(o, kind=t))
                ...
                    if not any(o["kind"] == "image" for o in members):
                        if bx1 - bx0 > 2 and bb - bt > 2:
                            res["boxes"].append({"page": pno, "bbox": bbox})
                        continue
```

- PDF 의 그림 재료는 **삽입 이미지**(`images`)와 **선·곡선·사각형**(`lines`, `curves`, `rects`)입니다. 문항 영역 안의 재료를 모아, 서로 4pt 안에 있는 것끼리 한 덩어리로 묶습니다(`_clusters`).
- **이미지가 들어 있는 덩어리 = 그림(figure)**, 선만으로 된 덩어리 = **상자(box)** 로 나눕니다. 처음에는 선으로 그린 그래프도 있을 줄 알았습니다. 그런데 전부 조사해 보니 선만으로 된 것은 모두 조건 상자·`<보기>`·표·조립제법·빈칸 상자였습니다. 그래프와 도형은 모두 이미지였습니다.
- "단답형" 안내 상자처럼 문항 내용이 아닌 상자는 `IGNORE_BOX` 로 뺍니다.
- 쪽 가운데의 세로 단 구분선(길이 300pt 넘는 세로선)은 그림이 아니므로 뺍니다.

### 5-1. 그림 이름표

그래프 위의 `y = f(x)`, `O`, `A`, `B` 같은 글자는 PDF 에서 **본문과 똑같은 글자**로 나옵니다. 그대로 두면 문항 본문 중간에 "O x y A B" 가 끼어듭니다. 그래서 그림 상자 근처(12pt)의 글자 가운데 이름표인 것을 골라냅니다(`_figure_labels`).

- 보기 기호 ①~⑤ 가 있는 줄, 배점 `[4점]` 이 있는 줄은 **절대** 이름표가 아닙니다.
- 한글이 있는 줄은 줄 전체가 그림 상자 안에 있을 때만 이름표입니다.
- 이름표를 덩어리(지수·분수를 포함해 붙어 있는 글자 묶음) 단위로 판정합니다. 수식 일부만 빠져 식이 깨지는 일을 막기 위해서입니다.

그림 안 이름표에 **한글이 5자 이상**이면 이름표가 아니라 내용으로 보고 남깁니다(`labels_kept`). 2024년 3월 고1 14번이 그런 예입니다. 그림이 학생 둘의 대화 말풍선이고, 그 안에 "과수원 A 의 사과 ○개의 당도의 평균은 …" 같은 문제 조건이 들어 있습니다. 이것을 빼면 문제를 풀 수 없습니다.

같은 시험에서 그림·상자가 있는 문항을 세어 보면 30문항 중 20문항입니다. 그중 18번은 그림이 다섯 개였습니다.

## 6. 결과 검사: `validate`

```python
# scripts/10_ebsi_chunk.py
def is_mc(exam: str, number: int) -> bool:
    """객관식 번호. 고1·고2: 1~21. 고3(공통 22 + 선택 8): 1~15, 23~28 (16~22, 29~30 은 단답형)"""
    if grade_of(exam) == 3:
        return number <= 15 or 23 <= number <= 28
    return number <= 21

def validate(items, exam: str = ""):
    probs = []
    nums = [q["number"] for q in items]
    if nums != list(range(1, 31)):
        missing = sorted(set(range(1, 31)) - set(nums))
        probs.append(f"문항 번호 이상(발견 {len(nums)}개, 빠진 번호 {missing})")
    for q in items:
        if is_mc(exam, q["number"]):
            n = len(re.findall(r"[\u2460\u2461\u2462\u2463\u2464]", q["raw_text"]))
            if n != 5:
                probs.append(f"{q['number']}번 객관식 보기 기호 {n}개")
    return probs
```

정답을 모르는 상태에서도 확인할 수 있는 사실이 두 가지 있습니다.

1. **번호가 정확히 1~30** 이어야 합니다. 하나라도 빠지면 경계를 잘못 찾은 것입니다.
2. **객관식은 보기 기호가 정확히 5개** 여야 합니다. 4개면 보기 하나가 다음 문항으로 넘어갔고, 6개 이상이면 다음 문항의 보기가 들어온 것입니다.

객관식 번호는 학년마다 다릅니다. 고1·고2 는 1~21번이 객관식입니다. 고3 은 공통 과목 22문항(1~15 객관식, 16~22 단답형)과 선택 과목 8문항(23~28 객관식, 29~30 단답형)으로 나뉩니다. 이 차이를 `is_mc` 한 곳에 모아 두었습니다. 14-3 의 `12_ebsi_latex.py` 가 보기 다섯 개를 나눌 때도 이 함수를 불러 씁니다.

문항 경계가 틀리면 대부분 이 두 검사 중 하나에 걸립니다. 다만 쪽 번호처럼 숫자 몇 개가 끼어드는 오류는 번호도 보기 수도 그대로라서 이 검사로는 잡히지 않습니다. 그런 오류는 14-4 의 화면 대조에서 사람이 찾습니다.

## 7. 실행과 결과

```powershell
cd D:\math2026113-_pdf\math20261127
pip install pdfplumber
python scripts\10_ebsi_chunk.py --dir data\ebsi\h1 --out data\ebsi\chunks
```

필자 자료로 세 학년을 모두 돌린 결과입니다(2026-12-14, 저장소 밖 폴더에 출력).

```
2020_03_hs1: 문항 30개 OK
2020_06_hs1: 문항 30개 OK
2020_09_hs1: 문항 30개 OK
...
수식 전용 코드 종류(전체): 81개      ← 고1 28회차

수식 전용 코드 종류(전체): 84개      ← 고2 28회차
수식 전용 코드 종류(전체): 90개      ← 고3 42회차
```

- 98회차 모두 `문항 30개 OK` 입니다. 번호 1~30 이 다 있고, 객관식 보기가 모두 5개입니다.
- 결과 파일은 회차마다 `data/ebsi/chunks/<회차>.jsonl` 한 개, 한 줄이 한 문항입니다.

```json
{"exam": "2024_03_hs1", "number": 1, "raw_text": "□□□□ □□□□ 의 값은? [2점] \u2460 □□□□ \u2461 …", "pages": [1], "pua_codes": ["E035", "E036", …]}
```

- **수식 코드 종류**가 고1 81개, 고2 84개, 고3 90개입니다. 학년이 올라갈수록 쓰는 기호가 늘어 코드 종류도 늘어납니다. 이 목록이 14-3 에서 만들 **변환표의 할 일 목록**이 됩니다.

> `--pdf` 로 한 파일만 돌릴 수도 있습니다. 결과 파일 이름은 PDF 이름에서 회차를 떼어 씁니다(`2021_11_hs3_problem_odd.pdf` → `2021_11_hs3.jsonl`).

## 핵심 설명

- **PDF 는 구조가 없다. 좌표로 구조를 되살린다.** 문항 번호의 위치(단의 맨 왼쪽), 순서(1씩 증가), 영역(본문 위·아래 경계)이라는 세 가지 단서로 경계를 찾았습니다.
- **수식이 있는 문서는 줄이 아니라 글자 단위로 다룬다.** 분수·지수는 세로로 여러 층이라 줄 단위 처리는 수식을 찢습니다. 글자마다 좌표로 배정하고 수식 글꼴에는 허용 오차를 더 줍니다.
- **고정 숫자 대신 비율, 예외는 근거와 함께.** 종이 크기가 A3·A4 두 가지라 경계는 쪽 크기에 대한 비율로 정했습니다. A4 단 경계·쪽 번호처럼 꼭 필요한 예외는 주석에 **어느 회차 때문인지** 적어 두었습니다. 나중에 코드를 고치는 사람이 그 회차로 다시 확인할 수 있습니다.
- **정답 없이도 할 수 있는 검사를 먼저 둔다.** "번호 1~30, 객관식 보기 5개"는 정답을 몰라도 확인할 수 있습니다. 변환기를 고칠 때마다 98회차를 다시 돌려 이 검사가 모두 OK 인지 봅니다.
- **한 단계는 한 가지만 책임진다.** 이 단계는 경계만 맞추고 수식은 코드 그대로 둡니다. 수식이 틀리면 14-3, 경계가 틀리면 14-2 를 보면 됩니다.

## 직접 해 보기

14-1 에서 이름을 정리한 문제지 하나로 시작합니다.

```powershell
python scripts\10_ebsi_chunk.py --pdf data\ebsi\h1\2024_03_hs1_problem.pdf --out D:\연습\chunks
```

```
2024_03_hs1: 문항 30개 OK

수식 전용 코드 종류(전체): 37개
```

1. `D:\연습\chunks\2024_03_hs1.jsonl` 을 VS Code 로 열어 보세요. 수식 자리는 네모나 빈칸으로 보이고, 한글·보기 기호·배점은 제대로 보일 것입니다.
2. 문항 하나의 `raw_text` 끝이 다음 문항 앞부분을 먹지 않았는지, 보기 ⑤ 다음에서 끝나는지 PDF 와 비교해 보세요.
3. (더 해 보기) 파이썬에서 `_assign` 을 불러 문항마다 `regions` 를 찍어 보세요. 앞 7문항은 3-4 의 표와 같은 값이 나옵니다. 범위를 `range(1, 31)` 로 넓히면 이 시험에서는 21·26·27번이 단이나 쪽을 넘어가서 직사각형이 두 개씩 나옵니다.

```python
import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location("c", "scripts/10_ebsi_chunk.py")
c = importlib.util.module_from_spec(spec); spec.loader.exec_module(c)
qs = c._assign(Path("data/ebsi/h1/2024_03_hs1_problem.pdf"))
for n in range(1, 8):
    print(n, sorted(qs[n]["pages"]), len(qs[n]["chars"]), [tuple(round(v) for v in r[2:]) for r in qs[n]["regions"]])
```

> 파일 이름이 숫자로 시작하는 `10_ebsi_chunk.py` 는 `import` 문으로 바로 부를 수 없습니다. 그래서 `importlib` 로 파일 경로를 주고 불러옵니다. 14-3 의 `12_ebsi_latex.py` 도 같은 방법으로 이 파일의 함수를 씁니다.
