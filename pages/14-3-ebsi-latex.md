14-2 에서 자른 문항의 수식은 `E035`, `E05C` 같은 **글꼴 전용 코드**로 남아 있었습니다. 이 쪽에서는 그 코드를 앱이 화면에 그릴 수 있는 **LaTeX** 로 바꿉니다. EBSi 작업에서 가장 오래 걸리고 가장 많이 고친 단계입니다. 변환기 `12_ebsi_latex.py` 는 약 990줄인데, 주석의 상당 부분이 "어느 회차 몇 번에서 이렇게 깨져서 고쳤다"는 기록입니다.

일은 두 단계로 나눕니다.

| 단계 | 하는 일 | 파일 |
|---|---|---|
| 1단계 | 코드 하나를 글자 하나로: `E035` → `2`, `E048` → `+` | `11_ebsi_eqmap.py`, `configs/ebsi_eq_map.json` |
| 2단계 | 글자들의 **좌표**로 구조 복원: 분수·지수·근호·연립 | `12_ebsi_latex.py` |
| 표 | 칸이 사라진 증감표·부호표를 `array` 로 | `ebsi_tables.py` |

## 이 장에서 배울 것

- 글꼴 코드 변환표를 만드는 방법(글리프를 그려 눈으로 대조)
- 1단계: 수식 글꼴 전용 코드를 글자 단위로 LaTeX 로 치환
- 2단계: 글자 좌표(x·높이·크기)로 분수·거듭제곱·근호·큰 중괄호 복원
- 구조를 **바깥부터** 하나씩 조립하는 방법
- 증감표·부호표처럼 칸이 사라진 표 되살리기
- 모르면 `needs_review` 로 표시하고, 사람이 고친 본문은 따로 보관하기

## 다룰 소스코드

앱 저장소(`math20261127`) 기준 경로입니다.

- `scripts/11_ebsi_eqmap.py` 의 `load_map`, `decode_basic`
- `scripts/12_ebsi_latex.py` 의 `from_char`, `build`, `seq_math`, `align_cases`, `render_question`, `parse_item`, `process_pdf`
- `scripts/ebsi_tables.py` 의 `convert_tables`
- `configs/ebsi_eq_map.json` — 글꼴 코드 변환표

## 1. 변환표 만들기

### 1-1. 코드의 뜻은 어디에도 적혀 있지 않다

사용자 정의 영역(PUA) 코드는 이름 그대로 글꼴을 만든 쪽이 마음대로 정한 번호입니다. `E035` 가 숫자 2 라는 사실은 표준 어디에도 없습니다. 알 수 있는 곳은 **PDF 안에 들어 있는 글꼴의 모양(글리프)** 뿐입니다.

그래서 고1 문제지 28개에 들어 있는 수식 글꼴에서 코드마다 글리프를 그림으로 그리고, 한 장의 표로 모아 눈으로 읽었습니다. 앱 저장소 `docs/수식코드_글리프표_1.png` 의 일부입니다.

![수식 글꼴 코드별 글리프 표. 칸마다 글자 모양과 코드(E000, E035, E05C 등)가 적혀 있다](../assets/14-3-glyph-table.png)

표를 보면 `E000`~`E018` 은 대문자, `E034`~`E03D` 는 숫자 1~9·0, `E05C` 는 근호(√), `E06D` 는 가로선, `E078`~`E07B` 는 큰 중괄호의 조각입니다. 이렇게 읽은 결과를 JSON 하나로 정리했습니다.

```json
// configs/ebsi_eq_map.json (발췌)
{
  "pua": {
    "E000": {"latex": "A", "kind": "letter", "note": "대문자(글리프로 확인한 A~Y)"},
    "E035": {"latex": "2", "kind": "digit"},
    "E048": {"latex": "+", "kind": "operator"},
    "E05C": {"latex": "\\sqrt", "kind": "struct", "note": "근호 기호. 뒤따르는 식을 묶는 것은 2단계(좌표)에서 처리"},
    "E06D": {"latex": "BAR", "kind": "struct", "note": "가로선: 분수선·선분 위 줄(overline)·근호 윗줄. 2단계에서 좌표로 구분"},
    ...
  },
  "unicode": { "≤": "\\le", "≥": "\\ge", "≠": "\\ne", ... }
}
```

