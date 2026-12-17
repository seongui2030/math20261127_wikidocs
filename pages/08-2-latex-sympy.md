정답표는 LaTeX 로 적혀 있습니다(`2\sqrt{3}`, `\frac{1+\sqrt{5}}{2}`). 학생은 키보드와 화면의 기호 버튼으로 `2√3`, `(1+√5)/2` 처럼 칩니다. 이 쪽은 두 가지를 다룹니다. 학생 입력을 LaTeX 로 바꾸는 `to_latex` 와, 모양은 달라도 **값이 같은** 답을 찾아내는 sympy 비교입니다.

## 이 장에서 배울 것

- 학생 입력을 LaTeX 로 바꾸기(`to_latex`)와 덩어리 떼어 내기(`_group`)
- LaTeX → 식 글자 → sympy 로 같은 값인지 비교(`_latex_to_expr`, `_sym_equal`)
- 학생 입력을 계산기에 넘길 때의 안전장치

## 1. to_latex: 학생이 친 수식을 정답과 같은 모양으로

실제로 돌려 본 결과입니다.

```
'2√3'        -> 2\sqrt{3}
'√(x+1)'     -> \sqrt{x+1}
'3/4'        -> \frac{3}{4}
'x²'         -> x^{2}
'x^(n+1)'    -> x^{n+1}
'(1+√5)/2'   -> \frac{1+\sqrt{5}}{2}
'-√2/2'      -> -\frac{\sqrt{2}}{2}
'\u221b8'         -> \sqrt[3]{8}
'π/2'        -> \frac{\pi}{2}
'x≥-2'       -> x\ge -2
'50°'        -> 50^{\circ}
'A̅B̅'       -> \overline{AB}
'0.1̇'       -> 0.\dot{1}
```

화면은 이 결과를 학생에게 미리 보여 줍니다. 학생은 "내가 친 것이 이렇게 읽혔구나" 를 제출 전에 확인할 수 있습니다. 채점은 이렇게 바뀐 LaTeX 를 08-1 의 `normalize_answer` 로 다시 다듬어 비교합니다.

`to_latex` 는 순서대로 이렇게 바꿉니다.

```python
    # 위첨자 숫자(x², 10⁻³)는 NFKC 가 그냥 숫자로 바꿔 버리므로 먼저 ^{…} 로
    t = re.sub(r"[⁰¹²³⁴⁵⁶⁷⁸⁹⁻]+", lambda m: "^{" + m.group(0).translate(_SUPERSCRIPT) + "}", t)
    ...
    t = unicodedata.normalize("NFKC", t)
    ...
    for a, b in _SYMBOLS:
        t = t.replace(a, b)
```

1. **위첨자를 맨 먼저** `^{…}` 로 바꿉니다. NFKC 정규화는 `x²` 를 `x2` 로 바꿔 버리므로, 정규화보다 앞에 둬야 지수 정보가 남습니다.
2. 선분 표시(글자 위 줄 `A̅B̅`)와 순환소수 점(`0.1̇`)도 NFKC 전에 처리합니다. 이 표시는 앞 글자에 붙는 결합 문자라 정규화하면 위치를 잃습니다.
3. NFKC 로 전각·호환 문자를 정리하고(℃ → `°C`), `_SYMBOLS` 표로 `π`, `≤`, `×`, ∠, `△` 등을 LaTeX 명령으로 바꿉니다.
4. `√`, ∛, `^` 뒤의 **덩어리 하나**를 인자로 묶고, 마지막으로 `a/b` 를 `\frac{a}{b}` 로 바꿉니다.

### _group: 덩어리 하나 떼어 내기

`√` 뒤에 무엇이 인자인지, `/` 의 양쪽이 어디까지인지 정하려면 "덩어리" 를 알아야 합니다.

