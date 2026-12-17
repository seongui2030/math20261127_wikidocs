규칙(05-1)은 같은 모양으로 수백 번 나오는 결함에 강합니다. 하지만 다음과 같은 결함은 규칙으로 고칠 수 없습니다.

- 보기 ㄹ 에 `=0` 이 빠져 정답 개수가 달라진 문항
- 보기 글자가 옛한글 자모(`ᄂ`)로 들어가 화면에서 이상하게 보이는 문항
- 해설이 아예 없는 문항 550개

이런 문항은 사람이 하나씩 보고 판단해야 합니다. 이 쪽에서는 그 판단을 **파일로 남겨, 언제든 다시 적용할 수 있게** 하는 방법을 봅니다.

## 이 장에서 배울 것

- 손 보정 파일 `aihub_overrides.jsonl` 의 필드
- "나중 줄 우선, 필드별 덮어쓰기" 규칙(`load_overrides`)
- 보정 묶음(`aihub_ov_batch*.py`)을 차수별로 나누고, 순서대로 합치기(`aihub_ov_all.py`)
- 손 보정이 안전하게 적용되도록 막는 장치
- 깨진 해설 원본을 살려 쓰기(`solution_from_raw`)
- 손 보정 파일을 공개 저장소에 올리지 않는 이유

## 1. 손 보정 파일의 모양

`data/aihub_normalized/review/aihub_overrides.jsonl` 은 한 줄에 한 문항의 보정을 적은 파일입니다. 21번 스크립트 맨 위 설명에 필드가 정리되어 있습니다.

```python
    data/aihub_normalized/review/aihub_overrides.jsonl     문항별 손 보정 (나중 줄 우선, 필드별 덮어쓰기)
        {"source_ref", "stem_md"?, "choices"?, "answer"?, "accepted_answers"?, "solution_md"?,
         "stem_subs"?: [[old, new]], "choice_set"?: [[번호, 새 보기]],
         "solution_from_raw"?: true, "solution_subs"?: [[old, new]],
         "exclude"?: "사유", "keep_circled"?: true, "note"}
```

| 필드 | 하는 일 | 실제 사용 수 |
|---|---|---|
| `source_ref` | 어느 문항인가 (필수) | 830 |
| `note` | 왜 고쳤는가 (필수로 씀) | 830 |
| `solution_md` | 해설 전체를 새로 씀 | 550 |
| `stem_subs` | 지문의 일부만 바꿈 `[[바꿀 글자, 새 글자]]` | 167 |
| `solution_from_raw` + `solution_subs` | 깨진 해설 원본을 고쳐 살림 | 154 |
| `choice_set` | 보기 하나만 바꿈 `[[번호, 새 보기]]` | 52 |
| `exclude` | 이 문항을 뺌 (값은 사유) | 51 |
| `answer`, `accepted_answers` | 정답·인정 답을 바꿈 | 43, 37 |
| `stem_md`, `choices` | 지문·보기 전체를 바꿈 | 40, 17 |
| `keep_circled` | R1 규칙을 적용하지 않음 | (필요할 때) |
| `include` | 자동 제외를 되돌림 | (필요할 때) |

**핵심 설명: 작게 바꾸는 필드를 먼저 쓴다**

같은 지문 수정이라도 `stem_md`(전체 교체)보다 `stem_subs`(일부 교체)를 먼저 씁니다. 예를 들어 지문 끝에 `=0` 하나를 넣어야 한다면, 지문 전체를 다시 쓰지 않고 `[["x^{2}-14 x+49$", "x^{2}-14 x+49=0$"]]` 처럼 바뀌는 부분만 적습니다.

- 무엇을 고쳤는지 한눈에 보입니다.
- 나중에 규칙(R1, R6 등)이 바뀌어 지문의 다른 부분이 달라져도, 이 보정은 그대로 적용됩니다. 전체를 덮어쓰면 규칙의 개선이 그 문항에는 반영되지 않습니다.

`note` 는 형식상 선택이지만 실제로는 830줄 모두에 적었습니다. 몇 달 뒤 "이 문항을 왜 이렇게 고쳤지?"라는 질문에 답할 수 있는 것은 이 한 줄뿐입니다.

## 2. 나중 줄 우선, 필드별 덮어쓰기

```python
def load_overrides():
    ov = {}
    if OV.exists():
        for line in open(OV, encoding="utf-8"):
            if line.strip():
                o = json.loads(line)
                ov.setdefault(o["source_ref"], {}).update({k: v for k, v in o.items() if k != "source_ref"})
    return ov
```

