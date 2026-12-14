이 쪽에서는 초등 라벨을 문항 JSONL 로 바꾸고(04번), 바로 쓸 수 있는 문항만 고르는 점검(21번 `--strict`)을 만듭니다. 점검 규칙은 처음부터 완성된 것이 아니라, **직접 풀어 본 표본에서 결함을 찾을 때마다 하나씩 늘린 것**입니다. 그 과정을 그대로 따라갑니다.

## 이 장에서 배울 것

- 기존 정규화 스크립트에 초등을 더하되, 중·고등 결과는 그대로 두는 방법
- 스크립트의 입력·출력 경로를 인자로 바꿔 같은 코드를 다른 데이터에 쓰기
- 점검 S1~S8: 해설이 정답을 말하는가, 수식이 깨지지 않았는가, 다른 문제의 해설은 아닌가
- 정답을 학생 입력에 맞게 정리하는 규칙 R7

## 1단계: 정규화 스크립트 넓히기

`scripts/04_normalize_aihub.py` 에 네 군데를 고쳤습니다.

```python
PATTERNS = ("TL_*.zip", "VL_*.zip", "TL_*.zip.part0", "VL_*.zip.part0")   # AI Hub 다운로드는 .zip.part0 이름(통째 zip)

GRADE_CODE = {
    ("초등학교", "3학년"): "e3", ("초등학교", "4학년"): "e4", ("초등학교", "5학년"): "e5", ("초등학교", "6학년"): "e6",
    ("중학교", "1학년"): "m1", ("중학교", "2학년"): "m2", ("중학교", "3학년"): "m3",
    ("고등학교", "1학년"): "h1",
}
```

**핵심 설명**: `GRADE_CODE` 에 없는 학년은 `normalize_one` 이 건너뜁니다(`skipped_no_ref_or_grade`). 그래서 지금까지 초등 문항은 읽혀도 모두 버려졌습니다. 학년 코드 `e3`~`e6` 은 DB `questions` 표의 `grade_code` 제약에 처음부터 들어 있던 값이라 DB 는 고칠 필요가 없었습니다.

단원은 07-2 의 대응표로 찾습니다. 초등만 학년·학기를 열쇠에 넣습니다.

```python
    um, unit_basis = None, None
    if gcode.startswith("e"):            # 초등: (학년, 학기, 코드) 로만 찾는다 (중·고 표의 코드와 섞지 않음)
        um = unit_map.get("elem", {}).get((gcode, str(raw.get("semester")), codes22[0] if codes22 else ""))
        unit_basis = "elementary" if um else None
    elif codes22 and unit_map.get("2022", {}).get(codes22[0]):
        um, unit_basis = unit_map["2022"][codes22[0]], "2022"
```

`if gcode.startswith("e")` 로 **초등을 먼저 가르고**, 나머지는 예전 코드 그대로 둡니다. 이렇게 하면 중·고등 문항의 처리 경로는 한 줄도 바뀌지 않습니다.

마지막으로 원하는 학교급 zip 만 읽는 `--school` 을 더했습니다.

```python
def iter_label_files(root: Path, limit: int | None, school: str | None = None):
    """root 아래 라벨 zip 안의 JSON 을 하나씩. school(예: '초등학교')을 주면 zip 이름에 그 글자가 든 것만 읽는다."""
    n = 0
    zips = sorted({p for pat in PATTERNS for p in root.rglob(pat)})
    if school:
        zips = [z for z in zips if school in z.name]
```

실행은 출력 폴더를 **따로** 줍니다. 기존 `data/aihub_normalized/` 의 중·고등 결과를 덮어쓰지 않기 위해서입니다.

```powershell
python scripts\04_normalize_aihub.py --root "D:\AIHub_Data\download\30.수학_교과_문제_풀이과정_데이터\3.개방데이터\1.데이터" --school 초등학교 --out data\aihub_elementary
```

