정규화의 마지막 단계는 문항마다 등급을 매기고, 전체 결과를 보고서로 남기는 일입니다. 이 쪽에서는 등급을 정하는 코드와, 해설을 따로 다루는 방법, 그리고 보고서 두 개(`normalize_report.txt`, `coverage_after.csv`)를 읽는 법을 봅니다.

## 이 장에서 배울 것

- 수식 깨짐을 찾는 세 가지 정규식(`damage_of`)
- 문항 쪽 깨짐과 해설 쪽 깨짐을 따로 보는 이유
- 깨지거나 그림이 필요한 해설은 비우고, 원본은 `source_meta` 에 보관하기
- A(글자 완비)·B(그림 필요)·C(검수 필요) 판정
- `normalize_report.txt` 와 `coverage_after.csv` 읽기, 출처를 합친 표(`20_coverage_all.py`)

## 1. 수식 깨짐 찾기

```python
# ---- 3.2판 조사에서 검증한 손상 탐지 규칙 (그대로 이어받음) ----
GLUED_DIGIT = re.compile(r"(?<=[A-Za-z0-9)\]}])\$\d")
CIRCLED_AFTER_LETTER = re.compile(r"(?<![\\A-Za-z])[A-Za-z][\u2460\u2461\u2462\u2463\u2464\u2465\u2466\u2467\u2468\u2469]")
CIRCLED_AFTER_SYMBOL = re.compile(r"[0-9)\]}=^][\u2460\u2461\u2462\u2463\u2464\u2465\u2466\u2467\u2468\u2469](?!\s*\\end)")
DAMAGE_CHECKS = (("glued_digit", GLUED_DIGIT), ("circled_after_letter", CIRCLED_AFTER_LETTER),
...
def damage_of(text: str) -> list[str]:
    return [name for name, rx in DAMAGE_CHECKS if rx.search(text)]
```

**핵심 설명**

| 규칙 | 찾는 모양 | 뜻 |
|---|---|---|
| `glued_digit` | `…3$0` | 수식이 끝나는 `$` 바로 뒤에 숫자가 붙음. 숫자 일부가 수식 밖으로 밀려난 흔적 |
| `circled_after_letter` | f② | 영문자 바로 뒤에 원문자. 수식 기호가 원문자로 잘못 인식된 흔적 |
| `circled_after_symbol` | =③, )② | 숫자·괄호·등호 뒤에 원문자 |

- **주석의 "3.2판 조사에서 검증한"** 이 중요합니다. 이 세 규칙은 03-4 의 조사 도구에서 표본을 직접 읽으며 오탐을 줄인 결과를 그대로 가져왔습니다. 예를 들어 `circled_after_symbol` 에서 `+`, `-` 를 뺀 것은 ①-② 같은 연립방정식 표기를 깨짐으로 잡지 않기 위해서입니다.
- **`(?<=…)`, `(?<!…)`, `(?!…)`** 는 앞뒤 조건만 보고 글자는 먹지 않는 정규식 문법입니다. `(?<![\\A-Za-z])` 는 "앞에 역슬래시나 영문자가 없을 때"라는 뜻으로, `\alpha`② 같은 LaTeX 명령 안을 잘못 잡지 않게 합니다.
- **조사 도구와 같은 규칙을 씁니다.** 조사에서 센 숫자와 정규화 결과의 숫자를 비교할 수 있어야, 정규화가 조사의 결론대로 동작하는지 확인할 수 있습니다.

## 2. 문항 쪽과 해설 쪽을 따로

```python
    # ---- 글자 깨짐 (문항·선택지·정답 / 해설을 따로 본다)
    dmg_main: set[str] = set()
    for i in stem_vis:
        dmg_main.update(damage_of(i.text))
    for it in choice_items:     # 선택지는 동그라미 숫자를 떼고 조각별로 검사 (정상적인 '1\u2462' 오탐 방지)
        if it.kind == "figure":
            continue
        for txt in split_marked(it.text).values():
            for one in txt.split("\u0000"):
                dmg_main.update(damage_of(one))
        if qtype == "short_answer" and it in ans_items:
            dmg_main.update(damage_of(it.text))
    if dmg_main:
        reasons.append("broken_math_in_stem_or_choice:" + ",".join(sorted(dmg_main)))
    dmg_sol = set(damage_of(sol_raw))
```

