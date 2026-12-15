앱이 학생의 답을 채점하려면 **정답**이 있어야 하고, 틀린 학생에게 보여 줄 **해설**이 있어야 합니다. EBSi 해설 PDF 에는 둘 다 들어 있습니다. 첫 쪽의 정답표, 그리고 문항별 풀이입니다. 이 쪽에서는 그 둘을 읽고, 읽은 결과가 맞는지 **세 겹으로** 확인합니다.

1. **정답표** — 해설지 첫 쪽의 격자에서 문항별 정답을 읽습니다.
2. **정답 ↔ 해설 자동 대조** — 해설이 끝나는 값과 정답표의 정답이 같은지 기계가 봅니다.
3. **원본 화면 대조** — 사람이 원본 해설 이미지와 변환한 텍스트를 나란히 놓고 한 문항씩 봅니다.

이 장 첫 쪽에서 말한 "정답은 100% 정확해야 한다"는 원칙이 실제로 지켜지는 곳이 여기입니다.

## 이 장에서 배울 것

- 정답표 격자(5칸 x 6줄)에서 객관식 번호·단답 숫자 읽기
- PDF 마다 다른 정답표 형식(교육청·평가원·고3 선택과목) 다루기
- 해설 PDF 를 문항별로 자르고 LaTeX 로 복원하기
- 줄 끝에서 끊긴 낱말을 붙일지 띄울지 정하기
- 해설이 가리키는 답과 정답표를 자동으로 맞춰 보기
- 원본 해설 이미지와 변환 결과를 나란히 놓고 사람이 검토하고 기록하기
- 검토한 뒤 변환 규칙이 바뀌면 "다시 봐야 함"으로 되돌리기

## 다룰 소스코드

앱 저장소(`math20261127`) 기준 경로입니다.

- `scripts/13_ebsi_solution.py` 의 `parse_answers`, `pair_answers`, `split_solutions`, `render_solution`, `resolve_breaks`, `explanation_choice`, `explanation_value`, `finalize`
- `scripts/14_ebsi_review.py` 의 `render`, `sha`, `append`, `latest`
- `data/ebsi/review/` 의 기록 파일 4종(`solution_review.jsonl`, `solution_overrides.jsonl`, `answer_overrides.jsonl`, `stem_overrides.jsonl`)

## 1. 정답표 읽기: `parse_answers`

교육청 학력평가 해설지 첫 쪽에는 이런 격자가 있습니다.

```
 1  ②   2  ⑤   3  ①   4  ③   5  ④
 6  ①   7  ⑤   8  ①   9  ④  10  ②
 ...
26 578  27 153  28  29  29   9  30  91
```

칸마다 [번호][정답]이 짝을 이루고, 한 줄에 5칸씩 6줄입니다. 1~21번은 보기 번호(①~⑤), 22~30번은 단답 숫자입니다. 사람에게는 쉬운 표지만 PDF 에서는 역시 **글자와 좌표**뿐입니다. 게다가 정답표 오른쪽에는 1번 해설이 바로 시작되어 같은 높이에 다른 숫자가 잔뜩 있습니다.

```python
# scripts/13_ebsi_solution.py 의 parse_answers (발췌)
    # 1) 기준 줄 찾기
    head = None
    for t in toks:
        if t["kind"] != "asc" or "".join(c["text"] for c in t["cs"]) != "1":
            continue
        row = sorted([u for u in toks if u["kind"] == "asc" and abs(u["cy"] - t["cy"]) < 3 and u["x0"] >= t["x0"]],
                     key=lambda u: u["x0"])
        nums = ["".join(c["text"] for c in u["cs"]) for u in row]
        if nums[:5] == ["1", "2", "3", "4", "5"]:
            head = row[:5]
            break
    ...
    M = [(u["x0"] + u["x1"]) / 2 for u in head]  # 번호 칸 가운데 (번호는 가운데 정렬)
    R = [u["x1"] for u in head]
    pitch = (M[4] - M[0]) / 4
    y0 = head[0]["cy"] - 8
    x_lo, x_hi = head[0]["x0"] - pitch * 0.4, R[4] + pitch * 0.8
    box = [t for t in toks if x_lo <= t["x0"] <= x_hi and t["cy"] >= y0]
```