- `pua` 에는 코드 106개가 있습니다. 종류는 문자 52, 구조 기호 12, 숫자 10, 그리스 문자 9, 괄호 8, 기호 7, 연산자 6, 가로줄 2 입니다.
- `unicode` 에는 PUA 는 아니지만 LaTeX 명령으로 바꿔야 하는 일반 유니코드 기호 40개가 있습니다(≤ → `\le`).
- **`kind: "struct"`** 가 중요합니다. 근호·가로선·큰 중괄호 조각은 글자 하나로 바꿀 수 없습니다. 무엇을 덮는지, 위아래에 무엇이 있는지는 **좌표**를 봐야 알 수 있으므로 2단계로 넘깁니다.

변환표를 코드가 아닌 **데이터 파일**로 둔 이유가 있습니다. 새 학년 시험에서 모르는 코드가 나오면 코드는 그대로 두고 JSON 한 줄만 더하면 됩니다.

### 1-2. 1단계: 글자 단위 치환

```python
# scripts/11_ebsi_eqmap.py
def decode_basic(text: str, pua=None, uni=None):
    """returns (변환된 글, 변환표에 없는 코드 목록)"""
    if pua is None:
        pua, uni = load_map()
    out, unknown = [], []
    for ch in text:
        o = ord(ch)
        if 0xE000 <= o <= 0xF8FF:
            e = pua.get(f"{o:04X}")
            if e is None:
                unknown.append(f"{o:04X}")
                out.append(f"<?{o:04X}>")
            elif e["kind"] == "struct":
                out.append(f"⟦{e['latex']}⟧")
            else:
                out.append(e["latex"])
        else:
            out.append(uni.get(ch, ch))
    return "".join(out), unknown
```

- 변환표에 있는 코드는 LaTeX 글자로 바꿉니다.
- 구조 기호는 `⟦\sqrt⟧`, `⟦BAR⟧` 처럼 **눈에 띄는 표시**로 남깁니다. 2단계 몫이라는 표시입니다.
- 변환표에 없는 코드는 `<?E07C>` 로 남기고 목록에 모읍니다. 추측해서 비슷한 글자로 바꾸지 않습니다.

이 스크립트의 진짜 쓰임은 **변환표 점검**입니다. 14-2 의 결과 2,940문항 전체를 훑어 변환표에 없는 코드를 셉니다.

```
PS> python scripts\11_ebsi_eqmap.py --chunks data\ebsi\chunks
문항 2940개 점검 / 변환표에 없는 코드: {'E07C': 2, 'E07E': 2, 'E07F': 2, 'E081': 2}
```

남은 네 코드(`E07C`~`E081`)는 여러 줄 높이의 **큰 소괄호 조각**입니다. 글자 하나로 바꿀 수 있는 코드가 아니어서 변환표에는 없고, 2단계 코드가 `BIG_PIECES` 목록으로 알아보고 따로 다룹니다. 2,940문항 가운데 2022년 4월 고3 15번 한 문항에만 나오는 드문 조각입니다.

`--show` 로 1단계 결과를 바로 볼 수 있습니다(2024년 3월 고1).

```
PS> python scripts\11_ebsi_eqmap.py --chunks data\ebsi\chunks --show 2024_03_hs1 1 2
[2024_03_hs1 1번]
⟦\sqrt⟧⟦BAR⟧20 +⟦\sqrt⟧⟦BAR⟧5 의 값은? [2점] (1) 2⟦\sqrt⟧⟦BAR⟧5 (2) 3⟦\sqrt⟧⟦BAR⟧5 ...

[2024_03_hs1 2번]
일차방정식 ⟦BAR⟧2x +7 = 2x- 8 의 해는? [2점] (1) 2 (2) 4 (3) 6 (4) 8 (5) 10
```

글자는 다 읽혔지만 구조는 엉망입니다. 1번의 `⟦\sqrt⟧⟦BAR⟧20` 은 "근호 기호, 그 위 가로선, 20" 이고, 2번의 `⟦BAR⟧2x` 는 사실 분수 x/2 입니다. 분자 x 는 가로선 **위**에, 분모 2 는 **아래**에 있는데, 글자를 왼쪽부터 늘어놓으니 순서가 뒤섞였습니다. 이것을 바로잡는 것이 2단계입니다.