```
AI Hub 정제 결과  (읽은 JSON 8052개, 중복 source_ref 0개 제외, 출력 8052개)
등급: A 2562 | B 3449 | C 2041
...
단원 매핑: 2022 기준 8052개, 2015 코드로 보충 0개, 매핑 실패 0개, 신뢰도 낮음(검토 필요) 108개
```

등급의 뜻은 04장과 같습니다. **A** 는 글자만으로 완전한 문항, **B** 는 그림이 필요한 문항, **C** 는 보기·정답이 깨져 쓸 수 없는 문항입니다. "신뢰도 낮음 108개"는 07-2 의 medium 4개 조합에 속한 문항 수입니다.

## 2단계: 보정 스크립트를 다른 데이터에 쓰기

`scripts/21_aihub_fix.py` 는 입력과 출력 경로가 중·고등 파일로 **고정**되어 있었습니다. 경로를 인자로 바꾸되 기본값은 예전 그대로 둡니다.

```python
def main():
    global SRC, OUT, OV
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", choices=["sub"])
    ap.add_argument("--src", type=Path, default=SRC, help="04 정제 결과 (기본: 중·고등 aihub_A.jsonl)")
    ap.add_argument("--out", type=Path, default=OUT, help="보정 결과 (제외 목록은 같은 폴더 aihub_excluded.jsonl)")
    ap.add_argument("--ov", type=Path, default=OV, help="손 보정 덮어쓰기 파일 (없으면 건너뜀)")
    ap.add_argument("--strict", action="store_true",
                    help="초등용: S1~S4 자동 점검에 걸리면 제외, R7 기호 정답 허용, 원본 번호('46. ') 제거")
    a = ap.parse_args()
    SRC, OUT, OV = a.src, a.out, a.ov
```

**핵심 설명**: 인자 없이 `python scripts\21_aihub_fix.py` 로 돌리면 예전과 똑같이 중·고등을 처리합니다. 고친 뒤 실제로 중·고등 결과가 바이트 단위로 같은지 `cmp` 로 확인했습니다(07장 원칙 1). `--strict` 는 초등에만 씁니다.

## 3단계: 엄격 점검을 표본으로 키우기

### 처음 만든 점검 S1~S4

A 등급 2,562문항을 그냥 쓰지 않고, 먼저 간단한 점검을 시험해 보았습니다. 어떤 기준에 몇 문항이 걸리는지부터 세었습니다.

| 점검 | 걸림 | 판단 |
|---|---|---|
| S1 해설 없음 | 130 | 제외. 학생이 틀렸을 때 볼 해설이 없음 |
| S2 `$` 짝 안 맞음 | 29 | 제외. 화면에서 수식이 깨져 보임 |
| S3 정답이 해설에 안 나옴 | 421 | 섞여 있음. 진짜 문제와 표기 차이가 함께 걸림 |
| S4 보기에 수식 찌꺼기 | 소수 | 제외 |

S3 를 열어 보니 진짜 문제(`정답 1÷8` 인데 해설은 `7÷9` 를 풂)와 표기만 다른 것(`7L 800mL` 과 `7 \mathrm{~L} 800 \mathrm{~mL}`)이 섞여 있었습니다. 그래서 비교하기 전에 단위 글꼴 표기를 정리하는 함수를 두었습니다.

```python
def _strict_norm(s: str) -> str:
    """해설 속 정답 찾기용: 공백·$·중괄호·간격 명령·단위 글꼴 표기를 지워 '7 \\mathrm{~L}' 과 '7L' 을 같게 본다."""
    s = re.sub(r"\\(?:left|right|quad|qquad|,|;|!)", "", s or "")
    s = re.sub(r"\\mathrm\{~?([^}]*)\}", r"\1", s)
    s = s.replace("\\dfrac", "\\frac").replace("\\tfrac", "\\frac").replace("~", "")
    return re.sub(r"[\s${}]", "", s)
```

### 표본 1차(80문항): 결함 약 10%