```python
def _group(s: str, i: int) -> tuple[str, int]:
    """s[i] 에서 시작하는 '덩어리' 하나를 떼어 낸다: (괄호…), {중괄호…}, \\명령{…}, 숫자(소수), 글자 하나.
    반환: (덩어리 글자, 다음 위치). 덩어리가 없으면 ("", i)."""
    if i >= len(s):
        return "", i
    ch = s[i]
    if ch in "({":
        close = ")" if ch == "(" else "}"
        depth, j = 0, i
        while j < len(s):
            if s[j] == ch:
                depth += 1
            elif s[j] == close:
                depth -= 1
                if depth == 0:
                    inner = s[i + 1:j]
                    return (inner if ch == "(" else inner), j + 1
            j += 1
        return s[i + 1:], len(s)
    if ch == "\\":
        m = re.match(r"\\[a-zA-Z]+", s[i:])
        if m:
            j = i + len(m.group(0))
            while j < len(s) and s[j] == "{":           # \sqrt{..}, \frac{..}{..} 처럼 인자까지
                _, j = _group(s, j)
            return s[i:j], j
    m = re.match(r"\d+(?:\.\d+)?", s[i:])
    if m:
        return m.group(0), i + len(m.group(0))
    if ch.isalpha():
        return ch, i + 1
    return "", i
```

```
'(x+1)/2'     -> ('x+1', 5)        괄호 안 전체, 바깥 괄호는 벗김
'\sqrt{3}+1'  -> ('\sqrt{3}', 8)   명령과 그 인자까지
'12.5x'       -> ('12.5', 4)       숫자는 소수점까지 한 덩어리
'x2'          -> ('x', 1)          글자는 한 글자
'+3'          -> ('', 0)           부호는 덩어리가 아님
```

괄호는 `depth` 로 **짝을 세어** 닫는 괄호를 찾습니다. 그래서 `√((x+1)(x-1))` 처럼 괄호가 겹쳐도 바깥 괄호 전체가 근호 안에 들어갑니다. 닫는 괄호가 없으면 끝까지를 덩어리로 봅니다. 학생이 괄호를 빠뜨려도 오류로 멈추지 않게 하려는 것입니다.

`√2/2` 가 `\sqrt{\frac{2}{2}}` 가 아니라 `\frac{\sqrt{2}}{2}` 가 되는 것도 이 덩어리 규칙 덕분입니다. `√` 는 바로 뒤의 덩어리 `2` 하나만 가져갑니다.

## 2. 값으로 비교: 모양이 달라도 같은 답

`2\sqrt{3}` 과 `√12` 는 글자가 전혀 다르지만 같은 값입니다. `x^{2}+2x` 와 `x(x+2)` 도 같은 식입니다. 이런 답은 글자 비교(08-1 ②)나 분수 비교(③)로는 잡을 수 없어서, 수식 계산 라이브러리 **sympy** 로 비교합니다(`requirements.txt` 의 `sympy==1.14.0`).

### 1단계: LaTeX → 식 글자 (_latex_to_expr)

```python
def _latex_to_expr(t: str) -> str | None:
    """정답·답안의 LaTeX 를 sympy 가 읽을 수 있는 식 글자로. 허용하지 않는 글자가 있으면 None (안전장치)."""
    s = normalize_answer(t)
    if not s or len(s) > 80 or any(x in s for x in ("=", "<", ">", "\\le", "\\ge", "\\ne", ",")):
        return None                                      # 등식·부등식·나열형 답은 값 비교 대상이 아님
    s = s.replace("\\times", "*").replace("\\cdot", "*").replace("\\div", "/").replace("\\pi", "(pi)")
    for _ in range(10):                                  # 안쪽부터 \frac, \sqrt 풀기
        n = re.sub(r"\\frac\{([^{}]*)\}\{([^{}]*)\}", r"((\1)/(\2))", s)
        n = re.sub(r"\\sqrt\[(\d+)\]\{([^{}]*)\}", r"((\2)**(1/(\1)))", n)
        n = re.sub(r"\\sqrt\{([^{}]*)\}", r"(sqrt(\1))", n)
        n = re.sub(r"\^\{([^{}]*)\}", r"**(\1)", n)
        if n == s:
            break
        s = n
    s = s.replace("^", "**")
    check = s.replace("sqrt", "").replace("pi", "")
    if "\\" in s or "{" in s or "}" in s or not _SYM_OK.fullmatch(check.replace("**", "^")):
        return None
    if re.search(r"\*\*\(?\d{3,}", s):                     # 거대한 거듭제곱은 계산하지 않음
        return None
    if re.search(r"(?<!\d)\.|\.(?!\d)", s):                 # 점은 소수점(숫자.숫자)만 허용 — a.subs(...) 같은 속성 접근 차단
        return None
    if re.search(r"[a-z]{2,}\(", s.replace("sqrt(", "")):     # sqrt 외의 함수 호출 모양 차단
        return None
    return s
```