## 2. 2단계: 좌표로 구조 복원

### 2-1. 글자를 토큰으로: `Tok` 와 `from_char`

2단계는 14-2 의 `assign_chars` 가 모은 **글자와 좌표**를 그대로 받습니다. 글자마다 `Tok` 하나를 만듭니다.

```python
# scripts/12_ebsi_latex.py (발췌)
class Tok:
    """한 글자 또는 이미 조립된 덩어리(분수 등)"""
    __slots__ = ("x0", "x1", "top", "bot", "cy", "cx", "size", "eq", "tex", "text", "code", "small", "line", "hangul")

def from_char(c) -> Tok | None:
    ...
    if 0xE000 <= o <= 0xF8FF:
        code = f"{o:04X}"
        e = PUA_MAP.get(code)
        tex = e["latex"] if e else f"?{code}"
        tk = Tok(c["x0"], c["x1"], c["top"], c["bottom"], c["size"], True, tex, t, code)
        if e and e["kind"] == "struct" or code in BRACES:
            tk.tex = ""      # 구조 기호는 따로 처리
        return tk
```

토큰에는 위치(`x0`, `x1`, `top`, `bot`, 중심 `cx`, `cy`), 글자 크기(`size`), 수식 글꼴 여부(`eq`), LaTeX 조각(`tex`), 원래 코드(`code`)가 들어 있습니다. 핵심은 `Tok` 의 설명 한 줄입니다. **"한 글자 또는 이미 조립된 덩어리"**. 분수 하나를 다 조립하면 그 분수 전체가 다시 토큰 **하나**가 되어 바깥 구조의 재료로 쓰입니다.

### 2-2. 조립 순서: `build`

`build` 는 토큰 목록을 받아 구조를 하나씩 덩어리로 바꿉니다. 순서는 다음과 같습니다.

1. **큰 괄호 조각 정리** — 여러 줄 높이 괄호의 빈 조각을 버립니다.
2. **큰 중괄호 → `cases`** — 연립방정식, 구간별로 정의된 함수
3. **Σ** — 위아래의 작은 글자를 한계로 묶기
4. **lim** — `l`·`i`·`m` 세 글자 + 아래 작은 글자(x→a)
5. **순환소수 점** — 아래 숫자에 `\dot{}`
6. **가로선·근호·호** — 분수, `\sqrt`, `\overline`, `\overset{\frown}{}`, 바깥 것부터

### 2-3. 가로선 하나가 네 가지 뜻

`E06D` 가로선 하나가 문맥에 따라 네 가지로 쓰입니다. 2단계에서 가장 까다로운 부분입니다.

| 모양 | 뜻 | LaTeX |
|---|---|---|
| 근호 기호 바로 오른쪽, 근호 위끝 높이 | 근호의 뚜껑 | `\sqrt{20}` |
| 위에도 아래에도 바짝 붙은 글자 | 분수선 | `\frac{x}{2}` |
| 아래에만 바짝 붙은 글자 | 선분·켤레복소수 위 줄 | `\overline{AB}` |
| 짝이 없음 | 알 수 없음 | `needs_review` |

분수선인지 판정하는 부분입니다.

```python
# scripts/12_ebsi_latex.py 의 build 안 groups (발췌)
                above = [t for t in toks if t is not b and in_span(t, b) and b.cy - 16 < t.cy < b.cy - bar_gap(b) and (t.eq or t.code is not None) and not t.hangul]
                # 윗줄 글자는 분자가 아님. 진짜 분자는 가로선에 붙어 있음(아래끝~가로선 간격 ≤ 1.0pt, 대부분 -1~0.5),
                # 한 줄 위 글자는 줄 간격이 좁은 시험(6월)에서도 2pt 이상 떨어짐 (28회 시험별 분포로 확인).
                # (선분 기호 \overline{BM} 이 윗줄 '대각선 AC와 BD' 의 AC 를, D̅C̅ 가 윗줄 'OD' 를 분자로 훔치던 문제)
                if above and b.top - max(t.bot for t in above) > 1.25:
                    above = []
```