1. **기준 줄** — 같은 높이에 `1 2 3 4 5` 가 왼쪽부터 차례로 나오는 줄을 찾습니다. 이 줄에서 다섯 칸의 가로 위치(`M`)와 칸 간격(`pitch`)을 얻습니다.
2. **표의 범위** — 첫 칸 왼쪽부터 다섯째 칸 오른쪽까지만 봅니다. 옆 단 해설의 숫자는 여기서 떨어져 나갑니다.
3. **번호는 순서대로만** — 1, 2, 3 … 30 을 차례로, 그리고 자기 칸 위치(`(번호 - 1) % 5`)에 있을 때만 번호로 받습니다. 14-2 의 문항 번호와 같은 생각입니다.
4. **정답 짝짓기** — 번호 오른쪽부터 다음 칸 시작 전까지, 세로 중심이 9pt 안인 첫 토큰이 정답입니다.

```python
    for n, nt in numbers.items():
        j = (n - 1) % 5
        right = R[j] + pitch - (R[0] - head[0]["x0"]) - 2   # 다음 칸 번호 시작 직전
        cand = [t for t in box if id(t) not in used and nt["x1"] - 1 <= t["x0"] < right
                and abs(t["cy"] - nt["cy"]) < 9 and col(t) is None]
```

### 1-1. 번호 '29' 와 정답 '126' 을 떼어 놓기

단답 정답은 여러 자리 숫자입니다. 그런데 번호 `29` 바로 옆에 정답 `126` 이 붙어 있으면 글자를 이어 붙이다 `29126` 한 덩어리가 됩니다. 그래서 숫자 글자를 묶을 때 **글꼴·크기·기울기가 모두 같아야** 같은 덩어리로 봅니다.

```python
# scripts/13_ebsi_solution.py 의 _toks_of (발췌)
        if (last and k == last["kind"] != "circ" and abs(_cy(c) - last["cy"]) < 3
                # 번호 '29' + 정답 '126' 분리: 글꼴·크기·기울임(번호만 기울인 시험 있음)이 같아야 묶음
                and c["fontname"] == prev["fontname"] and abs(c["size"] - prev["size"]) < 0.3
                and abs(c["matrix"][2] - prev["matrix"][2]) < 0.01
                and c["x0"] > last["cs"][-1]["x0"] + 1 and c["x0"] - last["cs"][-1]["x1"] < 3):
            last["cs"].append(c)
```

`matrix[2]` 는 글자의 기울임(기울임꼴 정도)입니다. 번호만 기울임꼴로 찍은 시험이 있어서 이 값까지 비교합니다. 단답 숫자가 수식 글꼴 코드로 찍힌 시험도 있으므로, 14-3 의 변환표에서 `kind: "digit"` 인 코드를 숫자로 바꿔 읽습니다(`PUA_DIGIT`).

### 1-2. 형식이 다른 정답표

98회차의 정답표가 모두 같은 모양은 아니었습니다. 읽은 방법별로 세어 보면 이렇습니다.

| `answer_source` | 형식 | 문항 수 |
|---|---|---:|
| `table` | 교육청 5칸 x 6줄 격자 | 2,166 |
| `table_list` | 평가원(6·9월 모의평가·수능) 목록 `01. ④ 02. ⑤ …` | 352 |
| `table_select` | 고3 선택과목 구간의 23~30번 정답표 | 320 |
| `table_pdfium` | pdfplumber 가 글자를 못 읽어 pypdfium2 로 다시 읽음 | 42 |
| `manual` | 원본 이미지를 보고 사람이 입력 | 60 |
| 합계 | | 2,940 |

- **고3 선택과목** — 고3 해설지는 공통 과목(1~22번) 뒤에 확률과 통계·미적분·기하 구간이 이어지고, 구간마다 23~30번 정답표가 따로 있습니다. 이 앱은 **확률과 통계만** 씁니다. 그래서 `[확률과 통계]` 머리를 찾아 그 구간의 정답표를 읽고, 미적분·기하 구간부터는 해설에서 잘라 냅니다(`section_headers`, `select_of`).
- **`pair_answers`** — 목록형 정답표는 "번호 → 값" 을 줄 단위로 왼쪽부터 차례로 짝짓습니다. 값 `25` 가 번호처럼 보여도 순서상 값 자리이면 값입니다(주석의 예: `29 25 30 51`).
- **pdfium 보충** — 2021년 11월 고1 해설지는 정답표의 ①~⑤ 를 pdfplumber 가 아예 버렸습니다. 같은 PDF 를 다른 라이브러리(pypdfium2)로 읽으면 이번에는 `榕`, `涌` 같은 한자로 나옵니다. 화면과 대조해 대응표를 만들었습니다.