```
'2\sqrt{3}'             -> '2(sqrt(3))'
'\frac{1+\sqrt{5}}{2}'  -> '((1+(sqrt(5)))/(2))'
'x(x+2)'                -> 'x(x+2)'
'\sqrt[3]{2}'           -> '((2)**(1/(3)))'
'x \ge 2'               -> None        부등식은 값 비교 안 함
'3,7'                   -> None        나열형 답도 안 함
'x.subs(x,3)'           -> None        점(속성 접근) 차단
'exit(3)'               -> None        sqrt 외 함수 호출 차단
'2^{1000}'              -> None        세 자리 이상 지수 차단
```

- `\frac`, `\sqrt` 는 **안쪽부터** 풉니다. 정규식 `[^{}]*` 는 중괄호가 없는 가장 안쪽만 잡으므로, 한 번 돌 때마다 한 겹씩 벗겨집니다. 겹친 분수도 최대 10겹까지 풀립니다.
- 등식·부등식·나열형 답은 값 비교 대상이 아닙니다. 이런 답은 08-1 의 글자 비교로만 판정합니다.

### 안전장치: 학생 입력을 계산기에 넘길 때

학생이 친 글자를 수식 해석기에 넘기는 것은 위험할 수 있습니다. 파이썬 식으로 해석되는 순간 `exit(3)` 이나 `x.__class__` 같은 글자가 코드처럼 동작할 여지가 생기기 때문입니다. 그래서 sympy 에 넘기기 **전에** 네 겹으로 거릅니다.

| 거르는 것 | 방법 |
|---|---|
| 허용하지 않은 글자 | `_SYM_OK = [0-9a-z+\-*/().,^ ]+` 만 통과. `_`·`[`·따옴표 등은 모두 탈락 |
| 속성 접근 | 점은 `숫자.숫자`(소수점)일 때만 허용 |
| 함수 호출 | 글자 두 개 이상 뒤에 `(` 가 오면 탈락(`sqrt(` 만 예외) |
| 계산 폭주 | 세 자리 이상 지수(`**(100` 이상)는 계산하지 않음, 식 길이 80자 제한 |

`import os` 는 공백이 빠져 `importos` 가 되고, 위 검사를 통과하지만 sympy 는 이것을 글자 8개의 곱 `i*m*o**2*p*r*s*t` 로 읽습니다. 정답 `3` 과 같을 리 없으니 '틀림' 입니다. 테스트 `test_short_answer_same_value_different_form` 의 '틀려야 하는 답' 목록에 `"import os"`, `"x.subs(x,3)"`, `"exit(3)"`, `"a.b"` 를 넣어 이 검사들이 계속 동작하는지 지킵니다.

### 2단계: sympy 로 비교 (_sym_equal)

```python
def _sym_equal(a: str, b: str) -> bool:
    """두 답이 값(식)으로 같은지 sympy 로 정확히 비교. sympy 가 없거나 해석이 안 되면 False (기존 비교만 사용)."""
    ea, eb = _latex_to_expr(a), _latex_to_expr(b)
    if ea is None or eb is None:
        return False
    try:
        import sympy
        from sympy.parsing.sympy_parser import (implicit_multiplication_application, parse_expr, rationalize,
                                                standard_transformations)
    except ImportError:
        return False
    tr = standard_transformations + (implicit_multiplication_application, rationalize)
    names = {c: sympy.Symbol(c) for c in "abcdefghjklmnopqrstuvwxyz" if c not in "e"}
    names.update({"pi": sympy.pi, "sqrt": sympy.sqrt, "e": sympy.Symbol("e")})
    try:
        xa = parse_expr(ea, local_dict=names, transformations=tr, evaluate=True)
        xb = parse_expr(eb, local_dict=names, transformations=tr, evaluate=True)
        if xa.has(sympy.zoo, sympy.nan) or xb.has(sympy.zoo, sympy.nan):
            return False
        return sympy.simplify(xa - xb) == 0
    except Exception:                                     # 해석·계산 실패는 '다름'으로 본다 (채점이 멈추지 않게)
        return False
```

```
'2\sqrt{3}'           '\sqrt{12}'           -> True
'\frac{\sqrt{3}}{3}'  '\frac{1}{\sqrt{3}}'  -> True
'x^{2}+2x'            'x(x+2)'              -> True
'\frac{\pi}{2}'       '1.57'                -> False
'\sqrt{2}'            '2'                   -> False
```

