07-3 의 점검을 모두 통과한 문항 40개를 다시 직접 풀어 보았습니다. 정답은 모두 맞았는데, 한 문항의 해설이 이랬습니다.

```latex
\frac{6}{5} \times \frac{1}{4}=\frac{6 \times 1}{5 \times 4}=\frac{3}{20}=\frac{3}{10}
```

마지막 정답 3/10 은 맞지만, 가운데 `\frac{3}{20}` 이 틀렸습니다(6/20 이어야 합니다). 해설에 정답이 들어 있으니 S3 는 통과하고, 깨진 글자도 없으니 S5 도 통과합니다. 이런 오류는 **등식을 직접 계산해 보는 수밖에 없습니다.** 이 쪽에서는 그 검산기를 만듭니다.

## 이 장에서 배울 것

- 작은 수식 계산기(파서) 만들기: 토큰 나누기 → 재귀 하강 파싱 → `Fraction` 으로 정확히 계산
- `a = b = c` 의 이웃한 칸끼리 값 비교하기
- 오판을 줄이는 방법: 표본을 보고 구분 기호를 늘리기

## 왜 직접 만드나

파이썬에는 `eval` 이 있고, 앱에는 sympy 를 쓰는 채점기(08장)도 있습니다. 그래도 작은 계산기를 따로 만든 이유는 세 가지입니다.

1. **안전**: 해설 문자열은 외부 데이터입니다. `eval` 에 넣으면 안 됩니다.
2. **보수적 판단**: 초등 해설에는 `15 \cdots 5`(나머지), `(\mathrm{~kg})`(단위), `\square` 같은 것이 섞여 있습니다. 이해할 수 없는 글자가 하나라도 있으면 **계산하지 않고(None) 건너뛰어야** 합니다. 모르는 것을 억지로 계산하면 멀쩡한 해설을 틀렸다고 판단합니다.
3. **정확한 분수 계산**: `0.1 + 0.2` 같은 소수 오차가 없어야 합니다. `fractions.Fraction` 을 씁니다.

## 1단계: 토큰 나누기

```python
_TOK = re.compile(r"\s*(\\frac|\\times|\\div|×|÷|\d+(?:\.\d+)?|[-+(){}])")

def eval_latex(expr: str):
    """초등 계산식(정수·소수·분수·대분수·+ - × ÷ 괄호)만 Fraction 으로 계산. 그 밖의 글자가 있으면 None."""
    from fractions import Fraction
    s = re.sub(r"\\left|\\right|\\,|\\;|\\!|\\quad", " ", expr).replace("−", "-").strip()
    toks, i = [], 0
    while i < len(s):
        if s[i].isspace():
            i += 1
            continue
        m = _TOK.match(s, i)
        if not m:
            return None          # 모르는 글자가 있으면 계산하지 않는다
        toks.append(m.group(1))
        i = m.end()
```

**핵심 설명**: 허용하는 토큰은 `\frac`, `\times`, `\div`, 숫자, `+ - ( ) { }` 뿐입니다. `\cdots`, `\mathrm`, 한글이 나오면 그 자리에서 `None` 을 돌려줍니다. "모르면 판단하지 않는다"가 이 계산기의 첫 번째 규칙입니다.

## 2단계: 재귀 하강 파싱

수식의 구조를 문법으로 적으면 이렇습니다.

```
식   := 항 (('+' | '-') 항)*
항   := 부호항 (('×' | '÷') 부호항)*
부호항 := '-' 부호항 | 원자
원자 := \frac{식}{식} | ( 식 ) | { 식 } | 수 [\frac{식}{식}]     ← 수 뒤의 분수는 대분수
```

문법 한 줄이 함수 하나가 됩니다. 곱셈·나눗셈이 덧셈·뺄셈보다 먼저 계산되는 것(연산 순서)은 `항` 이 `식` 보다 안쪽에 있어서 저절로 지켜집니다.

```python
    def atom():
        tok = peek()
        if tok == "\\frac":
            take()
            return group() / group()
        if tok == "(":
            take()
            v = expr_()
            take(")")
            return v
        if tok == "{":
            return group()
        if tok and re.fullmatch(r"\d+(?:\.\d+)?", tok):
            take()
            v = Fraction(tok)
            if peek() == "\\frac":                     # 대분수 '2 \frac{3}{7}'
                take()
                v += group() / group()
            return v
        raise ValueError

    def term():
        v = unary()
        while peek() in ("\\times", "×", "\\div", "÷"):
            op = take()
            w = unary()
            v = v * w if op in ("\\times", "×") else v / w
        return v

    def expr_():
        v = term()
        while peek() in ("+", "-"):
            op = take()
            w = term()
            v = v + w if op == "+" else v - w
        return v

    try:
        v = expr_()
        return v if pos == len(toks) else None       # 토큰이 남으면(예: '3 4') 계산 실패로 본다
    except (ValueError, ZeroDivisionError):
        return None
```