```python
# 2021_11 정답표의 ①~⑤는 pdfminer(pdfplumber)가 글자를 아예 버리고, pdfium 은 한자로 잘못 읽는다.
# (화면 렌더링과 대조해 확인한 대응. 코드 순서도 ①->⑤ 순)
PDFIUM_CIRC_FIX = {"榕": "①", "涌": "②", "湧": "③", "溶": "④", "熔": "⑤"}
```

- **사람이 입력(`manual`) 60문항** — 2021·2023년 수능 고3 해설지는 글자층이 깨져서(14-1 의 "옛 판 해설") 정답표를 기계로 읽을 수 없었습니다. 원본 이미지를 보고 사람이 `answer_overrides.jsonl` 에 입력했습니다. 두 회차 x 30문항 = 60입니다.

어떤 방법으로 읽었는지를 문항마다 `answer_source` 에 남깁니다. 나중에 정답 오류 신고가 들어오면 이 값부터 봅니다. `table` 이면 격자 읽기, `manual` 이면 사람의 입력을 의심합니다.

## 2. 해설 나누기: `split_solutions`

해설지는 쪽마다 **3단**으로 편집되어 있습니다. 문항 해설은 `2. [출제의도] …` 처럼 번호와 `[출제의도]` 로 시작합니다(평가원 형식은 `2. 출제의도 :`).

```python
START = re.compile(r"(\d{1,2})\.(?:\[출제|출제의도)")   # 평가원 고3 해설은 'N. 출제의도 :'
```

나누는 방법은 14-2 의 문제지와 같습니다. 시작 표지의 위치로 단의 왼쪽 끝을 구하고, 글자를 하나씩 "같은 단에서 바로 위에 있는 시작 표지"의 문항에 배정합니다. 해설지에만 있는 일이 몇 가지 더 있습니다.

```python
# scripts/13_ebsi_solution.py 의 split_solutions (발췌)
        for im in p.images:
            box = (im["x0"], im["top"], im["x1"], im["bottom"])
            # 이미지 안에 한글이 4자 이상이면 본문 위에 걸친 이미지(배경·상자)로 보고 건드리지 않음.
            hang = sum(1 for c in p.chars if _hangul(c["text"])
                       and _in_any((c["x0"] + c["x1"]) / 2, (c["top"] + c["bottom"]) / 2, [box]))
            if hang < 4:
                figs.append(box)
        ...
            if figs and ((_in_any((c["x0"] + c["x1"]) / 2, cy, figs) and not hangul_row(cy, col))
                         or in_fig_band(c, cy, col)):
                continue        # 그림 라벨 (같은 단·같은 높이에 한글이 있으면 본문 줄이라 남김)
```

- **그림 라벨 빼기** — 해설 그림 위의 `A`, `x`, `y = f(x)` 같은 글자는 본문에서 뺍니다. 그림은 14-5 에서 이미지로 따로 붙입니다.
- **같은 높이에 한글이 있으면 남긴다** — 그림 옆 본문 줄의 첨자·분수까지 지워지는 일을 막는 안전장치입니다. 주석에 "8pt 넓히면 그림 옆 본문의 첨자·분자까지 지워졌음(2024_09 9·17·21번)"이라고 적혀 있습니다.
- **쪽 번호** — 14-2 와 같은 문제가 해설지에도 있어서, 아래쪽 가운데의 큰 숫자 위까지만 본문으로 봅니다.

나눈 조각은 14-3 의 `render_question` 으로 LaTeX 로 바꿉니다. 문제 본문과 **같은 변환기**를 쓰므로 문제에서 고친 규칙이 해설에도 그대로 적용됩니다. 증감표만은 해설에 많아서 여기서 `ebsi_tables.convert_tables` 를 한 번 더 부릅니다.

## 3. 줄 끝에서 끊긴 낱말: `resolve_breaks`

HWP 로 만든 해설은 줄이 꽉 차면 **낱말 중간**에서도 줄을 바꿉니다. "계산한" 까지 한 줄, "다." 가 다음 줄입니다. 글자를 줄 단위로 이어 붙이면 사이에 공백이 들어가 "계산한 다." 가 됩니다. 그렇다고 항상 붙이면 진짜 띄어쓰기("따라서 k=5")까지 붙어 버립니다.

변환기는 먼저 **꽉 찬 줄의 끝**에서 다음 줄이 한글로 시작하는 자리에 표지를 남깁니다(`LINE_BREAK`). 그다음 이 자리를 붙일지 띄울지를 **자료 안의 낱말 빈도**로 정합니다.