- **두 식을 빼서 0 인지** 봅니다(`simplify(xa - xb) == 0`). 식을 정리한 모양끼리 비교하는 것보다 확실합니다.
- `implicit_multiplication_application`: `2x`, `x(x+2)` 처럼 곱셈 기호를 생략한 식을 곱으로 읽습니다.
- `rationalize`: `0.5` 같은 소수를 정확한 분수 `1/2` 로 읽습니다. 그래서 `\frac{\pi}{2}` 와 `1.57` 은 다르게 나옵니다. 근삿값을 정답으로 보지 않는다는 08-1 의 원칙이 여기서도 지켜집니다.
- `e` 는 자연상수가 아니라 **글자 e** 로 둡니다. 중·고등 문제에서 `e` 는 대개 미지수나 점 이름이기 때문입니다.
- 분모가 0 이 되는 식(`1/0` → 무한대 `zoo`)은 '다름' 으로 처리합니다.
- sympy 를 불러오지 못하거나 해석에 실패하면 `False` 를 돌려, 채점은 앞 단계(글자·분수 비교) 결과만으로 이어집니다. **sympy 는 정답을 더 찾아 주는 장치일 뿐**, 없어서 채점이 멈추지는 않습니다.

## 3. 테스트로 지키기

```python
    def test_short_answer_same_value_different_form(self):
        sa = lambda a: {"qtype": "short_answer", "answer": a, "accepted_answers": []}
        ok = [(r"2\sqrt{3}", "√12"), (r"2\sqrt{3}", "2√3"), (r"\frac{\sqrt{3}}{3}", "1/√3"), (r"\frac{\pi}{2}", "π/2"),
              (r"\frac{1+\sqrt{5}}{2}", "(1+√5)/2"), ("2x+1", "1+2x"), ("x^{2}+2x", "x(x+2)"), ("8", "2³"),
              (r"\sqrt[3]{2}", "\u221b2"), (r"3\sqrt{2}", "√18"), ("133", " 133 ")]
        bad = [(r"\frac{\pi}{2}", "1.57"), (r"3\sqrt{2}", "4.24"), (r"2\sqrt{3}", "2√2"), ("2x+1", "2x-1"),
               ("133", "134"), (r"\sqrt{2}", "2"), ("5", "x"), ("3", "import os"), ("3", "x.subs(x,3)"),
               ("3", "exit(3)"), ("1", "a.b")]
```

`test_to_latex_conversion` 에는 `2√3`, `A̅B̅`, `0.1̇2̇`, 7℃, `△ABC≡△DEF` 등 25가지 입력과 기대하는 LaTeX 가 들어 있습니다. 기호 버튼을 하나 더할 때마다 이 표에 한 줄을 더합니다.

## 핵심 설명

- **입력은 정답의 모양으로, 비교는 값으로.** `to_latex` 가 모양을 맞추고, sympy 가 값을 확인합니다.
- **sympy 앞에서 거릅니다.** 학생 입력은 믿을 수 없는 글자입니다. 허용한 글자·모양만 계산기에 넘기고, 나머지는 '틀림' 으로 처리합니다.
- **실패는 '다름'.** 해석 실패, 0 으로 나누기, sympy 없음 모두 오류가 아니라 '같지 않음' 으로 처리해 채점 화면이 멈추지 않습니다.

## 직접 해 보기

1. 아래를 실행해 `√((x+1)(x-1))` 이 어떻게 바뀌는지 확인하고, `_group` 의 `depth` 가 어떻게 움직이는지 손으로 따라가 보세요.

   ```powershell
   python -c "from app.engine import to_latex; print(to_latex('√((x+1)(x-1))'))"
   ```

2. 정답 `x^{2}-1` 에 학생이 `(x+1)(x-1)` 이라고 쓰면 정답일까요? 예측한 뒤 `grade` 로 확인해 보세요.
3. 정답이 `x=2` 인 문항에 학생이 `2=x` 라고 쓰면 어떻게 될까요? `_latex_to_expr` 가 등식을 왜 값 비교에서 빼는지와 함께 설명해 보세요.

## 2권에서 더 보기

- 2권 02-2 학생 화면: 기호 버튼과 수식 미리 보기