점검을 통과한 문항 중 학년마다 20개씩 80문항을 뽑아 **직접 풀었습니다.** 객관식과 대부분의 주관식은 맞았지만, 다음과 같은 결함이 약 10% 나왔습니다.

| 결함 | 실제 사례 | 새 점검 |
|---|---|---|
| 지문과 해설이 다른 문제 | 지문은 5/12 − 3/8 인데 정답·해설은 3 6/9 − 2 5/9 | **S7** 지문 수식의 수가 해설에 하나도 없으면 제외 |
| 문제 자료가 빠짐 | "다음 6개의 수의 평균은?" 인데 수가 없음 | **S7** 그림·표·수식 없는 "다음 …" 주관식 제외 |
| 글자 인식 오류 | `\neg`, `\llcorner`(ㄱ·ㄴ), Ⓛ(㉡), "풍선 I75개"(175) | **S5** 깨진 글자 목록 |
| 수식 끝 기호 빠짐 | "… = 2 1/3 −" (○ 가 빠짐) | **S6** 연산자로 끝나는 수식 |
| 정답이 여러 줄 수식 | 정답 칸에 `\begin{aligned} …` | **S8** |
| 정답 끝 쉼표 | "이등변삼각형," | **R7** 쉼표 지움(수정) |

그리고 S3 를 숫자 정답뿐 아니라 **기호·낱말 정답**까지 넓혔습니다. "정육면체를 모두 찾아 기호를 쓰세요 → 나, 라" 같은 문항의 해설이 "정육면체는 정사각형 6개로 둘러싸인 도형입니다"로만 끝나서, 학생이 왜 나, 라인지 알 수 없었기 때문입니다.

### 완성된 점검 함수

```python
def strict_check(r: dict) -> str | None:
    sol = (r.get("solution_md") or "").strip()
    if not sol:
        return "S1 해설 없음"
    for name, text in [("지문", r.get("stem_md") or ""), ("해설", sol)] + [("보기", c) for c in r.get("choices") or []]:
        if text.replace("\\$", "").count("$") % 2:
            return f"S2 {name}의 $ 짝이 안 맞음"
    if "\\begin" in str(r.get("answer") or ""):
        return "S8 정답이 여러 줄 수식"
    if r.get("qtype") == "short_answer":
        ans = str(r.get("answer") or "")
        nsol = _strict_norm(sol)
        core = _strict_norm(_UNIT_TAIL.sub("", SYMBOL_LABEL.sub(r"\2", ans)))
        if re.search(r"\d", core):
            ok = core in nsol
        else:
            pieces = [_strict_norm(p) for p in re.split(r"[,，]", ans)]
            ok = all(p in nsol for p in pieces if p)
        if not ok:
            return "S3 정답이 해설에 나오지 않음"
    ...
    stem_nums = [n for m in _MATH_SPAN.findall(stem) for n in _numbers(m)]
    big = [n for n in stem_nums if len(n) >= 2] or stem_nums
    sol_nums = set(_numbers(sol))
    if big and not any(n in sol_nums for n in big):
        return "S7 지문의 수가 해설에 하나도 없음(다른 문제의 해설)"
    ...
    if wrong_equality(sol):
        return "S9 해설 속 등식의 값이 서로 다름(계산 오류)"
    return None
```

**핵심 설명**

- 함수는 **문제가 있으면 사유 문자열, 없으면 `None`** 을 돌려줍니다. 사유는 `aihub_excluded.jsonl` 에 그대로 남아, 나중에 "왜 이 문항이 빠졌지?"를 찾을 수 있습니다.
- 점검 순서에도 이유가 있습니다. S8(여러 줄 정답)은 S3(정답이 해설에 있는가)보다 먼저 봅니다. 여러 줄 수식은 해설과 비교하는 것 자체가 의미 없기 때문입니다.
- S3 의 숫자 정답은 단위(`_UNIT_TAIL`: 개, 명, cm, kg …)와 앞의 기호(`㉡ `)를 뗀 값으로 비교합니다. "㉡ 11 1/3"이 정답이면 해설에 "11 1/3"이 있으면 됩니다.
- S7 은 지문 수식에서 **두 자리 이상의 수**를 먼저 봅니다. 한 자리 수(2, 3 …)는 우연히 해설에 나올 가능성이 커서 판단 근거로 약하기 때문입니다.
- S9 는 다음 쪽(07-4)에서 따로 설명합니다.