**핵심 설명**

- 같은 문항에 대한 줄이 여러 개 있으면, **필드마다 나중 줄의 값이 이깁니다.** 1차에서 지문을 고치고, 10차에서 해설을 더했다면 두 보정이 모두 적용됩니다. 10차에서 같은 문항의 지문을 다시 고쳤다면 10차 것이 적용됩니다.
- 그래서 이전 보정을 지우거나 고치지 않고, **새 줄을 덧붙이기만** 하면 됩니다. 기록이 쌓일 뿐 사라지지 않습니다.
- `dict.update` 한 줄이 이 규칙 전체입니다. 단순한 규칙이라 결과를 예측하기 쉽습니다.

## 3. 차수별 보정 묶음

손 보정은 한 번에 끝나지 않았습니다. 2026년 12월 3일 하루에만 20차례 넘게, 그리고 운영 중 오류 신고를 처리하며 계속 더해졌습니다. 차수마다 파일 하나를 만들었습니다.

```
tools/review/
├─ aihub_ov_batch1.py    1차: 원문자·정답 누출·깨진 지문 (원문 대조)
├─ aihub_ov_batch5.py    5차: 해설 추가(원본 대조·정답 확인)
├─ aihub_ov_batch12.py   12차: 해설 새로 씀(깨진 원본, 계산 확인)
├─ aihub_ov_batch20.py   20차: 해설 직접 작성(원본 없음, 계산 확인)
├─ aihub_ov_batch25.py   25차: 신고 처리 중 발견(빠진 '=0', 옛한글 자모, 보기 중복)
└─ aihub_ov_all.py       전부 다시 만들기
```

25차 묶음의 실제 모양입니다(해설 글은 줄였습니다).

```python
r"""AI Hub 손 보정 25차 (2026-12-08): 오류 신고(M16 보기 줄 바꿈) 처리 중 후보 문항을 풀다가 찾은 결함.
- 014560: 보기 ㄹ 에 '=0' 이 빠짐. 정답 (3)(4개)·해설은 ㄹ 을 (x-7)^2=0 으로 셈 -> 지문에 '=0' 을 넣어 정답·해설과 맞춤.
- 014357: 보기 (5) 'ㄹ' 중복, 보기 글자가 옛한글 자모(U+1100~) -> 한글 호환 자모(ㄱㄴㄷㄹ).
- 014384, 014560: 보기·해설의 옛한글 자모 'ᄂ' -> 'ㄴ'.
정답 직접 풀이: 014560 ㄱ(x+1)^2, ㄷ(x-4)^2, ㄹ(x-7)^2, ㅁ(x+1/2)^2 중근, ㄴ x=±2 -> 4개 (3).
               014357 ㄱ 일차, ㄴ·ㄷ 이차, ㄹ 등호 없음 -> ㄴ,ㄷ (3).  014384 ㄱ·ㄷ 이차, ㄴ·ㄹ 일차 -> ㄱ,ㄷ (2).
    python tools/review/aihub_ov_batch25.py   (aihub_overrides.jsonl 에 덧붙임)"""
import json
from pathlib import Path

OV = Path(__file__).resolve().parents[2] / "data/aihub_normalized/review/aihub_overrides.jsonl"
N = "점검 25차: 신고 처리 중 발견(빠진 '=0', 옛한글 자모, 보기 중복)"

ROWS = [
    {"source_ref": "S3_중등_3_014560",
     "stem_subs": [[r"x^{2}-14 x+49$", r"x^{2}-14 x+49=0$"]],
     "solution_md": r"ㄱ. $(x+1)^{2}=0 \quad \therefore x=-1$ (중근) ... 따라서 중근을 갖는 것은 ㄱ, ㄷ, ㄹ, ㅁ 의 4개이다."},
    {"source_ref": "S3_중등_3_014357",
     "choice_set": [[1, "\u2460 ㄱ, ㄴ"], [2, "\u2461 ㄱ, ㄷ"], [3, "\u2462 ㄴ, ㄷ"], [4, "\u2463 ㄴ, ㄹ"], [5, "\u2464 ㄴ, ㄷ, ㄹ"]]},
    ...
]

with open(OV, "a", encoding="utf-8") as f:
    for r in ROWS:
        f.write(json.dumps({"note": N, **r}, ensure_ascii=False) + "\n")
print(len(ROWS), "줄 추가 ->", OV)
```

**핵심 설명**