- **가로 범위** `in_span` — 글자 중심이 가로선의 왼쪽 끝과 오른쪽 끝 사이에 있어야 합니다.
- **세로 범위** — 가로선 위 16pt 안이면 분자 후보입니다.
- **바짝 붙어 있어야 진짜 분자** — 이 판정 기준이 이 쪽에서 가장 중요한 숫자입니다. 처음에는 "가로선 위 16pt 안"만 봤습니다. 그러자 선분 `BM` 위의 가로선이 **윗줄**의 `AC` 를 분자로 가져가 `\frac{AC}{BM}` 이 되었습니다. 그래서 고1 28회차의 분수에서 "분자 아래끝과 가로선 사이 간격"을 모두 재어 분포를 봤습니다. 진짜 분자는 −1~0.5pt 에 몰려 있었고, 윗줄 글자는 줄 간격이 가장 좁은 시험에서도 2pt 이상 떨어져 있었습니다. 그 사이인 **1.25pt** 를 경계로 정했습니다.

숫자 하나를 정할 때 **데이터의 분포를 보고, 두 무리 사이에 경계를 긋는** 방법입니다. 주석에 그 근거("28회 시험별 분포로 확인")를 적어 두었습니다.

### 2-4. 바깥부터 하나씩

분수 안에 분수, 근호 안에 분수가 있으면 어느 것부터 조립할까요? `build` 의 마지막 반복문이 답입니다.

```python
# scripts/12_ebsi_latex.py 의 build (발췌)
    for _ in range(len(toks) + 5):    # 묶음마다 가로선/근호가 하나 이상 소비되므로 반드시 끝남
        gs = groups()
        if not gs:
            break
        # 다른 묶음의 구성원이 아닌 것만(바깥) 처리
        inner = set()
        for kind, b, s, mem in gs:
            for t in mem:
                inner.add(id(t))
        todo = [g for g in gs if id(g[1]) not in inner and (g[2] is None or id(g[2]) not in inner)]
        ...
        kind, b, s, mem = todo[0]
        if kind == "frac":
            above = [t for t in mem if t.cy < b.cy - bar_gap(b)]
            below = [t for t in mem if t.cy >= b.cy - bar_gap(b)]
            tex = r"\frac{" + line_math(above, ctx) + "}{" + line_math(below, ctx) + "}"
        elif kind == "sqrt":
            tex = r"\sqrt" + root_index(s, consumed) + "{" + line_math(mem, ctx) + "}"
        ...
        node = Tok(min(t.x0 for t in allx), max(t.x1 for t in allx), min(t.top for t in allx), max(t.bot for t in allx),
                   b.size, True, tex)
        toks = [t for t in toks if id(t) not in consumed] + [node]
```

1. 남은 가로선·근호마다 "이것이 덮는 글자들"(`mem`)을 구합니다.
2. **다른 구조의 구성원이 아닌 것**, 곧 가장 바깥 구조 하나를 고릅니다.
3. 그 구조의 분자·분모·근호 안을 `line_math` 로 LaTeX 로 만듭니다. `line_math` 는 다시 `build` 를 부르므로 **안쪽 구조는 재귀로** 먼저 조립됩니다.
4. 결과를 **덩어리 토큰 하나**로 바꿔 목록에 넣고, 쓴 토큰은 뺍니다.
5. 가로선·근호가 남지 않을 때까지 되풀이합니다.

한 바퀴마다 가로선이나 근호가 적어도 하나 줄어들므로 반복은 반드시 끝납니다. 주석에 "60회 제한은 긴 해설에서 모자랐음"이라고 적혀 있습니다. 처음에는 횟수를 60으로 고정했다가, 긴 해설에서 다 못 끝내는 일이 생겨 토큰 수에 비례하게 바꿨습니다.

### 2-5. 지수와 아래첨자: `seq_math`

한 줄 안의 글자를 왼쪽부터 읽으며 **작은 글자**를 찾습니다.