## 정답 정리 규칙 R7: 학생 입력에 맞추기

점검이 "빼는" 규칙이라면, R7 은 "고치는" 규칙입니다. 초등 학생이 실제로 입력할 만한 답을 허용 답(`accepted_answers`)에 더합니다.

```python
def rule_symbol_answer(r: dict) -> bool:
    if r.get("qtype") != "short_answer":
        return False
    changed = False
    ans = str(r.get("answer") or "")
    if re.search(r"[,，]\s*$", ans):                       # '이등변삼각형,' -> '이등변삼각형'
        r["answer"] = re.sub(r"[,，]\s*$", "", ans)
        ...
    num = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*([가-힣]{1,3}|%)\s*", str(r.get("answer") or ""))
    if num and num.group(1) not in (r.get("accepted_answers") or []):      # '36상자' -> '36' 도 정답 (단위 생략)
        r["accepted_answers"] = list(r.get("accepted_answers") or []) + [num.group(1)]
        changed = True
    m = SYMBOL_LABEL.match(str(r.get("answer") or ""))     # '㉡ 11 \frac{1}{3}' -> '㉡', '11 \frac{1}{3}' 도 정답
    ...
```

**핵심 설명**: 채점 엔진(08장)은 "8개"와 "8"을 같게 보는 단위 목록을 이미 갖고 있지만, "상자", "칸" 같은 단위는 몰랐습니다. 엔진을 고치면 모든 학년에 영향이 가므로, 초등 데이터 쪽에서 허용 답을 더하는 방법을 택했습니다. 고친 뒤 3,381문항 전부에 대해 "저장된 정답", "띄어쓰기 뺀 정답", "숫자만 쓴 답"을 넣어 채점해 보았고 실패는 0건이었습니다.

```python
for q in 초등_문항:
    resp = q["answer"] if q["qtype"] != "multiple_choice" else [int(x) for x in q["answer"].split(",")]
    assert grade(q, resp)                           # 저장된 정답 그대로
    assert grade(q, re.sub(r"\s", "", q["answer"]))  # 띄어쓰기 없이
```

## 결과

```powershell
python scripts\21_aihub_fix.py --strict --src data\aihub_elementary\aihub_A.jsonl --out data\aihub_elementary\elementary_A_fixed.jsonl --ov data\aihub_elementary\review\elementary_overrides.jsonl
```

```
2562 -> 1571행 data\aihub_elementary\elementary_A_fixed.jsonl
보정: {'excluded:S3': 537, 'excluded:S1': 129, 'excluded:S5': 121, 'excluded:S7': 112, 'excluded:S8': 40,
       'excluded:S9': 26, 'excluded:S2': 20, 'R7_symbol_answer': 192, 'R1_sub_label': 175, ...}
```

글자 문항(A)은 2,562개 중 **1,571개**가 남았습니다. 가장 많이 빠진 사유는 S3(해설이 정답을 말하지 않음)입니다. 원본 해설 중에는 "1kg 보다 무거우면 kg 단위를 씁니다"처럼 개념만 말하고 답을 밝히지 않는 것이 많았습니다.

## 직접 해 보기

1. 점검을 하나 골라(예: S6) `tests/test_elementary.py` 의 해당 테스트를 읽어 보세요. 실제 문항 번호가 주석에 있습니다.
2. `aihub_excluded.jsonl` 을 열어 사유별로 몇 개씩 빠졌는지 세어 보세요.
3. 빠진 문항 중 하나를 골라 원본(`aihub_A.jsonl`)과 비교해, 점검이 옳았는지 직접 판단해 보세요.