```python
# scripts/13_ebsi_solution.py 의 resolve_breaks (발췌)
        joined = _strip(a_word + b)
        cj, cb, ca = counts[joined], counts[_strip(b)], counts[_strip(a_word.lstrip("([{'\""))]
        ...
        if ((_strip(b) in JOSA and _strip(b) != "이") or cj > cb or (cj == 0 and _strip(b) in JOSA)
                or (not a_josa_end and ca == 0 and cj > 0)
                ...
            return a + b
        return a + " " + b
```

- `counts` 는 같은 학년의 **줄 안쪽에 있는**(끊기지 않은) 모든 낱말의 빈도입니다. 해설 전부와 문제 본문·보기를 모아 셉니다.
- "계산한"+"다." → 붙인 낱말 "계산한다." 가 자료에 여러 번 있고, "다." 혼자는 드물면 **붙입니다**.
- 뒷조각이 조사·어미(`을`, `를`, `이다`, `이므로` …)뿐이면 붙입니다.
- 앞이 수식으로 끝나고 뒤가 조사면(`$\angle BAC$`+`를`) 붙이고, 아니면 새 낱말로 보고 띄웁니다.

사전 없이 **그 자료 자신을 사전으로 쓰는** 방법입니다. 주석에 함정 하나가 적혀 있습니다. 처음에는 다른 학년 파일까지 빈도에 넣었더니, 학년 파일이 늘어날 때마다 빈도가 바뀌어 **이미 사람이 대조한 해설의 띄어쓰기가 달라졌습니다**(2024_03_hs1 11번). 그래서 같은 학년의 글만 셉니다. 이 일은 6절의 "다시 봐야 함" 장치와도 이어집니다.

## 4. 정답 ↔ 해설 자동 대조

정답표에서 읽은 정답과 해설이 가리키는 답이 같아야 합니다. 정답표를 잘못 읽었거나 해설을 다른 문항에 붙였다면 여기서 어긋납니다.

```python
# scripts/13_ebsi_solution.py (발췌)
def explanation_choice(text: str, choices: list[str] | None):
    """해설이 가리키는 보기 번호와 그 근거.
    1) 해설 맨 끝(마지막 20자)에 ①~⑤가 있으면 그것 ('circle')
    2) 아니면 마지막 수식의 마지막 '=' 뒤 값이 보기 중 정확히 하나와 같으면 그 번호 ('value')"""
    tail = text.rstrip()[-20:]
    circ = [ch for ch in tail if ch in CIRC]
    if circ:
        return CIRC.index(circ[-1]) + 1, "circle"
    ...
    last = maths[-1].split("=")[-1]
    hit = [i + 1 for i, c in enumerate(choices) if _norm(c) and _norm(c) == _norm(last)]
    if len(hit) == 1:
        return hit[0], "value"
    return None, None

def explanation_value(text: str):
    """해설 끝의 값(정수)을 찾는다: 마지막 수식부터 거슬러 올라가며 '= 정수' 로 끝나는 첫 수식."""
```

- **객관식** — 평가원 해설은 끝에 "정답 ②" 가 있습니다. 교육청 해설은 보기 번호 없이 값으로 끝납니다("$x = 10$"). 그때는 마지막 `=` 뒤의 값을 14-3 에서 만든 **보기 다섯 개**와 비교해, 정확히 하나와 같으면 그 번호로 봅니다.
- **단답** — 마지막 `= 정수` 를 정답 정수와 비교합니다.
- 결과는 `answer_check` 에 `ok` / `mismatch` / `no_choice_in_explanation`(자동 대조 불가)로 남깁니다.

2024년 3월 고1 2번이 좋은 예입니다. 정답표에서 읽은 정답은 ⑤이고, 해설은 이렇게 끝납니다.

```
2. [출제의도] 일차방정식의 해를 계산한다. $\frac{x}{2} + 7 = 2 x - 8$에서 $x + 14 = 4 x - 16$ $3 x = 30$ $x = 10$
```

마지막 값 `10` 은 보기 ⑤ `10` 과 같습니다. 정답표와 해설이 서로를 확인해 줍니다.

**자동 대조는 참고용이고, 채점 기준은 언제나 정답표입니다.** 2,940문항 전체의 결과는 이렇습니다.

| `answer_check` | 문항 수 | 뜻 |
|---|---:|---|
| `ok` | 2,840 | 정답표와 해설 끝 값이 같음 |
| `no_choice_in_explanation` | 85 | 객관식인데 해설 끝 값이 보기와 정확히 같지 않음 |
| `no_value_in_explanation` | 9 | 단답인데 해설 끝에서 정수를 못 찾음 |
| `mismatch` | 6 | 정답표와 해설 끝 값이 다름 |