```python
# scripts/12_ebsi_latex.py 의 seq_math (발췌)
    DELIM = {"(", ")", "[", "]", r"\{", r"\}", "|", "{", "}", r"\int"}
    sizes = [round(t.size) for t in toks if t.size and t.size < 16 and t.tex not in DELIM]
    ...
    ref = max(sizes) if sizes else 11
    for t in toks:
        t.small = bool(t.size) and t.size < ref * 0.82 and t.tex != ""
    ...
        if t.small and prev_base is not None:
            kind = "^" if t.cy < prev_base.cy - 1.5 else "_"
```

- 줄에서 가장 큰 보통 글자 크기를 기준(`ref`)으로 잡고, 그 **82% 미만**이면 작은 글자입니다.
- 작은 글자가 앞 글자(밑)보다 **1.5pt 넘게 위**면 지수 `^`, 아니면 아래첨자 `_` 입니다.
- 기준 크기에서 괄호와 적분 기호는 뺍니다. 주석에 이유가 있습니다. 큰 괄호(약 12pt)가 기준이 되자 보통 글자(8pt)가 **전부** 첨자로 판정되어 줄 전체가 `_{...}` 로 뒤엉켰습니다.

같은 방식으로 조합 `{}_{5}C_{2}`(작은 숫자 바로 뒤에 큰 C), 정적분 위끝·아래끝, 지수 속 지수(`2^{-2x^{2}}`)를 처리합니다.

### 2-6. 연립·구간별 함수: `cases` 와 `align_cases`

큰 중괄호 조각(`E078`~`E07B`)이 세로로 이어져 있으면 그 오른쪽의 줄들을 `\begin{cases}` 로 묶습니다. 줄을 나눈 뒤에는 각 행 끝의 조건 괄호 앞에 `&` 를 넣어 조건을 정렬합니다.

```python
# scripts/12_ebsi_latex.py
COND = re.compile(r"<|>|\\le|\\ge|=|\\ne|\\text|\\in|\\notin")

def _cases_row(row: str) -> str:
    """cases 한 행 'f(x)(x < k)' -> 'f(x) & (x < k)': 행 끝의 괄호 묶음이 조건(부등호·등호·글)일 때만."""
    ...
                if head and COND.search(cond) and not head.endswith(("\\left", "^", "_")):
                    return head + " & " + cond
```

괄호 안에 부등호·등호가 있을 때만 조건으로 봅니다. `f(x)(x+1)` 처럼 그냥 곱셈인 괄호에는 `&` 를 넣지 않습니다.

### 2-7. 문항 전체: `render_question` → `parse_item`

`render_question` 은 글자를 줄로 나누고, 줄마다 한글은 글로, 수식 글자는 `$…$` 로 감싸 이어 붙입니다. 그 뒤 `parse_item` 이 문항 구조를 떼어 냅니다.

```python
# scripts/12_ebsi_latex.py 의 parse_item (발췌)
    tex = re.split(r"[＊*※]\s*확인\s*사항", tex)[0].strip()   # 마지막 문항 뒤 '※ 확인 사항' 안내문 (11월·10월 회차)
    tex = re.sub(r"\s*단\s*답\s*형\s*", " ", tex).strip()
    tex = re.sub(r"\(\$([가나다라마])\$\)", r"\\boxed{(\1)}", tex)
    ...
    m = re.search(r"\[\s*\$?\s*(\d)\s*\$?\s*점\s*\]", tex)
    if m:
        pts = int(m.group(1))
    ...
    if (number <= 21 if mc is None else mc) and len(marks) == 5:
        stem = tex[:marks[0].start()].strip()
        for i, mk in enumerate(marks):
            end = marks[i + 1].start() if i + 1 < len(marks) else len(tex)
            choices.append(tex[mk.end():end].strip())
```

- 시험지 끝 "※ 확인 사항" 안내문과 "단답형" 머리 상자 글자를 지웁니다.
- 빈칸 `(가)` 는 `\boxed{(가)}` 로 바꿉니다.
- `[3점]` 에서 **배점**을 뽑습니다. 배점은 14-6 에서 난이도가 됩니다.
- 보기 기호 ①~⑤ 로 **본문과 보기 다섯 개**를 나눕니다. 객관식 여부는 14-2 의 `is_mc` 를 그대로 씁니다.

