엔진(08장)은 문항 사전과 `True`/`False` 를 돌려줍니다. 학생 화면에는 "1번째 문제 · 난이도 하", 줄이 잘 바뀐 문제 글, 수식, 초록 체크 표시가 붙은 "정답입니다!" 와 해설이 보여야 합니다. 그 사이를 잇는 것이 `app/tutor.py` 입니다. 이 파일은 Gradio 를 import 하지 않아서 화면 없이 테스트할 수 있습니다.

## 이 장에서 배울 것

- 엔진을 화면용으로 감싼 `Tutor`
- 수식 구분 기호 정리(`fix_math`)와 보기 ㄱ·ㄴ·ㄷ 줄 바꿈(`break_bogi`)
- 결과·요약 Markdown 만들기

## 1. Tutor: 화면과 엔진 사이의 얇은 층

```python
"""화면과 엔진 사이의 얇은 연결층 (Gradio 를 몰라도 시험할 수 있음).

한 학생의 한 번 풀이 = state(dict) 하나. state 안에 Session, 지금 문항 id, 시작 시각이 들어 있다.
학생에게 가는 값은 public_view() 로 걸러진 것뿐이고, 정답·해설은 submit() 결과의 reveal 에만 담긴다.
"""
```

```python
@dataclass
class Tutor:
    pool: Pool
    units: list[dict]
    rules: Rules = Rules()

    def start(self, unit_id: str, level_ko: str, seed: int | None = None) -> dict:
        s = start_session(self.pool, unit_id, LEVEL_FROM_KO[level_ko], self.rules)
        return {"session": s, "rng": random.Random(seed), "t0": time.time(), "saved": False,
                "sid": uuid.uuid4().hex[:8]}

    def current(self, st: dict) -> dict | None:
        """지금 풀 문제의 학생용 화면 정보. 끝났으면 None."""
        got = next_question(st["session"], self.pool, rng=st["rng"])
        if got is None:
            return None
        q, phase = got
        v = public_view(q)
        n = len(st["session"].log) + 1
        return {
            "view": v, "phase": phase, "number": n,
            "level_ko": LEVEL_KO[q["difficulty"]],
            "stem": fix_math(v["stem_md"]), "choices": [fix_math(c) for c in (v["choices"] or [])],
            "multi": v["multi"], "is_mc": v["qtype"] == "multiple_choice",
            "header": f"{n}번째 문제 · 난이도 {LEVEL_KO[q['difficulty']]}" + (" · 다시 풀어 보기" if phase == "retry" else ""),
        }

    def submit(self, st: dict, response) -> dict:
        return record_answer(st["session"], self.pool, response)
```

- `start` 는 화면에서 받은 한글 난이도(`"하"`)를 엔진 코드(`"low"`)로 바꿔 세션을 엽니다. 세션 id(`sid`)는 8자리 무작위 글자로, 기록에서 한 번의 풀이를 묶는 데 씁니다.
- `current` 는 엔진의 `next_question` 결과를 **반드시 `public_view` 로 거른 뒤** 화면에 필요한 값만 담아 돌려줍니다. 화면 코드(`main.py`)는 원본 문항 사전을 받지 않습니다.
- `seed` 를 주면 같은 순서로 문제가 나옵니다. 테스트에서 씁니다.

실제로 돌려 본 `current` 결과의 열쇠와 제목입니다.

```
['choices', 'header', 'is_mc', 'level_ko', 'multi', 'number', 'phase', 'stem', 'view'] 1번째 문제 · 난이도 하
```

## 2. 수식 구분 기호 정리: fix_math

```python
_DISPLAY = re.compile(r"\\\[(.+?)\\\]", re.S)
_INLINE = re.compile(r"\\\((.+?)\\\)", re.S)


def fix_math(md: str | None) -> str:
    r"""\[ ... \] -> $$ ... $$,  \( ... \) -> $ ... $ .
    마크다운이 \[ 의 역슬래시를 먹어 버려 수식이 '[ \frac... ]' 로 깨져 보이는 문제를 화면 단계에서 막는다. (DB 는 그대로)"""
    if not md:
        return ""
    md = _DISPLAY.sub(lambda m: "\n\n$$" + m.group(1).strip() + "$$\n\n", md)
    return _INLINE.sub(lambda m: "$" + m.group(1).strip() + "$", md)
```

