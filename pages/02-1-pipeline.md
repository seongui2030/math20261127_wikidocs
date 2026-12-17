데이터 파이프라인은 **AI Hub 의 zip 파일을 앱이 쓸 수 있는 문항으로 바꾸는 스크립트 묶음**입니다. 각 스크립트는 파일 하나를 읽어 새 파일 하나를 만듭니다. 이 쪽에서는 단계마다 무엇이 들어가고 무엇이 나오는지, 실제 숫자와 함께 따라갑니다. 단계별 코드는 3~7장과 12장에서 자세히 봅니다.

## 이 장에서 배울 것

- 번호가 붙은 스크립트(04 → 21 → 22 → 06 → 07)의 순서
- 각 단계의 입력·출력 파일과 실제 문항 수
- A·B·C 세 등급으로 나누는 이유
- 원본은 고치지 않고 새 파일을 만드는 원칙
- 같은 파일을 다시 올려도 안전한 적재

## 한 장으로 보는 흐름 (중·고등 기준)

```
AI Hub 라벨 zip (TL_*.zip, VL_*.zip)                       ← 3장
   │ 04_normalize_aihub.py   정규화·등급 매기기              ← 4장
   ▼
aihub_A.jsonl 5,674   aihub_B.jsonl 3,967   aihub_C.jsonl 587
   │ 21_aihub_fix.py          │ 22_aihub_b_figures.py      (C 는 쓰지 않음)
   │ 규칙 보정 + 손 보정        │ 그림 문항 고르기·자르기     ← 5장
   ▼                          ▼
aihub_A_fixed.jsonl 5,555   aihub_B_sel.jsonl 912 + figures/*.png
   │ 06_load_supabase.py   DB questions 표에 넣기          ← 12-2
   │ 07_retire_missing.py  파일에서 빠진 문항은 퇴역
   ▼
Supabase questions 표 ──▶ 앱
```

초등은 같은 흐름에 `23_elementary_units.py`(단원 만들기)와 엄격 점검(`--strict`)이 더해집니다(7장). EBSi 는 PDF 에서 출발하는 별도 흐름(10~17번)을 거쳐 같은 06 으로 들어갑니다(14장).

## 1단계: 04 정규화 — 꺼내서 고치기

04 스크립트의 맨 위 설명이 이 단계의 설계서입니다.

```python
"""AI Hub 수학 라벨링 zip(TL_*, VL_*) -> 정제된 문항 JSONL.

ETL(Extract, Transform, Load: 꺼내서 -> 고쳐서 -> DB에 넣는 과정) 중 앞의 두 단계(Extract, Transform)입니다.
Supabase 적재(Load)는 다음 단계에서 이 JSONL 을 읽어 처리합니다.
...
입력  : --root 아래의 TL_*.zip, VL_*.zip (압축을 풀지 않고 zip 안의 JSON 을 바로 읽습니다)
출력  : --out 폴더
    aihub_A.jsonl     텍스트로 완비된 문항 (표는 표 형식 글자로 바꿔 포함)         <- 바로 쓸 수 있는 풀
    aihub_B.jsonl     그림이 필요한 문항 (원천 이미지에서 잘라 쓸 때까지 보류)
    aihub_C.jsonl     검수가 필요한 문항 (글자 깨짐, 정답·선택지 누락 등; 이유가 reasons 에 있음)
    normalize_report.txt   무엇을 얼마나 고쳤는지 / 등급 / 이유별 개수
    coverage_after.csv     단원 x 난이도별 문항 수 (A, A+B)
...
안 고치는 것: 수식 속 글자 깨짐($..$0, f(2) 등) - 억지로 복구하지 않고 C(문항 쪽) 또는 해설 재생성(해설 쪽)으로 보냅니다.
"""
```

실행하면 보고서가 나옵니다. 실제 보고서의 앞부분입니다.

```
AI Hub 정제 결과  (읽은 JSON 10228개, 중복 source_ref 0개 제외, 출력 10228개)
등급: A 5674 | B 3967 | C 587
  - A+B(사용 가능 후보) 9641개 / 바로 쓸 수 있는 A 5674개
C 가 된 이유(한 문항에 이유가 여러 개일 수 있음):
  - choices_incomplete: 336
  - answer_unparsed: 149
  - broken_math_in_stem_or_choice:glued_digit: 96
  ...
표 변환: 찾은 표 551개 -> 마크다운 표 485, div 격자 0, 병합 칸이라 HTML 표 66, 실패 0
단원 매핑: 2022 기준 10228개, 2015 코드로 보충 0개, 매핑 실패 0개, 신뢰도 낮음(검토 필요) 292개
```

**핵심 설명: 왜 A·B·C 로 나누는가**