- **JSONL 을 손으로 쓰지 않고 파이썬 파일로 씁니다.** LaTeX 해설에는 역슬래시(`\frac`, `\therefore`)가 가득합니다. JSON 에 직접 쓰면 역슬래시를 모두 두 번씩(`\\frac`) 써야 해서 실수가 잦습니다. 파이썬의 `r"..."`(raw 문자열)로 쓰면 LaTeX 를 그대로 적을 수 있고, `json.dumps` 가 알아서 바꿔 줍니다.
- **맨 위 설명에 "정답 직접 풀이"를 적었습니다.** 보정한 사람이 정답을 어떻게 확인했는지가 남습니다. 014560 의 경우 다섯 식의 근을 모두 구해 중근이 4개임을 확인했고, 그래서 원본 정답 ③(4개)과 해설이 맞고 **지문 쪽이 틀렸다**고 판단해 지문에 `=0` 을 넣었습니다. 정답·해설·지문 중 어느 것을 고칠지는 이렇게 계산으로 정합니다.
- **`"a"`(덧붙이기) 모드**로 엽니다. 묶음 하나를 실행하면 손 보정 파일 끝에 줄이 더해집니다.
- **`{"note": N, **r}`** 로 차수의 메모를 모든 줄에 자동으로 붙입니다.

### 전부 다시 만들기: aihub_ov_all.py

```python
r"""AI Hub 손 보정 덮어쓰기 파일을 처음부터 다시 만든다: aihub_ov_batch1.py, 2, 3 ... 을 번호 순서대로 실행.
    python tools/review/aihub_ov_all.py && python scripts/21_aihub_fix.py"""
import re
import runpy
from pathlib import Path

HERE = Path(__file__).resolve().parent
OV = HERE.parents[1] / "data/aihub_normalized/review/aihub_overrides.jsonl"
if OV.exists():
    OV.unlink()
files = sorted(HERE.glob("aihub_ov_batch*.py"), key=lambda p: int(re.search(r"(\d+)", p.stem).group(1)))
for p in files:
    runpy.run_path(str(p), run_name="__main__")
print(len(files), "개 배치 ->", OV)
```

**핵심 설명**

- 손 보정 파일을 지우고 1차부터 차례로 다시 실행합니다. 묶음 하나를 실수로 두 번 실행했거나 중간 묶음을 고쳤을 때, 이 한 줄로 깨끗한 상태로 돌아갑니다.
- **번호를 숫자로 정렬합니다**(`int(re.search(...))`). 이름으로 정렬하면 `batch10` 이 `batch2` 보다 앞에 와서, "나중 줄 우선" 규칙 때문에 결과가 달라집니다. 작은 부분이지만 틀리면 찾기 어려운 버그입니다.
- **`runpy.run_path`** 는 파이썬 파일을 그 자리에서 실행합니다. 묶음 파일이 각자 실행 가능한 스크립트이므로 따로 불러오는 코드가 필요 없습니다.

## 4. 손 보정이 엉뚱한 곳을 고치지 않게

```python
        for old, new in o.get("stem_subs", []):
            if r["stem_md"].count(old) != 1:
                raise SystemExit(f"{r['source_ref']}: stem_subs '{old}' 가 {r['stem_md'].count(old)}곳 (1곳이어야 함)")
            r["stem_md"] = r["stem_md"].replace(old, new)
```

**핵심 설명**

- `stem_subs` 의 "바꿀 글자"는 지문에 **정확히 한 번** 있어야 합니다. 0번이면 원본이나 규칙이 바뀌어 보정이 더는 맞지 않는다는 뜻이고, 두 번 이상이면 어느 쪽을 바꿀지 모호합니다.
- 그럴 때는 **경고만 하고 넘어가지 않고, 스크립트 전체를 멈춥니다**(`SystemExit`). 손 보정 하나가 조용히 빠지면, 고쳤다고 믿은 문항이 틀린 채로 학생에게 나갑니다. 멈추면 사람이 바로 알아차리고 보정을 고칩니다.
- `solution_subs` 도 같은 방식으로, 바꿀 글자가 없으면 멈춥니다.

## 5. 깨진 해설 원본 살리기

4장에서 깨지거나 그림이 필요한 해설은 비우고, 원본을 `source_meta.solution_raw_broken` 에 보관했습니다(04-4). 원본을 조금만 고치면 쓸 수 있는 경우가 많았습니다.