```
'\[ x^{2}=4 \] 이므로 \(x=2\)' -> '\n\n$$x^{2}=4$$\n\n 이므로 $x=2$'
'넓이는 \(\frac{1}{2}ab\) 이다.' -> '넓이는 $\frac{1}{2}ab$ 이다.'
```

AI Hub 해설에는 `\( … \)`, `\[ … \]` 로 감싼 수식이 많습니다. Markdown 은 `\[` 의 역슬래시를 "다음 글자를 그대로" 라는 뜻으로 먹어 버려서, 화면에 `[ \frac{1}{2} ]` 처럼 깨져 보였습니다. 그래서 화면에 내기 직전에 `$$ … $$`, `$ … $` 로 바꿉니다. Gradio 의 `gr.Markdown(latex_delimiters=LATEX)` 가 이 두 기호를 수식으로 그립니다.

**DB 는 고치지 않습니다.** 표시 문제는 표시 단계에서 고치면, 원본 데이터를 건드리지 않고 언제든 규칙을 바꿀 수 있습니다.

## 3. 보기 ㄱ·ㄴ·ㄷ 줄 바꿈: break_bogi

12-08 에 학생 신고가 들어왔습니다. "옳은 것을 모두 고른 것은? 보기 ㄱ. … ㄴ. … ㄷ. …" 이 한 줄로 붙어 있어 읽기 어렵다는 내용이었습니다. 원본 문항 글에 줄 바꿈이 없었기 때문입니다.

```python
_MATH_SPLIT = re.compile(r"(\$\$.+?\$\$|\$[^$]+\$)", re.S)
# <보기> 항목 'ㄱ. ', 'ㄴ. ' … (한글 호환 자모 ㄱ~ㅇ 과 옛한글 자모 ᄀ~ᄋ 둘 다. 원본에 섞여 있음)
_BOGI_FIRST = re.compile(r"(?:^|(?<=[\s|(]))[ㄱᄀ]\.\s")
_BOGI_ITEM = re.compile(r"[ \t]+(?=[ㄱ-ㅇᄀ-ᄋ]\.\s)")
_BOGI_BOX = re.compile(r"\|\s*보\s*기\s*\|\s*(?=[ㄱᄀ]\.)")


def break_bogi(md: str | None) -> str:
    """보기 'ㄱ. … ㄴ. … ㄷ. …' 가 한 줄로 붙어 있으면 항목마다 줄을 바꾼다(화면용, DB 는 그대로).
    'ㄱ.' 항목이 있는 글에서만 바꾸고, 수식($…$) 안·'\u2460 ㄱ, ㄴ' 같은 보기 답(마침표 없음)은 건드리지 않는다.
    '|보기| ㄱ. …' 처럼 표 칸 모양으로 붙은 머리말은 '보기' 한 줄로 바꾼다(한 줄짜리 표로 깨지지 않게)."""
    if not md:
        return ""
    parts = _MATH_SPLIT.split(md)
    if not any(_BOGI_FIRST.search(parts[i]) for i in range(0, len(parts), 2)):
        return md
    for i in range(0, len(parts), 2):            # 짝수 칸 = 수식 밖 글
        p = _BOGI_BOX.sub("보기 ", parts[i])
        parts[i] = _BOGI_ITEM.sub("  \n", p)
    return "".join(parts)
```