**핵심 설명**

- **대분수**: 초등 해설에서 `2 \frac{3}{7}` 은 "2 곱하기 3/7"이 아니라 "2와 7분의 3"입니다. 그래서 수 바로 뒤에 `\frac` 이 오면 **더합니다.** 중·고등 수식이었다면 곱셈으로 읽었을 자리입니다. 데이터의 학교급에 맞춰 문법을 정한 예입니다.
- `Fraction("2.5")` 는 정확히 5/2 가 됩니다. 소수와 분수를 섞어도 오차가 없습니다.
- 끝까지 읽었는데 토큰이 남으면(`pos != len(toks)`) 계산 실패입니다. `\frac{1}{16} \frac{1}{6}` 처럼 두 식이 붙어 있는 경우를 잘못 계산하지 않게 합니다.

테스트로 확인합니다.

```python
def test_eval_latex_basic(self):
    from fractions import Fraction as Fr
    self.assertEqual(F21.eval_latex("2 \\frac{3}{7} \\times 4"), Fr(17, 7) * 4)
    self.assertEqual(F21.eval_latex("(2+6) \\div 4"), 2)
    self.assertEqual(F21.eval_latex("0.4 \\times 45"), 18)
    self.assertIsNone(F21.eval_latex("15 \\cdots 5"))          # 나머지 표기는 계산하지 않음
    self.assertIsNone(F21.eval_latex("3(\\mathrm{~kg})"))      # 단위가 붙으면 계산하지 않음
```

## 3단계: 등식 사슬 비교

해설의 수식(`$…$`)마다 `=` 로 나눈 칸들을 계산하고, **이웃한 두 칸이 모두 계산되는데 값이 다르면** 오류로 봅니다.

```python
def wrong_equality(sol: str) -> str | None:
    """해설의 수식마다 '=' 로 이어진 칸을 계산해 값이 다른 칸이 있으면 그 수식을 돌려준다."""
    for m in _MATH_SPAN.findall(sol):
        body = m.strip("$").removeprefix("\\[").removesuffix("\\]")
        body = re.sub(r"\\(?:begin|end)\{[^}]*\}(?:\{[^}]*\})?", " ", body).replace("&", " ")
        # 줄(\\)마다 다른 식. 단 '= …' 로 시작하는 줄은 앞 줄 등식의 이어짐
        lines: list[str] = []
        for ln in body.split("\\\\"):
            if lines and ln.strip().startswith("="):
                lines[-1] += " " + ln
            else:
                lines.append(ln)
        for ln in lines:
            for chain in _CHAIN_SEP.split(ln):
                vals = [eval_latex(p) for p in chain.split("=")]
                for a, b in zip(vals, vals[1:]):          # 이웃한 두 칸이 모두 계산되는데 값이 다르면 오류
                    if a is not None and b is not None and a != b:
                        return chain.strip()
    return None
```

처음 예시를 넣어 보면 칸들의 값은 `[3/10, 3/10, 3/20, 3/10]` 이고, 둘째와 셋째 칸이 달라서 오류로 잡힙니다.

## 4단계: 오판 줄이기 — 표본을 보고 고친다

첫 버전을 돌렸더니 85문항이 걸렸습니다. 그중 12개를 열어 보니 **진짜 오류는 5개**뿐이었고, 7개는 검산기가 잘못 판단한 것이었습니다.

| 오판 사례 | 원인 |
|---|---|
| `65 \times 5=325` (줄바꿈) `65 \times 50=3250` | 두 줄을 한 사슬로 이어 읽음 |
| `\frac{1}{2}\times\frac{1}{8}=\frac{1}{16} \quad \frac{1}{6}\times\frac{1}{3}=\frac{1}{18}` | `\quad` 로 띄운 두 식을 이어 읽음 |
| `18 \div 6=3\lt 6 \times 3=18` | 부등호 `\lt` 를 경계로 보지 않음 |
| `\frac{3}{5}=\frac{18}{30} \cdot \frac{7}{10}=\frac{21}{30}` | 가운뎃점 `\cdot` 을 경계로 보지 않음 |