**핵심 설명**

- **문항·보기·정답이 깨지면 C** 입니다. 학생이 문제를 제대로 읽을 수 없거나, 맞게 풀어도 오답이 될 수 있기 때문입니다.
- **해설만 깨졌으면 C 가 아닙니다.** 03-4 조사에서 깨짐 의심 323개 중 261개가 "해설에서만" 깨졌습니다. 문항과 정답이 멀쩡하면 해설만 새로 쓰면 쓸 수 있습니다. 그래서 해설 깨짐은 따로(`dmg_sol`) 셉니다.
- **보기는 원문자를 떼고 검사합니다.** 상자에 ① 1③ … 처럼 들어 있으면 1③ 이 `circled_after_symbol` 에 걸립니다. 하지만 이것은 보기 ① 의 값 `1` 다음에 보기 ③ 이 오는 정상 표기입니다. `split_marked` 로 보기마다 나눈 뒤 검사해 이런 오탐을 막았습니다.

## 3. 해설: 비우고, 원본은 보관

```python
    solution_md = None
    if not sol_raw:
        flags.add("solution_missing")
    elif dmg_sol:
        flags.add("solution_broken")
    else:
        solution_md = finalize_with_tables(sol_raw)
    if sol_figs:
        flags.add("solution_needs_figure")
        solution_md = None      # 그림이 있어야 이해되는 해설은 학생에게 그대로 보이지 않고, 새로 만들 때까지 비워 둔다
```

```python
        "solution_raw_broken": finalize_with_tables(sol_raw) if (sol_raw and solution_md is None) else None,
```

**핵심 설명**

해설은 네 가지 경우로 나뉩니다.

| 경우 | `solution_md` | 표시 | 개수 |
|---|---|---|---|
| 정상 | 해설 글 | (없음) | 대부분 |
| 해설이 없음 | 비움(`None`) | `solution_missing` | 397 |
| 해설이 깨짐 | 비움, 원본은 `solution_raw_broken` 에 | `solution_broken` | 273 |
| 해설에 그림이 필요함 | 비움, 원본은 `solution_raw_broken` 에 | `solution_needs_figure` | 1,077 |

- **깨진 해설을 학생에게 보여 주지 않습니다.** 이상한 기호가 섞인 해설은 학생을 더 헷갈리게 합니다. 해설이 비어 있으면 앱은 "(이 문제는 해설을 준비 중입니다.)"라고 표시합니다(`app/tutor.py`).
- **그림이 필요한 해설도 비웁니다.** "그림과 같이 보조선을 그으면"으로 시작하는 해설을 그림 없이 보여 주면 이해할 수 없습니다.
- **원본은 버리지 않습니다.** 비운 해설의 원본은 `source_meta.solution_raw_broken` 에 남겨, 나중에 해설을 새로 쓸 때 참고합니다. 5장의 품질 보정에서 이 원본을 고쳐 살린 문항이 많습니다(`solution_from_raw`, 5-2).
- **해설은 등급에 영향을 주지 않습니다.** 해설이 없어도 문항과 정답이 멀쩡하면 A 가 될 수 있습니다. 문제 풀이 연습에는 문항과 정답이 핵심이기 때문입니다.

## 4. 등급 정하기

```python
    # ---- 등급
    if reasons:
        tier = "C"
    elif stem_figs or choice_figs:
        tier = "B"
    else:
        tier = "A"
    if unit_basis == "2015_fallback":
        flags.add("unit_by_2015_fallback")
    if um is None:
        flags.add("unit_unmapped")
    elif um.get("confidence") and um["confidence"] != "high":
        flags.add("unit_medium_confidence")
```

**핵심 설명**

- **`reasons`(C 가 될 이유)가 하나라도 있으면 C** 입니다. 지금까지 본 이유들이 여기로 모입니다.
- **지문이나 보기에 그림이 있으면 B** 입니다. 해설 그림은 3절에서 따로 처리했으므로 여기서는 보지 않습니다.
- **나머지는 A** 입니다.
- **`reasons` 와 `flags` 를 구분합니다.** `reasons` 는 "그래서 쓸 수 없다"는 이유, `flags` 는 "고쳤다·표시해 둔다"는 기록입니다. A 등급 문항도 `flags` 를 가질 수 있습니다(예: 소수점 공백을 고친 A 문항).
- **단원 표시는 등급과 따로입니다.** 단원 대응이 불확실해도 문항 자체는 멀쩡하므로 등급을 내리지 않고 표시만 남깁니다.