- **A** 는 글자만으로 완전한 문항입니다. 바로 쓸 수 있습니다.
- **B** 는 문제는 멀쩡하지만 그림이 있어야 풀 수 있는 문항입니다. 그림을 잘라 붙이는 일(22번)이 끝날 때까지 보류합니다.
- **C** 는 정답을 읽을 수 없거나 보기가 모자라는 등 깨진 문항입니다. 쓰지 않습니다.

이렇게 나누면 **일을 순서대로 할 수 있습니다.** A 만으로 먼저 앱을 띄우고, 나중에 B 를 더하는 식입니다. 실제로 이 앱도 A 로 시작해 며칠 뒤 B 912개를 추가했습니다.

"안 고치는 것"을 설명에 적어 둔 점도 중요합니다. 깨진 수식을 추측으로 복구하면 **틀린 문제가 정상처럼 보입니다.** 학생이 맞게 풀어도 오답이 되는 문제는, 문제가 없는 것보다 나쁩니다. 그래서 확실히 고칠 수 있는 것만 고치고, 나머지는 C 로 보냅니다.

## 2단계: 21·22 보정 — 원본은 그대로, 결과는 새 파일

21 스크립트의 설명입니다.

```python
r"""AI Hub 정제 결과(aihub_A.jsonl)에 점검 보정을 적용해 DB 갱신용 파일을 만든다. (비용·외부 쓰기 없음)

    python scripts\21_aihub_fix.py            # -> data/aihub_normalized/aihub_A_fixed.jsonl + 요약
    python scripts\21_aihub_fix.py --list sub  # 규칙으로 고친 소문항 번호 목록 보기

입력
    data/aihub_normalized/aihub_A.jsonl                    04 정제 결과 (그대로 두고 읽기만 함)
    data/aihub_normalized/review/aihub_overrides.jsonl     문항별 손 보정 (나중 줄 우선, 필드별 덮어쓰기)
...
규칙 (보정 전·후를 source_meta.fix 에 남김)
    R1 지문 끝 소문항 번호: ...
    R2 주관식 정답 앞 소문항 번호 / R3 지문 속 (1)~(5) 보기형 주관식 -> 객관식 / R4 소문항 답 묶음 제외
    R5 보기의 $ 짝·표 조각 찌꺼기 / R6 지문 맨 앞 원본 문항 번호('03 다음 …')
출력
    data/aihub_normalized/aihub_A_fixed.jsonl   exclude 된 문항은 빠짐 -> 07 로 퇴역 처리
DB 반영 (사용자가 직접)
    python scripts\06_load_supabase.py --file data\aihub_normalized\aihub_A_fixed.jsonl --refresh --with-solution --dry-run
    python scripts\07_retire_missing.py --file data\aihub_normalized\aihub_A_fixed.jsonl          (미리보기 후 --apply)
"""
```

**핵심 설명**

- **입력 파일을 "그대로 두고 읽기만" 합니다.** 결과는 `_fixed` 라는 새 파일로 씁니다. 보정 규칙이 잘못되었으면 규칙을 고치고 다시 실행하면 됩니다. 원본을 덮어썼다면 04부터 다시 해야 합니다.
- **두 종류의 보정이 있습니다.** 많은 문항에 같은 모양으로 나타나는 결함은 **규칙**(R1~R6)으로 고칩니다. 한두 문항에만 있는 결함은 **손 보정 파일**(`aihub_overrides.jsonl`)로 고칩니다(5-2).
- **고친 기록을 문항 안에 남깁니다.** 보정 전·후를 `source_meta.fix` 에 넣어, 나중에 "이 문항은 왜 원본과 다르지?"라는 질문에 답할 수 있게 했습니다.
- **DB 반영은 사람이 합니다.** 설명 끝에 다음에 실행할 명령까지 적어 두되, 실행은 교사가 직접 합니다(01-4 의 작업 규칙). 명령에 `--dry-run`(시험 실행)이 먼저 나오는 것도 같은 이유입니다.

A 5,674개가 5,555개로 줄어든 것은 손 보정에서 "이 문항은 빼자"(`exclude`)로 판정한 문항이 빠졌기 때문입니다. 빠진 문항은 다음 단계의 07 이 DB 에서 퇴역시킵니다.

## 3단계: 06 적재 — 여러 번 실행해도 안전하게

```python
"""정제된 문항 JSONL -> Supabase `questions` 테이블 적재 (Load 단계).
...
같은 파일을 다시 올려도 안전합니다.
    기본(insert-only)  : 이미 있는 문항(source+source_ref 가 같은 것)은 건드리지 않고 새 문항만 추가합니다.
    --refresh          : 이미 있는 문항의 '내용'(문제·선택지·정답·단원 등)만 갱신합니다.
                         검수 결과(verified, status, rights_status, solution_md, intent, figure_path)는 절대 덮어쓰지 않습니다.
    --refresh --with-solution : 위 내용 + 해설(solution_md)도 갱신 (EBSi 해설 원본 대조 수정 반영용).
"""
```

**핵심 설명**