같은 문항을 `12_ebsi_latex.py --show` 로 보면 1단계와 차이가 분명합니다.

```
PS> python scripts\12_ebsi_latex.py --pdf data\ebsi\h1\2024_03_hs1_problem.pdf --show 1 2
2024_03_hs1: 문항 30개, 검토 필요 0개

[2024_03_hs1 1번] 배점 2
$\sqrt{20} + \sqrt{5}$의 값은?
  1) $2 \sqrt{5}$
  2) $3 \sqrt{5}$
  3) $4 \sqrt{5}$
  4) $5 \sqrt{5}$
  5) $6 \sqrt{5}$

[2024_03_hs1 2번] 배점 2
일차방정식 $\frac{x}{2} + 7 = 2 x - 8$의 해는?
  1) $2$
  ...
```

`⟦BAR⟧2x` 였던 것이 `\frac{x}{2}` 가 되었습니다. 고2 의 구간별 수열은 이렇게 나옵니다(2020년 11월 고2 10번).

```
수열 $\{ a_{n} \}$은 $a_{1} = 4$이고, 모든 자연수 $n$에 대하여
$a_{n+1} = \begin{cases} a_{n} - 3 &(a_{n} \ge 6)\\(a_{n} - 1)^{2} &(a_{n} < 6)\end{cases}$ 을 만족시킨다.
$a_{10}$의 값은?
```

## 3. 칸이 사라진 표: `ebsi_tables.py`

증감표는 PDF 에서 표의 선이 사라지고 글자만 남습니다. 좌표대로 이어 붙이면 이렇게 됩니다.

```
$x \cdots - 1 \cdots 3 \cdots$ $f '(x)+ 0 - 0 +$ $f(x)↗ 5 ↘ - 27 ↗$
```

`convert_tables` 는 이 모양을 찾아 `array` 로 되살립니다.

```python
# scripts/ebsi_tables.py (발췌)
HEAD = re.compile(r"\$(?P<var>[a-z]) (?P<body>[^$]*\\cdots[^$]*)\$")
ROW = re.compile(r"^(?P<name>[a-z](?: *')*\([^()$]*\))(?P<body>.*)$")
...
        if not rows or any(len(c) != len(head) for _, c in rows):
            continue
        lines = [m.group("var") + " & " + " & ".join(head)] + [n + " & " + " & ".join(c) for n, c in rows]
        tex = r"$\begin{array}{c|" + "c" * len(head) + "} " + r" \\ \hline ".join(lines) + r" \end{array}$"
```

- **머리 줄** — `$x …$` 로 시작하고 `\cdots` 가 들어 있는 수식입니다. `\cdots` 하나와 그 사이 글자 묶음 하나가 각각 한 칸입니다.
- **다음 줄** — `f'(x)`, `f(x)` 처럼 함수 이름으로 시작하는 수식입니다. 화살표(↗↘)가 있으면 화살표와 그 사이 묶음이 칸이고, 없으면 `+`·`-`·`0` 하나가 한 칸(부호표)입니다.
- **칸 수가 하나라도 다르면 바꾸지 않습니다.** 칸을 추측해서 채우면 틀린 표가 그럴듯하게 보입니다. 맞지 않는 표는 그대로 두고 사람이 고칩니다.

파일을 직접 실행하면 들어 있는 예로 시험합니다.

```
PS> python scripts\ebsi_tables.py
표로 나타내면 $\begin{array}{c|ccccc} x & \cdots & - 1 & \cdots & 3 & \cdots \\ \hline f '(x) & + & 0 & - & 0 & + \\ \hline f(x) & \nearrow & 5 & \searrow & - 27 & \nearrow \end{array}$ 이고
```

증감표는 문제보다 **해설**에 훨씬 많이 나옵니다. 그래서 이 함수는 14-4 의 해설 변환(`13_ebsi_solution.py`)이 불러 씁니다. 문제 본문의 표는 사람이 고쳤습니다. 예를 들어 고3 의 확률분포표·조사표가 한 줄로 뭉개진 8문항은 원본을 보고 `array` 로 다시 썼습니다(5절).

## 4. 모르면 표시한다: `needs_review`

