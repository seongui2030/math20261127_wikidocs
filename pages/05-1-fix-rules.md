AI Hub 원본 교재에는 큰 문항 하나에 소문항 ①②③ 이 딸린 경우가 많습니다. 데이터를 만들 때 이것을 소문항마다 한 문항으로 쪼갰는데, 그 흔적이 남았습니다. 이 쪽의 규칙 대부분은 이 **쪼개기의 흔적**을 지우는 일입니다.

## 이 장에서 배울 것

- R1 지문에 남은 소문항 번호 지우기
- R2 주관식 정답 앞의 번호 지우기
- R3 보기가 지문에 들어 있는 주관식을 객관식으로 바꾸기
- R4 소문항 여러 개의 답이 한 칸에 든 문항 빼기
- R5 보기의 찌꺼기 걷어 내기
- R6 지문 맨 앞의 원본 문항 번호 지우기
- 규칙이 실패하는 경우와 안전장치

## 실행과 결과

```powershell
python scripts\21_aihub_fix.py
```

```
5674 -> 5555행 D:\math20261127\data\aihub_normalized\aihub_A_fixed.jsonl
보정: {'R1_sub_label': 523, 'R2_answer_label': 324, 'R2b_solution_label': 349, 'R3_sa_to_mc': 7,
       'R5_choices': 29, 'R6_stem_number': 50, 'excluded:R4': 68, 'ov_solution_md': 550, ...} | 해설 없음 남은 수: 0
```

`R…` 은 규칙이 고친 개수, `ov_…` 은 손 보정(05-2) 개수, `excluded:…` 는 뺀 개수입니다.

1권 실습 압축파일로 따라 하면 손 보정 묶음(05-2)이 들어 있지 않으므로, 직접 받은 AI Hub 데이터로 04 를 실행한 뒤 이 명령을 돌리면 `5674 -> 5606행`, `'R6_stem_number': 88`, `해설 없음 남은 수: 719` 가 나옵니다. `ov_…` 이 없고, 필자가 손 보정으로 빼거나 해설을 채운 문항이 그대로 남기 때문입니다. 규칙 R1~R5 의 숫자는 위와 같습니다. 아래에서 규칙마다 예시를 보입니다. 예시는 **실제 규칙 함수에 넣어 얻은 결과**입니다.

## R1: 지문에 남은 소문항 번호

| 입력 | 결과 |
|---|---|
| `다음을 계산하시오.` ② `$3x+2x$` | `다음을 계산하시오. $3x+2x$` |
| ② `$a=2$ 일 때 $3a+1$ 의 값을 구하시오.` | `$a=2$ 일 때 $3a+1$ 의 값을 구하시오.` |
| `다음을 계산하시오. $\u2461 3+4$` | `다음을 계산하시오. $3+4$` |
| `빈칸 $(\text{ \u2460 })$ 에 알맞은 수를 구하시오.` | (그대로) |

```python
C = "\u2460\u2461\u2462\u2463\u2464\u2465\u2466\u2467\u2468\u2469"
INSTR = r"(?:시오|여라|하라|보자)\s*\.?|\?|\|\s|</table>"
R1_AFTER = re.compile(rf"({INSTR})\s*(\$?)\s*[{C}]\s*(?:\\;|\\,)?\s*")
R1_START = re.compile(rf"^\s*(\$?)\s*[{C}]\s*")
```

```python
def rule_sub_label(stem: str) -> str | None:
    if len(re.findall(f"[{C}]", stem)) != 1:
        return None
    if R1_AFTER.search(stem):
        return R1_AFTER.sub(lambda m: m.group(1).rstrip() + " " + m.group(2), stem, count=1)
    if R1_START.match(stem):
        return R1_START.sub(lambda m: m.group(1), stem, count=1)
    # 원문자가 하나뿐이고 빈칸 '(\text{ \u2460 })'·참조 '\u2460에서/\u2460의…'가 아니면 소문항 번호로 본다
    m = re.search(rf"[{C}]\s*", stem)
    if m and not re.search(rf"\\text\s*\{{\s*[{C}]", stem) and not re.match(r"(에서|의|과|와|을|를|번|\))", stem[m.end():]):
        return (stem[:m.start()].rstrip() + " " + stem[m.end():]).strip()
    return None


def safe_sub_label(stem: str) -> str | None:
    """rule_sub_label 결과가 수식 경계($ 짝)를 깨면 쓰지 않는다."""
    new = rule_sub_label(stem)
    if new is None or new.count("$") % 2 or new.count("$") != stem.count("$"):
        return None
    return new
```

**핵심 설명**

