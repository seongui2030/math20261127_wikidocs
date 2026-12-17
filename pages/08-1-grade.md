학생의 답은 여러 모양으로 들어옵니다. 객관식은 `3`, ③, `1,5` 로, 주관식은 `1/2`, `0.5`, `x=1/2`, `２/４`(전각) 등으로 들어옵니다. `grade` 는 이 답들을 **같은 모양으로 맞춘 뒤** 정답표와 비교합니다.

## 이 장에서 배울 것

- 객관식 응답을 번호 집합으로 바꾸기(`parse_choice_set`)
- 주관식 답 정규화: 전각 문자·공백·부등호 표기·단위
- `accepted_answers` 로 여러 정답 받기
- `grade` 의 비교 순서

## 1. grade 전체

```python
def grade(q: dict, response: Any) -> bool:
    """정답이면 True. 객관식은 번호 집합 비교(복수 정답 포함).
    단답형: (1) 학생 입력을 LaTeX 로 바꾸고(to_latex) (2) 표준형 글자 비교 (3) 분수·소수 수치 비교
            (4) 근호·π·문자식은 sympy 로 값(식)이 같은지 정확히 비교 (예: 2\\sqrt{3} = \\sqrt{12}). LLM 은 쓰지 않음."""
    if q.get("qtype") == "multiple_choice":
        want = {int(x) for x in str(q.get("answer", "")).split(",") if x.strip().isdigit()}
        got = parse_choice_set(response)
        return bool(want) and got is not None and got == want
    r = normalize_answer(to_latex(response))
    if not r:
        return False
    rf = _as_fraction(r) or _as_fraction(_unitless(r))
    for cand in [q.get("answer", "")] + list(q.get("accepted_answers") or []):
        c = normalize_answer(to_latex(cand))
        if not c:
            continue
        if r == c or _unitless(r) == _unitless(c):
            return True
        cf = _as_fraction(c)
        if rf is not None and cf is not None and rf == cf:
            return True
        if _sym_equal(r, c):
            return True
    return False
```

주관식은 네 단계로 비교합니다. 앞 단계에서 같다고 나오면 바로 정답입니다.

```
학생 답 ──to_latex──▶ normalize_answer ──▶ r
정답·인정 답 각각 ──같은 처리──▶ c

  (2) r == c  또는 단위를 뗀 글자가 같음        (12cm = 12)
  (3) 둘 다 분수·소수면 정확한 분수로 같음     (0.5 = \frac{1}{2})
  (4) 둘 다 식이면 sympy 로 값이 같음          (√12 = 2\sqrt{3})  … 08-2
```

**정답 쪽에도 학생 답과 똑같은 처리를 합니다.** 정답표가 `\dfrac{1}{2}` 로 적혀 있어도 `\frac{1}{2}` 로 바뀌므로, 정답표를 쓴 사람의 표기 습관에 채점이 휘둘리지 않습니다.

## 2. 객관식: 번호 집합

```python
def parse_choice_set(resp: Any) -> set[int] | None:
    """학생의 객관식 응답 -> 번호 집합. 형식이 이상하면 None.
    받는 형식: 3 / "3" / "\u2460" / "1,5" / "1 5" / [1, 5] / {"\u2460","\u2464"}"""
    if resp is None:
        return None
    if isinstance(resp, (list, tuple, set, frozenset)):
        tokens = [str(x) for x in resp]
    else:
        tokens = re.findall(r"\d+|[\u2460\u2461\u2462\u2463\u2464]", str(resp))
    out: set[int] = set()
    for t in tokens:
        if t in CIRCLED:
            out.add(CIRCLED.index(t) + 1)
        elif t.isdigit() and 1 <= int(t) <= 5:
            out.add(int(t))
        else:
            return None
    return out or None
```

실제로 돌려 본 결과입니다.