```python
# scripts/12_ebsi_latex.py 의 process_pdf (발췌)
        reasons = list(ctx.reasons)
        if ck.is_mc(exam, n) and len(choices) != 5:
            reasons.append("객관식 보기 5개를 못 나눔")
        if re.search(r"\?[0-9A-F]{4}", tex):
            reasons.append("변환표에 없는 코드")
        if "$$" in tex:
            reasons.append("빈 수식")
        ...
        out.append({"exam": exam, "number": n, "points": pts, "stem_latex": stem, "choices": choices,
                    "figure_text": fig_text, "stem_source": src,
                    "pages": sorted(qs[n]["pages"]), "needs_review": bool(reasons), "review_reasons": reasons})
```

변환 도중 확신이 없는 곳을 만나면 `ctx.flag("짝을 못 찾은 가로선")` 처럼 이유를 모읍니다. 문항 끝에서 몇 가지를 더 검사해 `needs_review` 와 이유 목록을 남깁니다. **틀린 LaTeX 를 그럴듯하게 만들어 내는 것보다, 모른다고 표시하는 편이 낫습니다.** 표시된 문항은 14-6 에서 등급 C 가 되어 학생에게 나가지 않습니다.

## 5. 사람이 고친 본문: `stem_overrides.jsonl`

좌표로 복원할 수 없는 것도 있습니다. 행렬, 조립제법, 칸이 많은 확률분포표, 그림 이름표가 본문에 섞인 경우 등입니다. 이런 문항은 원본 문항 이미지를 보며 사람이 LaTeX 를 직접 쓰고 `data/ebsi/review/stem_overrides.jsonl` 에 기록합니다.

```python
# scripts/12_ebsi_latex.py 의 process_pdf (발췌)
        ov = overrides.get((exam, n))
        src = "auto"
        if ov:
            stem = ov.get("stem_latex", stem)
            choices = ov.get("choices", choices)
            src = "manual"
            # 수동 기록은 원본 문항 이미지와 대조해 확정한 것이므로 자동 경고를 지움 (보기 개수만 다시 확인)
            reasons = [] if len(choices) == 5 or not ck.is_mc(exam, n) else ["객관식 보기 5개를 못 나눔"]
```

- 변환기를 몇 번 다시 돌려도 사람이 고친 본문이 이깁니다(`stem_source = "manual"`).
- 같은 문항을 여러 번 고치면 **마지막 기록**이 유효합니다(`load_stem_overrides`). 기록을 지우지 않고 쌓으므로 고친 이력이 남습니다.
- 고친 본문에도 "객관식 보기 5개" 검사는 다시 합니다. 사람도 실수합니다.

## 6. 실행과 결과

```powershell
python scripts\12_ebsi_latex.py --dir data\ebsi\h1 --out data\ebsi\latex
```

필자 자료로 세 학년을 다시 돌린 결과입니다(2026-12-14, 저장소 밖 폴더에 출력).

```
2020_03_hs1: 문항 30개, 검토 필요 0개
...
전체 840문항 중 검토 필요 2문항
  - 짝을 못 찾은 근호: 1
  - 짝을 못 찾은 가로선: 1
  - 근호 안에 분수가 있을 수 있음: 1

전체 840문항 중 검토 필요 0문항      ← 고2
전체 1260문항 중 검토 필요 0문항     ← 고3
```

- 다시 만든 결과는 저장소의 `data/ebsi/latex/` 와 98회차 모두 **한 글자도 다르지 않았습니다**. 변환기를 마지막으로 고친 뒤에도 결과가 그대로라는 회귀 확인입니다.
- 검토 필요 2문항(2023년 6월 고1 18번, 2026년 3월 고1 21번)이 14장 첫 쪽 표의 **등급 C 2문항**입니다.
- 사람이 고친 본문은 고1 20, 고2 39, 고3 166, 모두 225문항(7.7%)입니다. 나머지 2,715문항은 자동 변환 결과를 그대로 썼습니다.

자동 변환 2,715문항에 각 구조가 몇 문항에 들어 있는지 세어 보면 이 변환기가 무엇을 해냈는지 보입니다.