- **원문자가 딱 하나일 때만** 손댑니다. 원문자가 둘 이상이면 보기 목록이거나 여러 조건이므로 번호가 아닐 가능성이 큽니다.
- **세 위치를 차례로 봅니다.** ① 지시문(`…하시오.`, `?`) 바로 뒤 ② 지문 맨 앞 ③ 그 밖의 곳. 세 번째는 빈칸 `(\text{` ① `})` 이나 참조 ①에서 가 아닐 때만 지웁니다.
- **`$` 를 지키는 안전장치**: `$\u2461 3+4$` 처럼 번호가 수식 안에 있을 때 잘못 지우면 `$` 짝이 깨져 화면의 수식 전체가 망가집니다. `safe_sub_label` 은 결과의 `$` 개수가 원래와 다르거나 홀수면 결과를 버립니다. **규칙 위에 규칙의 결과를 검사하는 장치**를 한 겹 더 두는 방식입니다.

### 규칙이 틀리는 경우

규칙은 완벽하지 않습니다. 실제 함수로 확인해 보면 다음 지문은 잘못 고칩니다.

| 입력 | 결과 | 문제 |
|---|---|---|
| ①`에서 구한 값을 이용하여 답하시오.` | `에서 구한 값을 이용하여 답하시오.` | 참조인데 지움 |

맨 앞의 원문자를 보는 `R1_START` 가 "참조인지" 검사보다 먼저 실행되기 때문입니다. 이런 지문은 앞 소문항이 있어야 풀 수 있으므로 어차피 손 보정에서 빼야 할 문항입니다. 빼지 않고 살릴 문항이라면 손 보정 파일에 **`keep_circled: true`** 를 적으면 그 문항에는 R1 을 적용하지 않게 했습니다.

```python
        if not o.get("keep_circled") and conv != "ok":
            new = safe_sub_label(r["stem_md"])
```

규칙을 고쳐 이 경우까지 막을 수도 있지만, 규칙이 복잡해질수록 다른 곳에서 새 오류가 생깁니다. **드문 예외는 규칙을 고치지 않고 손 보정의 스위치로** 다루는 편이 안전했습니다. 고친 목록은 `--list sub` 로 한 줄씩 볼 수 있어, 이런 잘못을 찾는 데 썼습니다.

```powershell
python scripts\21_aihub_fix.py --list sub
```

## R2: 주관식 정답 앞의 번호

```python
def rule_answer_label(r) -> bool:
    """R2: 주관식 정답 앞의 소문항 번호 하나를 지운다 ('\u2462 x^{6}' -> 'x^{6}'). 번호만 있는 답('\u2464')은 그대로."""
    a = str(r.get("answer") or "")
    if r["qtype"] != "short_answer" or len(re.findall(f"[{C}]", a)) != 1 or not LABEL.match(a):
        return False
    rest = LABEL.sub("", a)
    if not rest.strip():
        return False
    r["answer"] = rest
    acc = [LABEL.sub("", x) for x in (r.get("accepted_answers") or [])]
    r["accepted_answers"] = [x for x in dict.fromkeys(acc) if x.strip()]
    return True
```

실제 결과: 정답 ③ `x^{6}` → `x^{6}`, 인정 답 `["\u2462 x^{6}", "\u2462x^{6}"]` → `["x^{6}"]`.

**핵심 설명**

- 이 규칙이 없으면 학생이 `x^6` 이라고 바르게 답해도 정답 ③ `x^{6}` 과 달라 **오답 처리**됩니다. 324문항이 그랬습니다. 보정 중에서도 가장 중요한 규칙 가운데 하나입니다.
- **번호만 있는 답(⑤)은 그대로 둡니다.** "보기에서 고르는" 주관식의 답일 수 있기 때문입니다.
- **인정 답(`accepted_answers`)도 함께 고칩니다.** 정답만 고치고 인정 답을 그대로 두면 앞뒤가 맞지 않습니다.
- 해설이 같은 번호로 시작하면 해설 앞의 번호도 지웁니다(`R2b_solution_label`, 349건).

## R3: 보기가 지문에 든 주관식 → 객관식

```python
def rule_sa_to_mc(r) -> str | None:
    """R3: 지문 안에 \u2460 … \u2464 보기가 들어 있는 '주관식'을 객관식으로. 정답을 번호로 맞추지 못하면 None(제외 대상)."""
    if r["qtype"] != "short_answer":
        return None
    s = r["stem_md"]
    pos = [s.find(ch) for ch in C[:5]]
    if any(p < 0 for p in pos) or pos != sorted(pos) or s.count("\u2460") != 1:
        return None
    head, body = s[:pos[0]].rstrip(), s[pos[0]:]
    if not re.search(r"(것은|것을|것만을|것끼리|\?)\s*\??\s*(\(.*\))?\s*$", head):
        return None
    parts = re.split(f"(?=[{C[:5]}])", body)
    choices = [p.strip() for p in parts if p.strip()]
    if len(choices) != 5:
        return None
    a = str(r.get("answer") or "").strip()
    m = re.fullmatch(f"[{C[:5]}]", a)
    if m:
        idx = C.index(a) + 1
    else:
        hit = [i + 1 for i, ch in enumerate(choices) if _norm(LABEL.sub("", ch)) == _norm(a)]
        if len(hit) != 1:
            return "nomatch"
        idx = hit[0]
    r["stem_md"], r["choices"], r["qtype"] = head, choices, "multiple_choice"
    r["answer"], r["accepted_answers"] = str(idx), []
    return "ok"
```