## 5. 보고서 읽기: normalize_report.txt

전체 실행(중·고등)의 보고서를 줄마다 읽어 봅니다.

```
AI Hub 정제 결과  (읽은 JSON 10228개, 중복 source_ref 0개 제외, 출력 10228개)
등급: A 5674 | B 3967 | C 587
  - A+B(사용 가능 후보) 9641개 / 바로 쓸 수 있는 A 5674개
```

첫 세 줄이 결론입니다. 1만 228개를 읽어 중복 없이 모두 처리했고, 바로 쓸 수 있는 A 가 5,674개입니다. 03-4 조사의 A 5,413개보다 늘어난 것은 표를 글자로 바꾸고(B → A), 해설 문제를 C 에서 뺐기(C → A) 때문입니다.

```
C 가 된 이유(한 문항에 이유가 여러 개일 수 있음):
  - choices_incomplete: 336
  - answer_unparsed: 149
  - broken_math_in_stem_or_choice:glued_digit: 96
  - choice_conflict: 91
  - no_stem_text: 44
  - answer_is_figure: 35
  - answer_ambiguous: 17
  - stem_incomplete: 8
  - broken_math_in_stem_or_choice:circled_after_symbol: 3
  - no_answer: 2
  - broken_math_in_stem_or_choice:circled_after_letter: 1
```

| 이유 | 뜻 | 다시 살릴 수 있나 |
|---|---|---|
| `choices_incomplete` | 보기 ①~⑤ 중 빠진 것이 있음 | 원천 이미지를 보고 손 보정하면 가능 |
| `answer_unparsed` | 정답에서 번호·값을 못 읽음 | 손 보정 |
| `broken_math…` | 문항·보기의 수식 깨짐 | 원천 이미지를 보고 손 보정 |
| `choice_conflict` | 같은 번호 보기가 두 가지 | 손 보정 |
| `no_stem_text` | 지문 글이 없음(이미지뿐) | 어려움 |
| `answer_is_figure` | 정답이 그림 | 이 앱의 채점 방식으로는 불가 |
| `answer_ambiguous` | 복수 정답처럼 보이나 지문에 근거가 없음 | 손 보정 |
| `stem_incomplete` | 질문이 빠짐 | 불가 |

- **가장 많은 이유부터** 나열됩니다(`most_common`). 보정할 곳을 고를 때 위에서부터 보면 효과가 큽니다.
- 이 앱은 C 587개를 쓰지 않기로 했습니다. A 와 B 만으로도 9,641개가 있었기 때문입니다. C 를 살리는 데 드는 노력은 A·B 의 품질을 높이는 데(5장) 쓰는 편이 학생에게 더 이익이었습니다.

```
고친 것 / 표시한 것 (문항 수):
  - solution_needs_figure: 1077
  - decimal_space_fixed: 730
  - html_cleaned: 517
  - table_rendered: 504
  - solution_missing: 397
  - answer_marker_inferred: 397
  - unit_medium_confidence: 292
  - solution_broken: 273
  - delimiter_fixed: 175
  - multi_answer: 120
  - choices_are_figures: 110
  - mc_without_choices: 70
```

자동으로 고친 것과 사람이 확인해야 할 것이 섞여 있습니다. 5장에서 이 표시들을 출발점으로 보정 작업을 했습니다. 예를 들어 `solution_missing`, `solution_broken` 은 해설 채우기의 대상이 되었습니다.

```
표 변환: 찾은 표 551개 -> 마크다운 표 485, div 격자 0, 병합 칸이라 HTML 표 66, 실패 0
단원 매핑: 2022 기준 10228개, 2015 코드로 보충 0개, 매핑 실패 0개, 신뢰도 낮음(검토 필요) 292개
```

표는 하나도 실패하지 않았고, 모든 문항이 2022 기준으로 단원을 받았습니다. **"0개"도 보고서에 적는 것**이 중요합니다. 0 이 보이면 확인이 끝난 것이고, 줄 자체가 없으면 확인을 했는지 알 수 없습니다.

## 6. 단원 × 난이도 표: coverage_after.csv