- **수식은 건드리지 않습니다.** `_MATH_SPLIT.split` 은 괄호로 묶은 정규식으로 나누므로, 결과 목록의 짝수 칸은 수식 밖 글, 홀수 칸은 수식입니다. 짝수 칸에서만 바꿉니다.
- **'ㄱ.' 이 있을 때만** 바꿉니다. 보기 답 ① `ㄱ, ㄴ` 이나 "정답은 ㄴ, ㄷ 이다." 처럼 마침표 없는 ㄱ·ㄴ 은 그대로 둡니다.
- 원본에는 한글 호환 자모(ㄱ, U+3131)와 옛한글 첫소리(ᄀ, U+1100)가 **섞여** 있었습니다. 눈으로는 같아 보이지만 다른 글자라, 두 범위를 모두 넣었습니다.
- Markdown 에서 줄을 바꾸려면 줄 끝에 공백 두 칸이 필요합니다. 그래서 `"  \n"` 으로 바꿉니다.

문장 끝 줄 바꿈(`break_sentences`)도 같은 방식입니다. `20. [출제의도]` 나 `0.5` 처럼 숫자 뒤의 점은 건드리지 않고, 한글이나 괄호 뒤의 마침표에서만 줄을 바꿉니다.

```
다음 중 옳은 것은? 보기  
ㄱ. $a>0$  
ㄴ. $b<0$  
ㄷ. $a+b=0.5$ 이다.  
값을 구하시오.
---
20. [출제의도] 0.5 를 분수로 나타내면 $\frac{1}{2}$ 이다.  
따라서 답은 (3) 이다.
```

테스트는 신고된 문장을 그대로 넣어 만들었습니다(`tests/test_tutor.py`).

```python
class BogiBreakTest(unittest.TestCase):
    """보기 'ㄱ. ㄴ. ㄷ.' 가 한 줄로 붙은 지문을 화면에서 항목마다 줄 바꿈 (2026-12-08 신고)"""

    def test_items_on_own_lines(self):
        s = r"모두 고른 것은? 보기 ㄱ. $x^{2}=4$ ㄴ. $6(x+3)^{2}=0$ ㄷ. $2 x^{2}+4 x+2=0$ ㄹ. $x^{2}-x+\frac{1}{4}=0$"
        out = break_bogi(s)
        self.assertEqual(out.split("  \n"), ["모두 고른 것은? 보기", r"ㄱ. $x^{2}=4$", r"ㄴ. $6(x+3)^{2}=0$",
                                            r"ㄷ. $2 x^{2}+4 x+2=0$", r"ㄹ. $x^{2}-x+\frac{1}{4}=0$"])

    def test_untouched_without_first_item(self):
        for s in ("\u2460 ㄱ, ㄴ", "정답은 ㄴ, ㄷ 이다.", r"$ㄱ. x ㄴ. y$", ""):
            self.assertEqual(break_bogi(s), s)
```

`test_untouched_without_first_item` 처럼 **바뀌면 안 되는 글**을 함께 적는 것이 중요합니다. 줄 바꿈 규칙은 조금만 넓어져도 멀쩡한 글을 망가뜨리기 쉽습니다.

## 4. 결과와 요약

```python
def format_result_md(res: dict) -> str:
    rv = res["reveal"]
    head = "\u2705 **정답입니다!**" if res["correct"] else "\u274c **오답입니다.**"
    ans = fix_math(rv.get("answer_display") or rv.get("answer"))
    body = f"{head}\n\n정답: {ans}"
    if rv.get("solution_ready"):
        body += f"\n\n**해설**\n\n{break_sentences(fix_math(rv['solution_md']))}"
    else:
        body += "\n\n*(이 문제는 해설을 준비 중입니다.)*"
    if res["level_after"] != res["level_before"]:
        a, b = LEVEL_KO[res["level_before"]], LEVEL_KO[res["level_after"]]
        body += f"\n\n난이도가 {a} → {b} 로 바뀝니다."
    return body
```

실제 결과입니다.

```
[V] **정답입니다!**

정답: 1

**해설**

해설: $1$ 이다.  
끝.

난이도가 하 → 중 로 바뀝니다.
```