예시: 지문 `다음 중 옳은 것은?` ① `$1+1=3$` ② `$2+2=4$ …` ⑤ `$5+5=11$`, 정답 `2+2=4` → 지문 `다음 중 옳은 것은?`, 보기 5개, 정답 `2`.

**핵심 설명**

- **조건이 까다롭습니다.** ①~⑤ 가 모두 순서대로 있고, ① 이 한 번만 나오고, 그 앞 문장이 "…것은?" 같은 질문으로 끝나야 합니다. 이 조건이 맞아야 "지문 뒤쪽이 보기 목록"이라고 확신할 수 있습니다.
- **정답을 보기 번호로 맞춥니다.** 정답이 ③ 이면 바로 3, 정답이 `2+2=4` 처럼 내용이면 보기 중 내용이 같은 것을 찾습니다. 비교할 때 `$`, `\left`, 공백을 지우고 `\geq` 와 `\ge` 를 같게 봅니다(`_norm`).
- **딱 하나가 맞을 때만** 바꿉니다. 맞는 보기가 없거나 둘 이상이면 `"nomatch"` 를 돌려주고, 이 문항은 **뺍니다.** 학생이 주관식 답칸에 보기 내용을 그대로 옮겨 쓰게 하는 것보다 객관식으로 바꾸는 편이 좋지만, 정답 번호를 확신할 수 없다면 내지 않습니다.

## R4: 소문항 답 묶음은 뺀다

```python
        if r["qtype"] == "short_answer" and (len(re.findall(f"[{C}]", str(r.get("answer")))) >= 2
                                             or re.search(r"\(1\).*\(2\)", str(r.get("answer")))):
            auto_ex = "R4 소문항 여러 개의 답이 한 칸에 있음"
```

정답이 ① 3 ② 5 나 `(1) 12 (2) 7` 처럼 소문항 여러 개의 답을 한 칸에 담은 문항입니다. 쪼개기가 덜 된 문항이라, 학생이 한 칸에 두 답을 어떤 형식으로 써야 할지 알 수 없습니다. 고칠 수 없으므로 **뺍니다**(68개).

## R5: 보기의 찌꺼기

```python
def rule_choices(r) -> list[str] | None:
    """R5: 보기의 $ 짝·표 조각 찌꺼기를 걷어 낸다. 걷어 낸 내용이 단순한 수·식일 때만 바꾼다."""
    ch = r.get("choices") or []
    if r["qtype"] != "multiple_choice" or not any(_choice_broken(c) for c in ch):
        return None
    out = []
    for c in ch:
        if not _choice_broken(c):
            out.append(c)
            continue
        lab = c.strip()[0] if c.strip()[:1] in C else ""
        body = c.strip()[1:] if lab else c.strip()
        clean = re.sub(r"\s+", " ", JUNK.sub(" ", body)).strip().rstrip(".").strip()
        if not SIMPLE.match(clean):
            return None
        mu = re.fullmatch(r"(-?[\d.]+)\s*([가-힣]+)", clean)
        out.append(f"{lab} ${mu.group(1)}${mu.group(2)}" if mu else f"{lab} ${clean}$")
    return out
```

예시: 보기 `\u2461 $5 \\ \text{` (표 조각이 붙어 `$` 짝이 깨짐) → ② `$5$`.

**핵심 설명**

- 보기가 표에서 잘려 나오면서 `\\`, `\text{`, `\end{array}` 같은 조각이 붙은 경우입니다.
- **걷어 낸 결과가 단순한 수나 식(`SIMPLE`)일 때만** 바꿉니다. `5`, `\sqrt{3}`, `\frac{1}{2}`, `3+2i` 같은 것입니다. 걷어 낸 뒤에도 복잡한 내용이 남으면 원래 뜻을 확신할 수 없으므로 **보기 다섯 개 모두 바꾸지 않습니다**(`return None`). 그런 문항은 손 보정으로 넘깁니다.
- `5개` 처럼 수와 단위가 붙어 있으면 `$5$개` 로, 수만 수식으로 감쌉니다.

## R6: 지문 맨 앞의 원본 문항 번호