```
3 -> {3}
'\u2462' -> {3}
'1,5' -> {1, 5}
'1 5' -> {1, 5}
[5, 1] -> {1, 5}
'\u2460\u2464' -> {1, 5}
'7' -> None
'' -> None
None -> None
'15' -> None
정답 1,5 / 응답 '5,1' -> True
정답 1,5 / 응답 '1' -> False
정답 1,5 / 응답 '1,5,2' -> False
```

- **집합으로 비교**하므로 "옳은 것을 모두 고르시오" 문제에서 `5,1` 과 `1,5` 가 같습니다. 하나만 고르거나(`1`) 더 고르면(`1,5,2`) 틀립니다. 부분 점수는 없습니다.
- `15` 는 "1번과 5번" 이 아니라 숫자 15 로 읽혀 범위(1~5) 밖이라 `None` 입니다. 쉼표나 띄어쓰기로 나눠야 합니다. 화면에서는 학생이 보기 버튼을 누르므로 이런 입력이 직접 들어올 일은 거의 없습니다.
- 형식이 이상하면 `None` → `grade` 는 `False`. **오류로 멈추지 않고 '틀림'** 으로 처리합니다.
- 정답이 `1,5` 처럼 쉼표를 포함하면 학생 화면에 "복수 선택" 표시가 붙습니다(`public_view` 의 `multi`, 08-4).

## 3. 주관식 정규화: normalize_answer

```python
def normalize_answer(s: Any) -> str:
    """단답형 비교용 표준형. 공백·$·단위 감싸기·전각 문자·마이너스 기호 차이를 지운다."""
    t = unicodedata.normalize("NFKC", str(s if s is not None else ""))
    t = t.replace("\u2212", "-").replace("\u2013", "-").replace("\u2014", "-")
    t = _TEXT_CMD.sub(r"\1", t).replace("$", "")
    t = t.replace("\\dfrac", "\\frac").replace("\\tfrac", "\\frac")
    t = _STRIP_CMDS.sub("", t)
    # 같은 부등호의 여러 표기를 하나로: \geq·>=·≥ -> \ge, \leq·<=·≤ -> \le, \neq -> \ne, \gt -> >, \lt -> <
    t = re.sub(r"\\geq?(?![a-zA-Z])|>=", r"\\ge ", t)
    t = re.sub(r"\\leq?(?![a-zA-Z])|<=", r"\\le ", t)
    t = re.sub(r"\\neq?(?![a-zA-Z])", r"\\ne ", t)
    t = re.sub(r"\\gt(?![a-zA-Z])", ">", t)
    t = re.sub(r"\\lt(?![a-zA-Z])", "<", t)
    t = re.sub(r"\s+", "", t)
    t = re.sub(r"^[A-Za-z]=", "", t)              # "x=3" 과 "3" 을 같게 본다
    t = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", t)  # 1,000 -> 1000 (쉼표로 나열한 답 "3,7" 은 그대로 둔다)
    return t.rstrip(".")
```

| 입력 | 결과 | 한 일 |
|---|---|---|
| `$x = 3$` | `3` | `$` 제거, 공백 제거, `x=` 제거 |
| `\dfrac{1}{2}` | `\frac{1}{2}` | 분수 명령 통일 |
| `x \geq -2` | `x\ge-2` | 부등호 표기 통일 |
| `x>=-2` | `x\ge-2` | 키보드 부등호도 같은 모양 |
| `１，０００` | `1000` | 전각 → 반각(NFKC), 천 단위 쉼표 제거 |
| `−3.` | `-3` | 유니코드 마이너스 → `-`, 끝 마침표 제거 |
| `\left( 1, 2 \right)` | `(1,2)` | 크기 조절 명령 제거 |
| `3, 7` | `3,7` | 나열한 답의 쉼표는 남김 |
| `\text{5개}` | `5개` | 글자 감싸기 제거 |

(표의 결과는 위 함수를 실제로 돌린 값입니다.)