| 구조 | 문항 수 | 구조 | 문항 수 |
|---|---:|---|---:|
| 지수 `^{}` | 1,486 | `\overline` | 280 |
| 분수 `\frac` | 1,110 | `cases` | 195 |
| 아래첨자 `_{}` | 769 | `\lim` | 148 |
| 근호 `\sqrt` | 445 | `\sum` | 124 |
| | | 적분 `\int` | 67 |

### 6-1. 이상해 보여도 원본이 맞을 수 있다

결과를 훑다 보면 2021년 3월 고3 4번처럼 `\int_{2}^{-2}` 가 눈에 띕니다. 위끝·아래끝이 뒤집힌 것 같지만 정답표의 정답 ①(−16)으로 계산해 보면 원본이 실제로 이렇게 출제된 문제입니다. 자동 변환 결과가 이상해 보일 때 **변환기를 고치기 전에 원본과 정답부터 확인하는** 습관이 필요합니다. 반대로 정답과 맞지 않으면 그때가 고칠 때입니다. 이 대조를 체계적으로 하는 단계가 14-4 입니다.

## 핵심 설명

- **기호의 뜻은 데이터에서 읽는다.** PUA 코드의 뜻은 표준에 없습니다. PDF 안 글꼴의 글리프를 그려 눈으로 대조해 변환표를 만들고, 변환표는 코드와 분리한 JSON 으로 두었습니다.
- **글자 치환(1단계)과 구조 복원(2단계)을 나눈다.** 1단계는 "모르는 코드가 있는가"만, 2단계는 "구조가 맞는가"만 책임집니다. 문제가 생기면 어느 단계를 볼지 바로 압니다.
- **구조는 바깥부터, 조립한 덩어리는 다시 재료로.** `Tok` 하나가 글자일 수도, 분수 전체일 수도 있게 만들어 중첩 구조를 재귀로 풀었습니다.
- **경계 숫자는 분포를 보고 정한다.** 분자 판정 1.25pt 는 28회차 분수의 간격 분포에서 두 무리 사이에 그은 선입니다. 근거를 주석에 남깁니다.
- **추측하지 않는다.** 모르는 코드는 `<?E07C>`, 칸이 안 맞는 표는 그대로, 짝 없는 가로선은 `needs_review`. 틀린 것을 그럴듯하게 만드는 변환기가 가장 위험합니다.
- **사람이 고친 것은 따로, 마지막 기록이 이긴다.** 자동 변환이 92%를 해내고 사람이 8%를 고쳤습니다. 둘을 섞지 않고 `stem_source` 로 구별해 둡니다.

## 직접 해 보기

14-2 에서 만든 청크와 같은 문제지로 따라 합니다.

```powershell
cd D:\math2026113-_pdf\math20261127
python scripts\11_ebsi_eqmap.py --chunks D:\연습\chunks --show 2024_03_hs1 1 2
python scripts\12_ebsi_latex.py --pdf data\ebsi\h1\2024_03_hs1_problem.pdf --out D:\연습\latex --show 1 2
python scripts\ebsi_tables.py
```

1. 두 결과를 나란히 놓고, `⟦BAR⟧` 가 어떤 문항에서 분수가 되고 어떤 문항에서 `\overline` 이 되는지 찾아보세요.
2. `D:\연습\latex\2024_03_hs1.jsonl` 에서 `stem_latex` 하나를 복사해 수식 미리보기(예: VS Code 의 Markdown 미리보기에 `$…$` 로 붙여 넣기)로 그려 보고 PDF 와 비교해 보세요.
3. (더 해 보기) `scripts\ebsi_tables.py` 맨 아래 예시 문자열에서 `f(x)` 줄의 칸 하나를 지워 보세요. 칸 수가 머리 줄과 달라지면 표로 바꾸지 않고 원래 글을 그대로 내보내는 것을 확인할 수 있습니다.

> `12_ebsi_latex.py` 는 실행할 때 `data/ebsi/review/stem_overrides.jsonl` 을 읽습니다. 이 파일이 없으면 모든 문항이 자동 변환 결과로 나오고, 있으면 사람이 고친 본문이 이깁니다. 여러분 자료에는 이 파일이 없으므로 처음에는 모두 `stem_source: "auto"` 로 나옵니다.