`mismatch` 6문항은 모두 사람이 원본을 보고 **정답표가 맞음**을 확인했습니다. 해설이 정답을 낸 **뒤에** 덧붙인 내용이 있어서 기계가 마지막 값을 잘못 집은 경우입니다. 예를 들어 2020년 3월 고2 25번은 `= 36` 으로 정답을 낸 뒤 "[보충 설명] $x = 7$, $y = - 2$ …" 가 이어져, 기계는 −2 를 해설의 답으로 읽었습니다. 자동 대조 불가 94문항도 대부분 같은 이유입니다. 그중 93문항은 화면 대조에서 확인했고, 남은 1문항은 6절의 "다시 봐야 할 9문항"에 들어 있었고, 다시 대조해 확인했습니다. 자동 대조는 **사람이 먼저 볼 곳을 알려 주는 도구**입니다.

## 5. 원본 화면 대조: `14_ebsi_review.py`

마지막 겹은 사람입니다. 변환 결과가 원본 해설과 **수식 하나, 낱말 하나까지** 같은지 봅니다. 3,000문항 가까이를 PDF 를 열어 찾아가며 보기는 어렵습니다. 그래서 문항 해설 부분만 이미지로 잘라 텍스트와 함께 보여 주는 도구를 만들었습니다.

```python
# scripts/14_ebsi_review.py 의 render (발췌)
    with pdfplumber.open(grade_dir(exam) / f"{exam}_solution.pdf") as pdf:
        sol, _ = m.split_solutions(pdf, drop_figure_labels=False, select=m.select_of(pdf, exam))   # 그림 범위까지 보이게
        lefts = m.column_lefts(m.find_starts(pdf))
        for n in numbers:
            segs = sol.get(n, {}).get("segs", {})
            pieces = []
            for (pi, col) in sorted(segs):
                cs = segs[(pi, col)]
                p = pdf.pages[pi]
                x0 = lefts[col] - 6
                x1 = (lefts[col + 1] - 6) if col + 1 < len(lefts) else p.width - 20
                top = max(0, min(c["top"] for c in cs) - 4)
                bot = min(p.height, max(c["bottom"] for c in cs) + 4)
                pieces.append(p.crop((x0, top, x1, bot)).to_image(resolution=dpi).original.convert("RGB"))
```

- 13번이 해설을 자를 때 쓴 `split_solutions` 를 **그대로** 불러, 그 문항 글자가 차지한 (쪽, 단) 조각마다 영역을 잘라 냅니다. 텍스트로 만든 범위와 이미지로 자른 범위가 같으므로, 이미지에 있는데 텍스트에 없는 내용이 곧 빠진 내용입니다.
- 단이나 쪽을 넘어간 해설은 조각을 세로로 이어 붙여 PNG 하나로 만듭니다.
- 그림 라벨을 지우지 않고(`drop_figure_labels=False`) 잘라서, 그림 범위까지 눈으로 확인할 수 있게 합니다.

명령은 네 가지입니다.

```powershell
python scripts\14_ebsi_review.py show 2024_03 2 22 --img-dir D:\연습\review   # 이미지 저장 + 현재 텍스트
python scripts\14_ebsi_review.py ok 2024_03 2 22                             # 원본과 같음 -> verified
python scripts\14_ebsi_review.py fix 2024_03 5 --text-file 고친해설.txt --note "선분 기호"
python scripts\14_ebsi_review.py fix 2024_03 5 --replace "\overline{AB}" "\overline{AC}"
python scripts\14_ebsi_review.py status                                      # 회차별 진행
```

`show` 의 출력입니다(2026-12-14 실행).

```
=== 2024_03_hs1 2번  이미지: D:\연습\review\2024_03_hs1_02.png
2. [출제의도] 일차방정식의 해를 계산한다. $\frac{x}{2} + 7 = 2 x - 8$에서 $x + 14 = 4 x - 16$ $3 x = 30$ $x = 10$

=== 2024_03_hs1 22번  이미지: D:\연습\review\2024_03_hs1_22.png
22. [출제의도] 이차함수의 그래프의 꼭짓점의 좌표를 구하여 주어진 식의 값을 계산한다. $y = x^{2} - 2 x + 6 =(x^{2} - 2 x + 1)+ 5$ $=(x - 1)^{2} + 5$ 이 이차함수의 그래프의 꼭짓점의 좌표는 $(1,5)$ $a = 1$, $b = 5$ 따라서 $a + b = 6$
```

PNG 에는 원본 해설이 네 줄로 찍혀 있습니다. "x/2 + 7 = 2x − 8 에서 x + 14 = 4x − 16", "3x = 30", "x = 10". 텍스트의 수식을 하나씩 원본과 맞춰 보고, 같으면 `ok`, 다르면 `fix` 로 고칩니다. 22번은 해설 끝 `a + b = 6` 이 정답표의 22번 정답 6 과도 같습니다.