**순서가 중요합니다.** NFKC 정규화를 맨 앞에 둔 까닭은 전각 숫자 `２` 와 전각 쉼표 `，` 가 먼저 반각으로 바뀌어야 뒤의 정규식이 숫자로 알아보기 때문입니다. 천 단위 쉼표 규칙 `(?<=\d),(?=\d{3}(?!\d))` 은 "쉼표 뒤에 숫자가 **정확히 세 개**" 일 때만 지웁니다. 그래서 `1,000` 은 `1000` 이 되지만, 두 답을 나열한 `3,7` 은 그대로 남아 `37` 과 다르게 채점됩니다.

## 4. 단위와 분수

```python
def _unitless(t: str) -> str:
    """끝에 붙은 단위는 비교에서 뺀다: 50° = 50, 7\u2103 = 7, 12cm = 12, 5개 = 5 (숫자·} 뒤에 붙은 단위만)"""
    t = re.sub(r"\^\{\\circ\}(?:\\mathrm\{C\}|C)?$", "", t)
    return re.sub(rf"(?<=[\d}}]){_UNITS}$", "", t)
```

```
'12cm' -> '12'
'50^{\circ}' -> '50'
'5개' -> '5'
'3x' -> '3x'
```

- 단위는 **끝에 있고, 숫자나 `}` 바로 뒤일 때만** 뗍니다. `3x` 의 `x` 는 단위 목록에 없으므로 그대로입니다. 단위 목록 `_UNITS` 에는 `cm`, `kg`, `개`, `명`, `원`, `가지`, `마리` 등 교과서에 자주 나오는 단위를 넣었습니다.
- 정답이 `12cm` 이고 학생이 `12` 라고 써도 맞습니다. 반대로 정답이 `12` 이고 학생이 `12cm` 라고 써도 맞습니다. 단위를 빠뜨린 것을 감점할지는 수업의 판단이지만, 이 앱은 **값을 아는지**를 봅니다.

```python
def _as_fraction(t: str) -> Fraction | None:
    """정수·소수·분수(\\frac{a}{b}, a/b)를 정확한 분수로. 아니면 None."""
```

```
'\frac{2}{4}' -> 1/2
'0.5' -> 1/2
'-3/6' -> -1/2
'x' -> None
```

파이썬의 `Fraction` 은 소수를 **정확한 분수**로 바꿉니다. `0.5 == 1/2` 를 실수(float)로 비교하면 반올림 오차가 끼어들 수 있지만, 분수로 비교하면 오차가 없습니다. 분모가 0 인 입력은 `ZeroDivisionError` 를 잡아 `None` 으로 돌려, 채점이 멈추지 않습니다(테스트 `test_division_by_zero_is_safe`).

## 5. accepted_answers: 정답이 여러 개일 때

`grade` 는 `answer` 하나만 보지 않고 `[answer] + accepted_answers` 를 차례로 비교합니다. 규칙(정규화)으로 맞출 수 없는 정답 형태는 문항마다 인정 답으로 넣습니다. AI Hub 문항을 보정하는 `scripts/21_aihub_fix.py` 가 실제로 넣는 예입니다.

| 원래 정답 | 더한 인정 답 | 까닭 |
|---|---|---|
| `36상자` | `36` | 숫자 뒤 한글 단위(1~3자)는 생략해도 정답. `_UNITS` 목록에 없는 단위까지 받기 위함 |
| `㉡ 11 \frac{1}{3}` | `㉡`, `11 \frac{1}{3}` | 기호와 값이 함께 적힌 답은 기호만 또는 값만 써도 정답 |
| `이등변삼각형,` | (정답을 `이등변삼각형` 으로 고침) | 원본 끝에 남은 쉼표를 정답과 인정 답에서 모두 지움 |

반대로 **정규화로 해결되는 차이는 인정 답에 넣지 않습니다.** 예를 들어 정답 `㉠` 과 학생이 키보드로 친 `ㄱ` 은 인정 답 없이도 같다고 나옵니다. NFKC 정규화가 둘을 같은 글자(U+1100, 한글 첫소리 ㄱ)로 바꾸기 때문입니다. 규칙으로 되는 것은 규칙으로, 문항마다 다른 것만 인정 답으로 나누면 인정 답 목록이 짧게 유지됩니다.