```python
        if o.get("solution_from_raw"):
            raw = (r.get("source_meta") or {}).get("solution_raw_broken") or ""
            for old, new in o.get("solution_subs", []):
                if raw.count(old) < 1:
                    raise SystemExit(f"{r['source_ref']}: solution_subs '{old}' 없음")
                raw = raw.replace(old, new)
            r["solution_md"] = raw.strip()
```

**핵심 설명**

- `solution_from_raw: true` 와, 원본에서 깨진 부분만 고치는 `solution_subs` 를 함께 적습니다. 예를 들어 `$3$0` 을 `$30$` 으로 바꾸는 식입니다.
- 해설 전체를 새로 쓰는 것(`solution_md`)보다 원본을 살리는 것을 먼저 시도했습니다. 원본 해설은 교재 저자가 쓴 것이라 설명 흐름이 자연스럽고, 고칠 곳이 적으면 실수할 여지도 적습니다. 154문항을 이렇게 살렸습니다.
- 원본이 너무 깨졌거나 아예 없는 문항(550개)은 해설을 새로 썼습니다. 이때 묶음 파일 설명에 "계산 확인"이라고 적은 것처럼, 새로 쓴 해설의 결론이 정답과 같은지 반드시 확인했습니다.

이렇게 해서 A 세트의 **해설 없는 문항이 0개**가 되었습니다(21번 출력의 `해설 없음 남은 수: 0`).

## 6. 손 보정 파일은 공개 저장소에 올리지 않는다

```gitignore
# ── AI Hub 손 보정 배치 (문항 지문 조각·해설 글이 들어 있음, AI Hub 이용 조건상 공개 저장소에 올리지 않음) ──
#    결과는 data/aihub_normalized/review/aihub_overrides.jsonl(이미 제외)에 저장됨.
#    다시 만들기: python tools/review/aihub_ov_all.py && python scripts/21_aihub_fix.py
#    (aihub_ov_all.py 는 문항 내용이 없는 실행 도구라 올려도 됨)
tools/review/aihub_ov_batch*.py
tools/review/aihub_b_ov*.py
```

- 묶음 파일에는 문항 지문 조각과 해설 글이 들어 있습니다. AI Hub 원본을 다시 배포하는 것과 같으므로 공개 저장소(GitHub)에 올리지 않습니다(03-1).
- 대신 **내 PC 와 별도 백업**에 보관합니다. 이 파일들이 없어지면 830건의 판단을 다시 해야 합니다. 학교 클라우드 드라이브 같은 비공개 저장소에 주기적으로 복사해 두기를 권합니다.
- 문항 내용이 없는 실행 도구(`aihub_ov_all.py`)는 올려도 됩니다. 다른 선생님이 같은 방식으로 자기 보정 묶음을 만들 수 있게 하기 위해서입니다.

## 직접 해 보기

자기만의 손 보정 묶음을 하나 만들어 봅니다. 4장 결과에서 마음에 들지 않는 문항 하나를 골라, 지문의 한 부분을 고치는 묶음입니다.

```python
# tools/review/aihub_ov_batch90.py   (번호는 기존 것보다 크게)
r"""손 보정 90차 (날짜): 연습. 무엇을 왜 고쳤는지, 정답은 어떻게 확인했는지 적는다."""
import json
from pathlib import Path

OV = Path(__file__).resolve().parents[2] / "data/aihub_normalized/review/aihub_overrides.jsonl"
N = "점검 90차: 연습"
ROWS = [
    {"source_ref": "〈고칠 문항의 source_ref〉", "stem_subs": [[r"〈바꿀 글자〉", r"〈새 글자〉"]]},
]
with open(OV, "a", encoding="utf-8") as f:
    for r in ROWS:
        f.write(json.dumps({"note": N, **r}, ensure_ascii=False) + "\n")
```

```powershell
python tools\review\aihub_ov_batch90.py
python scripts\21_aihub_fix.py --out data\try\aihub_A_fixed.jsonl
```

일부러 지문에 없는 글자를 "바꿀 글자"로 적어 실행해 보세요. `stem_subs '…' 가 0곳 (1곳이어야 함)` 으로 멈추는 것을 확인할 수 있습니다. 연습 묶음을 실행하면 진짜 손 보정 파일 끝에 줄이 더해집니다. 연습이 끝나면 **연습 묶음 파일을 지운 뒤 `aihub_ov_all.py` 를 실행해** 손 보정 파일을 원래대로 되돌립니다.

```powershell
Remove-Item tools\review\aihub_ov_batch90.py
python tools\review\aihub_ov_all.py
```