```text
unit_id,unit_name,A_low,A_mid,A_high,usable_low,usable_mid,usable_high
U01,다항식의 연산,17,14,3,17,17,7
U02,나머지정리,10,18,13,10,19,14
U03,인수분해,27,15,11,27,15,12
U04,복소수,64,33,7,64,34,8
```

- **`A_…`** 는 글자 완비 문항, **`usable_…`** 는 A + B(그림 문항을 붙이면 쓸 수 있는 것)입니다.
- 이 표를 보고 **어느 단원 카드를 열 수 있는지** 판단합니다. 예를 들어 U01 은 A 만으로도 하 17, 중 14, 상 3 이므로, 단원 합계 34개로 "10개 이상이면 연다"는 규칙(8-3)을 넘습니다. 상 난이도는 3개뿐이지만 카드는 열리고, 상 문항이 떨어지면 가까운 난이도로 이어집니다.
- 문항이 없는 단원도 이름과 함께 0 으로 나옵니다. 단원 목록(`curriculum_units.yaml`)의 모든 단원을 표에 넣기 때문입니다(`load_all_units`). 03-4 에서 겪은 "빈 단원이 표에서 사라지는" 문제를 되풀이하지 않기 위해서입니다.
- 파일은 `utf-8-sig` 로 씁니다. 엑셀에서 바로 열어도 한글이 깨지지 않습니다.

### 출처를 합친 표: 20_coverage_all.py

EBSi 문항을 더한 뒤(14장)에는 출처별 표를 합쳐 봐야 했습니다.

```python
"""EBSi(h1·h2·h3) + AI Hub 단원별 문항 수를 합친 표를 만든다.

    python scripts\\20_coverage_all.py
입력
    data/aihub_normalized/coverage_after.csv      AI Hub (unit_id, unit_name, A_low, A_mid, A_high, usable_low, usable_mid, usable_high)
    data/ebsi/coverage_ebsi_h1.csv / _h2 / _h3     EBSi 학년별 (같은 열) — scripts/16_ebsi_units.py build 결과
출력
    data/coverage_all.csv
      unit_id, unit_name,
      aihub_A, ebsi_h1_A, ebsi_h2_A, ebsi_h3_A,                       (출처별 A 합)
      aihub_usable, ebsi_h1_usable, ebsi_h2_usable, ebsi_h3_usable,   (출처별 usable 합 = low+mid+high)
      A_low, A_mid, A_high, usable_low, usable_mid, usable_high,      (전체 합)
      usable_total
    A = 글자로 완비, usable = A + B (그림·상자·이미지 함께 표시). C(자동 경고)는 빠짐.
비용·외부 쓰기 없음.
"""
```

**핵심 설명**

- **모든 출처가 같은 열 이름으로 표를 만듭니다.** AI Hub 의 `coverage_after.csv` 와 EBSi 의 `coverage_ebsi_h1.csv` 가 같은 열을 가지므로, 합치는 코드는 열 이름대로 더하기만 하면 됩니다. 처음부터 표 모양을 맞춰 둔 덕분입니다.
- **"비용·외부 쓰기 없음"** 을 설명에 적었습니다. 이 스크립트는 파일만 읽고 쓰므로 언제 실행해도 안전하다는 뜻입니다. 이 프로젝트의 스크립트들은 DB 를 바꾸는지 아닌지를 맨 위에 밝혀 둡니다.

## 직접 해 보기

1. 전체 결과의 보고서를 열어 C 이유 중 가장 많은 것을 확인합니다.

```powershell
Get-Content data\aihub_normalized\normalize_report.txt -Encoding utf8
```

2. `coverage_after.csv` 를 엑셀로 열고, `A_low + A_mid + A_high` 가 10 미만인 단원을 찾아봅니다. 그 단원들은 A 만으로는 카드가 열리지 않으므로, B 문항(5-3)이나 다른 출처(14장)로 채워야 합니다.

3. C 문항 하나를 골라 `--inspect`(04-1)로 원본 상자를 보고, 보고서의 이유가 맞는지 확인해 봅니다.

```powershell
python -c "import json; [print(r['source_ref'], r['source_meta']['reasons']) for r in map(json.loads, list(open(r'data\aihub_normalized\aihub_C.jsonl', encoding='utf-8'))[:5])]"
```