- 정답은 `answer_display` 가 있으면 그것을, 없으면 `answer` 를 보여 줍니다. 정답표의 비교용 값과 사람이 읽기 좋은 표기를 나눠 둘 수 있게 한 것입니다.
- 해설이 없는 문항은 "해설을 준비 중입니다" 라고 솔직하게 씁니다. 학생용 공개 조건에는 해설이 있어야 한다는 규칙이 있지만(12-1), 교사 화면이나 `STUDENT_POOL=draft` 에서는 해설 없는 문항도 나올 수 있기 때문입니다.
- 난이도가 바뀌면 알려 줍니다. 학생이 사다리(08-4)를 눈으로 느끼게 하기 위함입니다.

`format_summary_md` 는 세션 요약을 학생용과 교사용으로 나눠 그립니다. 교사용에만 `교사용 표시: 문항 부족(상)` 같은 엔진 표시(08-3)와 반복 오답 문항 id 가 붙습니다.

```
## 오늘 풀이 결과
- 푼 문제: **6개**, 맞힌 문제: **4개**
- 시작 난이도 하 → 마지막 난이도 중
- 다시 풀어서 맞힌 문제: 2개 [박수]
```

## 5. 기록 남기기

```python
    def log_answer(self, st: dict, res: dict, who: str = "teacher") -> None:
        """제출할 때마다 한 줄씩 남긴다(도중에 닫아도 풀이가 남도록). 정답·본문은 넣지 않는다."""
        try:
            ...
            p = LOG_DIR / (time.strftime("%Y-%m-%d") + ".answers.jsonl")
            with p.open("a", encoding="utf-8") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
        except OSError:
            pass                                          # 기록 실패가 풀이를 막지 않게 한다
```

- **제출할 때마다** 한 줄씩 남깁니다. 세션이 끝날 때 한 번만 남기면, 학생이 도중에 창을 닫았을 때 풀이가 모두 사라집니다.
- 기록에는 문항 id·맞음/틀림·난이도만 있고 **정답과 문제 본문은 없습니다.**
- 파일 쓰기에 실패해도 풀이는 계속됩니다. 기록은 중요하지만, 기록 때문에 학생이 문제를 못 푸는 일은 없어야 합니다.

이 파일 기록(`data/sessions/`)은 로컬·체험용입니다. 정식 실행에서는 `main.py` 가 같은 내용을 DB 에도 남기고(09-1 6절), 대시보드는 DB 기록을 읽습니다(09-4).

## 핵심 설명

- **표시 문제는 표시 단계에서.** `fix_math`, `break_bogi`, `break_sentences` 는 모두 화면에 내기 직전에만 바꾸고 DB 는 그대로 둡니다.
- **수식은 건드리지 않습니다.** 글을 고치는 규칙은 수식 칸을 먼저 떼어 낸 뒤 글 칸에만 적용합니다.
- **화면 없이 테스트할 수 있는 층**을 두면, Gradio 판이 바뀌어도 표시 규칙의 테스트는 그대로 돌아갑니다.

## 직접 해 보기

1. 아래를 실행해, 수식 안의 `ㄱ.` 이 바뀌지 않는 것을 확인해 보세요.

   ```powershell
   python -c "from app.tutor import break_bogi; d=chr(36); print(repr(break_bogi('보기 ㄱ. 가 ㄴ. '+d+'ㄱ. x'+d+' ㄷ. 다')))"
   ```

   (`chr(36)` 은 `$` 글자입니다. PowerShell 은 큰따옴표 안의 `$` 를 변수로 읽기 때문에 이렇게 씁니다.) 결과는 `'보기  \nㄱ. 가  \nㄴ. $ㄱ. x$  \nㄷ. 다'` 입니다.

2. `format_result_md` 에서 오답일 때 "다시 풀기가 2문제 뒤에 나와요" 같은 안내를 붙이고 싶다면, `res` 의 어느 값을 보면 될까요? (08-4 의 `record_answer` 반환값 참고)
3. 문제 글에 `1) … 2) …` 처럼 번호가 붙은 조건이 한 줄로 붙어 있다면, `break_bogi` 를 본떠 어떤 정규식을 만들면 될지 적어 보세요. 바뀌면 안 되는 예도 두 개 함께 적어 보세요.

## 2권에서 더 보기

- 2권 02-2 학생 화면: 문제·결과·해설 화면