```python
# R6 지문 맨 앞의 원본 문항 번호 ('03 다음은 …', '3-1 다음 …', '$1-1$ 다음 …')
STEM_NO = re.compile(r"^\s*(?:\d{1,3}(?:-\d)?|\$\d-\d\$)\.?\s+(?=(?:다음|아래|위|오른쪽|왼쪽|그림|표)\S*)")
```

| 입력 | 결과 |
|---|---|
| `03 다음 그림에서 $x$ 의 값을 구하시오.` | `다음 그림에서 $x$ 의 값을 구하시오.` |
| `3-1 다음 표를 보고 답하시오.` | `다음 표를 보고 답하시오.` |
| `12 명의 학생이 있다.` | (그대로) |

**핵심 설명**

- 교재의 문항 번호가 지문에 들어온 경우입니다. 학생에게는 "왜 03 이지?" 하는 혼란만 줍니다.
- **번호 뒤에 "다음, 아래, 그림, 표" 같은 말이 올 때만** 지웁니다(`(?=…)`). `12 명의 학생` 처럼 지문의 수일 수도 있기 때문입니다. 번호 뒤에 올 말을 좁게 정해, 지워도 되는 경우만 잡습니다.
- 초등은 번호 모양이 달라(`46. 연우네 학교 …`) `--strict` 에서 쓰는 R6b 를 따로 두었습니다(7-3).

## 규칙의 순서와 기록

`main` 은 문항마다 규칙을 정해진 순서로 적용하고, 적용한 것을 기록합니다.

```python
    for r in rows:
        o = ov.get(r["source_ref"], {})
        fix = []
        auto_ex = None
        conv = rule_sa_to_mc(r)                     # R3 먼저: 보기 원문자를 R1 이 지우기 전에
        ...
        if rule_answer_label(r):                    # R2
            fix.append("R2_answer_label"); cnt["R2_answer_label"] += 1
        if not o.get("keep_circled") and conv != "ok":   # R1 (R3 으로 바꾼 문항은 건너뜀)
            ...
        newc = rule_choices(r)                      # R5
        ...
        # 손 보정(choice_set, stem_subs) → R6 → 해설 원본 살리기 → 필드 덮어쓰기   (05-2)
        ...
        if fix:
            r["source_meta"] = {**(r.get("source_meta") or {}), "fix": fix, "fix_note": o.get("note", "")}
        if o.get("include"):
            auto_ex = None
        if o.get("exclude") or auto_ex:
            ...
            excluded.append((r["source_ref"], o.get("exclude") or auto_ex))
            continue
        out.append(r)
```

(가운데 일부를 줄이고 주석을 붙였습니다.)

**핵심 설명**

- **순서가 중요합니다.** R3 이 먼저 와야 합니다. R1 이 먼저 돌면 지문의 보기 목록에서 원문자를 지워 버려, R3 이 보기를 찾지 못합니다. 그래서 R3 으로 객관식이 된 문항(`conv == "ok"`)은 R1 을 건너뜁니다.
- **적용한 규칙 이름을 문항에 남깁니다**(`source_meta.fix`). 손 보정 메모(`fix_note`)도 함께 남겨, 나중에 "이 문항은 원본과 왜 다르지?"에 답할 수 있습니다.
- **뺀 문항은 사유와 함께 따로 저장합니다**(`aihub_excluded.jsonl`). 손 보정에서 `include` 를 적으면 자동 제외를 되돌릴 수 있습니다. 규칙이 잘못 뺀 문항을 사람이 살리는 통로입니다.
- **빠진 문항은 DB 에서 퇴역 처리합니다.** 이미 DB 에 들어가 있던 문항이 이번 결과에서 빠졌다면, 07 스크립트가 `retired` 로 바꿉니다(02-1, 12-2).

## 직접 해 보기

1. 결과를 원래 파일과 다른 곳에 써서, 고친 문항의 전과 후를 비교합니다.

```powershell
New-Item -ItemType Directory -Force data\try | Out-Null
[Console]::OutputEncoding = [Text.Encoding]::UTF8          # 파이프로 넘긴 한글이 깨지지 않게(05-4)
python scripts\21_aihub_fix.py --out data\try\aihub_A_fixed.jsonl --list sub | Select-Object -First 12
```

2. 뺀 문항의 사유를 세어 봅니다.

```powershell
python -c "import json, collections; print(collections.Counter(json.loads(l)['reason'][:12] for l in open(r'data\try\aihub_excluded.jsonl', encoding='utf-8')).most_common(5))"
```

3. `--list sub` 출력에서 R1 이 지우면 안 되는 번호를 지운 경우가 있는지 찾아보세요. 찾았다면 그 문항을 손 보정 파일에 `keep_circled: true` 로 적는 방법을 05-2 에서 봅니다.