- **문항의 이름표는 `source` + `source_ref` 입니다.** 예를 들어 `aihub` + `S3_초등_3_012048` 입니다. DB 가 붙이는 번호(uuid)와 달리 원본에서 오므로, 파일을 다시 만들어도 바뀌지 않습니다. 그래서 "이미 있는 문항인가"를 이 둘로 판단합니다.
- **기본은 새 문항만 추가합니다.** 실수로 같은 명령을 두 번 실행해도 문항이 두 배가 되지 않습니다.
- **`--refresh` 를 써도 사람이 한 판단은 지킵니다.** 교사가 검수해 `published` 로 바꾼 상태나 이용 권리 확인(`rights_status`)은 파일에 없는 정보입니다. 파일로 덮어쓰면 교사의 작업이 사라집니다. 그래서 갱신할 열과 지킬 열을 나눴습니다.
- 07장 끝의 신고 사례(07-6)에서 지문 5개를 고친 뒤 `--refresh --with-solution` 으로 반영한 것이 이 기능을 쓴 예입니다.

## 4단계: 07 퇴역 — 지우지 않고 숨기기

```python
"""새 aihub_A.jsonl 에 더 이상 없는 aihub 문항(등급이 A -> B/C 로 바뀐 것)을 DB 에서 status='retired' 로 바꿉니다.
삭제하지 않고 '퇴역' 표시만 하므로 풀이 기록은 그대로 남고, 학생·교사 화면에는 나오지 않습니다 (화면은 draft/published 만 읽음).
...
B 그림 문항(aihub_B_sel.jsonl)을 DB 에 넣은 뒤에는 반드시 두 파일을 함께 준다 (안 그러면 B 문항이 모두 퇴역됨):
    python scripts\\07_retire_missing.py --file data\\aihub_normalized\\aihub_A_fixed.jsonl,data\\aihub_normalized\\aihub_B_sel.jsonl
초등(aihub_elementary)을 넣은 뒤에도 안전하도록, 퇴역 대상은 '주어진 파일에 들어 있는 학년'의 문항으로만 좁힌다.
    예: A·B 두 파일(중1~고1)만 주면 초등(e3~e6) 문항은 건드리지 않는다. 초등을 정리하려면 초등 파일을 함께 준다.
환경변수: SUPABASE_URL, SUPABASE_SERVICE_KEY  (06_load_supabase.py 와 같음)
"""
```

**핵심 설명**

- **지우지 않는 이유**: 학생의 풀이 기록(`answer_log`)이 문항 번호를 가리킵니다. 문항을 지우면 "지난주에 푼 문제"를 보여 줄 수 없습니다.
- **"파일에 없으면 퇴역"은 강력한 규칙이라 위험합니다.** 처음에는 A 파일 하나만 주면 됐습니다. 그런데 B 를 추가한 뒤 A 파일만 주면, 파일에 없는 B 912개가 전부 퇴역됩니다. 초등을 추가한 뒤에는 중·고등 파일만 주면 초등 3,381개가 퇴역될 수 있었습니다. 그래서 설명에 경고를 적고, 코드에서도 **주어진 파일의 학년 범위로만** 퇴역하게 고쳤습니다(7-5, 15-5).
- 07 도 기본은 **미리보기**이고, `--apply` 를 붙여야 실제로 바꿉니다. 미리보기에서 "퇴역 대상 0개"처럼 예상한 숫자가 나오는지 확인한 뒤 적용합니다.

## 파이프라인의 원칙 정리

| 원칙 | 어디서 보이는가 |
|---|---|
| 원본은 읽기만, 결과는 새 파일 | 04 는 zip 을 풀지 않고 읽음, 21 은 `_fixed` 를 새로 씀 |
| 확실하지 않으면 고치지 말고 빼기 | 04 의 C 등급, 21 의 `exclude` |
| 고친 기록을 데이터에 남기기 | `source_meta.flags`, `source_meta.fix` |
| 여러 번 실행해도 결과가 같게 | 06 의 insert-only, 07 의 미리보기 |
| 외부(DB) 변경은 마지막에, 사람이 | 06·07 의 `--dry-run`, `--apply` |

## 직접 해 보기

3장에서 데이터를 받기 전이라도, 저장소에 있는 스크립트의 사용법은 볼 수 있습니다. 각 스크립트는 `--help` 로 인자 목록을 보여 줍니다.

```powershell
cd D:\math20261127
python scripts\04_normalize_aihub.py --help
python scripts\21_aihub_fix.py --help
python scripts\06_load_supabase.py --help
```

데이터를 만든 뒤에는 단계마다 줄 수를 세어 위 흐름도의 숫자와 비교해 봅니다.

```powershell
Get-ChildItem data\aihub_normalized\*.jsonl | ForEach-Object { "{0,-28} {1,6}" -f $_.Name, (Get-Content $_ | Measure-Object -Line).Lines }
```