그래서 사슬을 끊는 기호를 정하고, 줄바꿈(`\\`)은 따로 처리했습니다.

```python
_CHAIN_SEP = re.compile(r",|;|\\Rightarrow|\\rightarrow|\\therefore|\\qquad|\\quad|\\lt|\\gt|\\leq?|\\geq?|\\neq|\\cdot(?!s)"
                        r"|[<>≠≤≥]|\\text\s*\{[^}]*\}")   # \cdots 는 나머지('15 \cdots 5')라 끊지 않음 -> 계산 불가로 건너뜀
```

**핵심 설명**

- `\cdot(?!s)` 는 `\cdot` 은 끊되 `\cdots` 는 끊지 않는다는 뜻입니다. `110 \div 7 = 15 \cdots 5` 를 `\cdots` 에서 끊으면 `110÷7 = 15` 만 남아 틀렸다고 판단하게 됩니다. 실제로 첫 수정 때 이 실수를 했고, 테스트가 잡아 주었습니다.
- 줄바꿈 처리의 예외: `aligned` 환경에서는 `&= …` 로 시작하는 줄이 앞 줄 등식의 이어짐입니다. 그래서 `=` 로 시작하는 줄은 앞 줄에 붙입니다.

```latex
\begin{aligned} 5 \times 3 & =15 \\ & =16 \end{aligned}     ← 두 줄이 한 등식: 15 ≠ 16 이므로 오류
```

오판 사례는 모두 테스트로 남겼습니다.

```python
def test_s9_separate_equations_not_joined(self):
    for sol in ("$\\begin{array}{l}65 \\times 5=325 \\\\ 65 \\times 50=3250\\end{array}$",
                "$\\frac{1}{2} \\times \\frac{1}{8}=\\frac{1}{16} \\quad \\frac{1}{6} \\times \\frac{1}{3}=\\frac{1}{18}$",
                "$18 \\div 6=3\\lt 6 \\times 3=18$",
                ...):
        self.assertIsNone(F21.wrong_equality(sol), sol)
    self.assertTrue(F21.wrong_equality("$800 \\div 125=8$"))       # 실제 오류 (6.4)
```

## 결과: 다시 뽑은 표본은 모두 진짜 오류

고친 뒤 걸린 문항은 33개로 줄었고, 다시 12개를 열어 보니 **12개 모두 진짜 해설 오류**였습니다.

| 해설 속 등식 | 바른 값 |
|---|---|
| `\frac{2}{7} \times \frac{5}{6}=\frac{10}{21}` | 10/42 = 5/21 |
| `3 \frac{3}{4} = \frac{55}{4}` | 15/4 |
| `800 \div 125 = 8` | 6.4 |
| `\frac{5}{4} \times \frac{2}{7}=\frac{10}{7}` | 나누는 분수를 뒤집으면 8/7 이어야 함 |
| `\frac{5 \times 1}{17 \times 3}=\frac{5}{17}` | 5/51 |

원본 데이터를 만들 때 사람이 해설을 옮겨 적다가 생긴 오류로 보입니다. 학생이 이런 해설을 봤다면 혼란스러웠을 것입니다.

## 정리: 작은 검산기를 만들 때의 원칙

1. **모르는 것은 판단하지 않는다.** 계산할 수 없으면 `None`.
2. **이웃한 칸만 비교한다.** 사슬 전체가 아니라 `a = b` 한 쌍씩 봅니다.
3. **표본으로 정밀도를 잰다.** 걸린 것 중 몇 개가 진짜인지 직접 보고, 오판 유형을 테스트로 남긴 뒤 고칩니다.

## 직접 해 보기

```python
import importlib.util, sys
spec = importlib.util.spec_from_file_location("f21", "scripts/21_aihub_fix.py")
f21 = importlib.util.module_from_spec(spec); sys.modules["f21"] = f21; spec.loader.exec_module(f21)

print(f21.eval_latex("3 \\frac{1}{2} + 1.5"))                  # 5
print(f21.wrong_equality("$4 \\times 25 = 100 = 99$"))         # 오류 사슬을 돌려줌
```

`scripts/21_aihub_fix.py` 처럼 이름이 숫자로 시작하는 파일은 `import` 로 바로 불러올 수 없어서 `importlib` 을 씁니다. `sys.modules` 에 먼저 등록하는 줄이 없으면 파일 안의 `@dataclass` 가 동작하지 않습니다(테스트를 쓰다 실제로 만난 오류입니다).