### 5-1. 기록은 쌓기만 한다

```python
# scripts/14_ebsi_review.py
def append(fname: str, rows):
    REVIEW.mkdir(parents=True, exist_ok=True)
    with open(REVIEW / fname, "a", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

def latest(fname: str):
    ...
                out[(r["exam"], r["number"])] = r
    return out
```

- 기록 파일은 **덧붙이기만**(`"a"` 모드) 합니다. 고친 것을 또 고치면 새 줄이 생기고, 읽을 때는 문항마다 **마지막 줄**을 씁니다(`latest`). 지난 판단이 지워지지 않아 언제 무엇을 고쳤는지 남습니다.
- `fix --replace OLD NEW` 는 OLD 가 해설에 **정확히 한 번** 나와야만 바꿉니다. 같은 글자가 두 번 있으면 어느 쪽을 바꿀지 모르므로 기록하지 않고 멈춥니다.
- 고친 해설(`solution_overrides.jsonl`)은 13번을 다시 돌려도 이깁니다(`finalize` 의 `explanation_source = "manual"`).

### 5-2. 대조 결과

`status` 는 회차마다 몇 문항을 봤고 그중 몇 문항을 고쳤는지 보여 줍니다(14장 첫 쪽에 실제 출력이 있습니다).

| 학년 | 대조 | 사람이 고침 | 고친 비율 |
|---|---:|---:|---:|
| 고1·고2·고3 | 2,940 | 566 | 19% |

고친 내용은 주로 이런 것이었습니다.

- 깨진 수식: 행렬, 조립제법, 칸이 많은 표, 큰 괄호로 묶은 정적분 계산
- 다음 문항의 풀이가 이 문항 끝에 붙은 경우(2024년 10월·2026년 3월 고3 에서 실제로 있었음)
- 글자층이 깨진 2021·2023 수능 해설 60문항: 옛 판 PDF 를 그림으로 그려 보며 **전부 손으로** 옮겼습니다. 그림은 빼고 "그래프는 다음과 같다" 문장만 두었습니다.

다섯 문항 중 하나를 고쳤다는 것은, 자동 변환이 아무리 좋아도 **학생에게 내보낼 해설은 사람이 봐야 한다**는 뜻입니다.

## 6. 검토한 뒤 글이 바뀌면: `text_sha` 와 `stale`

사람이 `ok` 를 누른 뒤에 변환 규칙을 고치면 어떻게 될까요? 그 해설의 텍스트가 바뀔 수 있습니다. 그런데 기록에는 여전히 `verified` 가 남아 있습니다. 사람이 **보지 않은 글**에 "확인함" 표시가 붙는 셈입니다.

그래서 `ok`·`fix` 할 때 그 순간 텍스트의 **지문**(SHA-1 앞 12자리)을 함께 남깁니다.

```python
# scripts/14_ebsi_review.py
def sha(text: str) -> str:
    """화면 대조한 그 텍스트의 지문. 규칙이 바뀌어 텍스트가 달라지면 13번이 visual_check='stale' 로 되돌림."""
    import hashlib
    return hashlib.sha1(" ".join(text.split()).encode("utf-8")).hexdigest()[:12]
```

```python
# scripts/13_ebsi_solution.py 의 finalize (발췌)
    rv = (review or {}).get(key)
    q["visual_check"] = rv["status"] if rv else None      # 원본 화면 대조 여부 (None = 아직)
    if rv and rv.get("text_sha"):
        import hashlib
        now = hashlib.sha1(" ".join(q["explanation_latex"].split()).encode("utf-8")).hexdigest()[:12]
        if now != rv["text_sha"]:
            q["visual_check"] = "stale"     # 대조 뒤 규칙이 바뀌어 텍스트가 달라짐 -> 다시 대조해야 함
    q["needs_review"] = bool(q["review_reasons"]) or q["visual_check"] in (None, "stale")
```

13번을 돌릴 때마다 지금 텍스트의 지문을 다시 계산해 기록과 비교합니다. 다르면 `stale`(다시 봐야 함)로 되돌리고 화면에 알립니다. 공백 차이로 경보가 울리지 않도록 공백은 하나로 맞춘 뒤 지문을 만듭니다.

### 6-1. 이 책을 쓰며 실제로 찾은 9문항

이 쪽을 쓰려고 2026-12-14 에 13번을 세 학년 모두 다시 돌렸더니 이런 줄이 나왔습니다.