실제 결과입니다.

```
정답 '\frac{1}{2}'   응답 '0.5'        -> True
정답 '\frac{1}{2}'   응답 '２/４'        -> True
정답 '\frac{1}{2}'   응답 'x=1/2'      -> True
정답 '12cm'           응답 '12'         -> True
정답 '2\sqrt{3}'     응답 '√12'        -> True
정답 'x^{2}+2x'       응답 'x(x+2)'     -> True
정답 '\frac{\pi}{2}' 응답 '1.57'       -> False
정답 '3, 7'           응답 '37'         -> False
정답 '㉠'              응답 'ㄱ'          -> True
정답 '3'              응답 'import os'  -> False
```

- `1.57` 은 π/2 의 **근삿값**이라 틀립니다. 정확한 값을 묻는 문제에서 근삿값을 정답으로 보지 않습니다.
- `import os` 같은 이상한 입력도 오류 없이 '틀림' 입니다. 학생 입력을 계산기로 넘기는 08-2 에서 이 부분을 어떻게 막는지 봅니다.

## 6. 테스트로 지키기

`tests/test_engine.py` 의 채점 테스트 일부입니다.

```python
    def test_short_answer_equivalences(self):
        q = {"qtype": "short_answer", "answer": "\\frac{1}{2}", "accepted_answers": []}
        for r in ("1/2", "0.5", "$\\frac{1}{2}$", " 0.50 ", "\\dfrac{1}{2}", "x=1/2", "２/４"):
            self.assertTrue(grade(q, r), r)
        for r in ("1/3", "", "2", "0.51"):
            self.assertFalse(grade(q, r), r)
```

```python
    def test_multi_choice_is_set_comparison(self):
        q = mc("a", ans="1,5")
        for r in ("1,5", "5,1", "\u2460\u2464", [5, 1], "1 5", {"\u2464", "\u2460"}):
            self.assertTrue(grade(q, r), r)
        for r in ("1", "1,5,2", "5", "15", ""):
            self.assertFalse(grade(q, r), r)
```

**맞아야 하는 답과 틀려야 하는 답을 함께** 적는 것이 요령입니다. 맞는 답만 시험하면 "무엇이든 정답" 이 되는 실수를 잡지 못합니다.

## 핵심 설명

- **같은 모양으로 맞춘 뒤 비교합니다.** 학생 답과 정답에 똑같은 정규화를 거치므로, 표기 차이(전각, `$`, `\dfrac`, `>=`)가 판정에 끼어들지 않습니다.
- **값을 봅니다.** 분수·소수는 `Fraction` 으로, 식은 sympy 로 정확하게 비교하고, 근삿값은 인정하지 않습니다.
- **이상한 입력은 '틀림'** 으로 처리하고, 채점 중에 오류가 나서 화면이 멈추는 일이 없게 했습니다.

## 직접 해 보기

1. 앱 저장소에서 아래를 실행해 결과를 예측과 비교해 보세요.

   ```powershell
   python -c "from app.engine import grade; q={'qtype':'short_answer','answer':'3, 7','accepted_answers':[]}; print(grade(q,'3,7'), grade(q,'7,3'))"
   ```

   두 번째가 `False` 인 까닭을 3절의 정규화에서 찾아보세요. 나열 순서를 바꾼 답도 인정하려면 어디를 고쳐야 할까요?
2. 정답이 `5개` 인 문항에 학생이 `다섯` 이라고 쓰면 `False` 입니다(실행해 확인). 이것을 인정하려면 규칙과 `accepted_answers` 중 어느 쪽을 고치는 것이 좋을지 5절의 기준으로 생각해 보세요.
3. 학교에서 "이 답도 맞는데 틀렸대요" 신고가 왔다고 가정하고, 테스트 한 줄을 먼저 추가해 실패를 확인해 보세요(고치는 것은 그다음입니다).

## 2권에서 더 보기

- 2권 02-2 학생 화면: 기호 버튼과 주관식 입력