```
2021_11_hs1: 정답 30/30, 자동경고 1, 화면대조 29/30, 보기번호 불일치 0 대조 뒤 텍스트 바뀜(재대조 필요): [30]
2023_11_hs1: 정답 30/30, 자동경고 1, 화면대조 28/30, 보기번호 불일치 0 대조 뒤 텍스트 바뀜(재대조 필요): [15, 30]
...
전체 840문항: 정답 못 읽음 0, 자동경고 17, 화면대조 완료 836/840, 보기번호 불일치 0
```

세 학년을 합치면 **9문항**(고1 4, 고2 1, 고3 4)이 `stale` 이었습니다. 저장소에 있던 결과 파일에도 똑같이 `stale` 로 들어 있었으므로, 이번에 새로 생긴 일이 아니라 **12월 초부터 그 상태로 적재까지 간** 것입니다. 고1 4문항은 14장 첫 쪽에서 말한 갱신 파일(33행) 가운데 "해설 4" 가 바로 이것들이어서, 운영 DB 에도 바뀐 글이 들어가 있습니다. 백업 파일에서 대조할 때의 텍스트를 찾아 지금 텍스트와 비교해 보니(8문항은 찾았고 1문항은 백업이 없었습니다) 바뀐 내용은 두 가지였습니다.

1. **연립·구간별 식의 정렬 `&` 추가**(고1 4문항) — 14-3 의 `align_cases` 가 나중에 들어가며 `f(x)(x<1)` 이 `f(x) &(x<1)` 로 바뀌었습니다. 화면에 보이는 식은 같고 조건이 가지런해질 뿐입니다.
2. **빠졌던 글이 되살아남**(고3 4문항) — 변환기의 머리글 경계(`header_bottom`) 등을 고친 뒤, 대조할 때는 없던 "이므로", "풀이 :", "합을 구할 수 있는가?", 한 문장 전체("조건 (가)에 의하여 각 학생은 적어도 한 명의 같은 학년 학생과 이웃한다.")가 텍스트에 들어왔습니다.

둘 다 **나빠진 것이 아니라 좋아진 변화**입니다. 하지만 두 번째 경우는 사람이 대조할 때 **글이 빠진 해설을 "원본과 같음"으로 통과시켰다**는 뜻이기도 합니다. 그리고 이때 들어 있던 텍스트는 아직 아무도 원본과 맞춰 보지 않은 글이었습니다. `stale` 장치가 없었다면 이 사실을 알 길이 없었습니다.

### 6-2. 9문항 다시 대조하기

같은 날 9문항을 다시 대조했습니다. 순서는 처음 대조할 때와 같습니다.

```powershell
python scripts\14_ebsi_review.py show 2023_11_hs1 15 30 --img-dir 〈작업폴더〉 --dpi 170
# 이미지와 화면에 찍힌 텍스트를 한 줄씩 맞춰 본 뒤
python scripts\14_ebsi_review.py ok 2023_11_hs1 15 30 --note "12-14 재대조(stale 해소)"
```

회차 이름은 `2020_11_hs2` 처럼 학년까지 모두 적습니다. 학년을 빼면 `_hs1` 로 채워지기 때문입니다.

9문항 모두 지금 텍스트가 원본과 같았습니다. 되살아난 문장도 원본에 그대로 있었습니다. 그림은 원래 텍스트에 넣지 않습니다. 그래서 `fix` 없이 `ok` 만 기록했고, `ok` 는 지금 글의 지문(`text_sha`)을 새로 남깁니다. 13번을 다시 돌려 결과를 확인했습니다.

| 항목 | 다시 대조 전 | 다시 대조 후 |
|---|---|---|
| `visual_check = stale` | 9 | 0 |
| 바뀐 값 | — | 9문항의 `visual_check`(→ `verified`)·`needs_review` 뿐 |
| 본문·해설·정답 | — | 한 글자도 바뀌지 않음 |

DB 의 해설 글은 이미 지금 텍스트와 같습니다. 그래서 학생이 보는 화면은 달라지지 않습니다. 다만 적재 파일과 DB 의 `source_meta` 에는 아직 `stale` 표시가 남아 있습니다. 이 표시를 지우려면 적재 파일을 다시 만들고(17번) 다시 적재(06번 `--refresh`)해야 합니다.

이 일에서 얻은 교훈은 셋입니다.

- **검토 표시는 내용에 묶어 둔다.** "누가 봤다"가 아니라 "**이 글**을 봤다"를 기록해야 합니다. 지문이 그 방법입니다.
- **경보는 다음 단계에서도 막아야 한다.** 13번은 `stale` 을 알렸지만, 적재 파일을 만드는 17번은 이 표시를 보지 않고 모든 문항에 `verified: true` 를 붙였습니다. 다음에 고칠 곳은 17번에서 `stale` 이 남아 있으면 멈추게 하는 것입니다(코드는 아직 고치지 않았습니다).
- **사람의 확인도 완벽하지 않다.** 빠진 문장을 놓친 대조가 있었습니다. 이미지와 텍스트의 **길이가 눈에 띄게 다르면** 알려 주는 검사를 더할 만합니다.

## 핵심 설명

- **정답은 표에서, 확인은 세 겹으로.** 정답표(기계) → 해설 끝 값과 자동 대조(기계) → 원본 화면 대조(사람). 앞의 두 겹이 사람이 먼저 볼 곳을 좁혀 줍니다.
- **어떻게 읽었는지 남긴다.** `answer_source`, `answer_check`, `explanation_source`, `visual_check` 네 값으로 문항마다 근거를 남깁니다. 신고가 오면 이 값부터 봅니다.
- **형식이 다르면 읽는 법을 더하고, 못 읽으면 사람이 넣는다.** 교육청 격자, 평가원 목록, 고3 선택과목, pdfium 보충, 그래도 안 되면 `answer_overrides.jsonl`.
- **사람의 기록은 덧붙이기만 하고, 마지막 줄이 이긴다.** 고친 이력이 남고, 변환기를 다시 돌려도 사람이 고친 것이 덮이지 않습니다.
- **검토는 글의 지문에 묶는다.** 규칙이 바뀌어 글이 달라지면 `stale` 로 되돌아갑니다. 실제로 9문항을 이렇게 찾아 다시 대조했습니다.

## 직접 해 보기

14-1 에서 이름을 정리한 해설지와 14-3 의 결과로 따라 합니다.

```powershell
cd D:\math2026113-_pdf\math20261127
pip install pypdfium2 pillow
python scripts\13_ebsi_solution.py --pdf data\ebsi\h1\2024_03_hs1_solution.pdf --out D:\연습\solutions --latex-dir D:\연습\latex --show 2 22
```

> 해설지 **한 개만** 돌리면 출력 첫 줄 끝에 `대조 뒤 텍스트 바뀜(재대조 필요): [11]` 이 붙고 `화면대조 29/30` 으로 나옵니다. 고장이 아닙니다. 3절의 띄어쓰기 판정은 **이번에 돌린 해설 전부**와 같은 학년 문제 본문에서 어절 빈도를 셉니다. 한 회차만 넣으면 빈도가 달라져 11번의 띄어쓰기가 바뀌고, 6절의 지문 검사가 그것을 잡아낸 것입니다. 저장소와 같은 결과를 보려면 학년 폴더 전체를 돌리세요: `python scripts\13_ebsi_solution.py --dir data\ebsi\h1 --out D:\연습\solutions --latex-dir D:\연습\latex` (1권 실습 압축파일 12-15 판으로 시험: 고1 `화면대조 완료 840/840`, 28개 파일이 저장소와 같음).

1. 출력 첫 줄의 `정답 30/30` 을 확인하고, 해설지 첫 쪽 정답표와 `D:\연습\solutions\2024_03_hs1.jsonl` 의 `answer` 를 몇 개 맞춰 보세요.
2. `answer_check` 가 `ok` 가 아닌 문항을 찾아 해설 끝이 왜 보기와 맞지 않는지 읽어 보세요. 대부분 4절의 "[보충 설명]" 처럼 답을 낸 뒤 글이 더 있는 경우입니다.
3. `14_ebsi_review.py show` 로 한 문항의 PNG 를 만들어 텍스트와 나란히 보고, 같으면 `ok` 를 눌러 보세요. 그다음 13번을 다시 돌리면 그 문항의 `visual_check` 가 `verified` 로 바뀝니다.
4. (더 해 보기) `fix --replace` 로 해설 한 곳을 일부러 바꾼 뒤 13번을 다시 돌려 보세요. `explanation_source` 가 `manual` 로 바뀝니다. 연습이 끝나면 `D:\연습` 이 아니라 저장소의 `data\ebsi\review\` 에 기록이 쌓이니, 연습용 줄을 지우거나 그 폴더를 백업해 두고 시작하세요.

> `14_ebsi_review.py` 의 기록 폴더는 저장소의 `data/ebsi/review/` 로 정해져 있습니다(`--out` 옵션이 없습니다). 연습할 때는 이 점을 기억하세요.
