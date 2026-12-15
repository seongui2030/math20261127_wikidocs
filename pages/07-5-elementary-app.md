글자 문항(A)을 정리했으니, 이제 그림이 필요한 문항(B)을 처리하고 앱과 DB 에 연결합니다. 마지막으로 초등을 넣은 뒤에 생기는 **위험 하나**(퇴역 스크립트)를 막습니다.

## 이 장에서 배울 것

- 그림 문항 스크립트(22번)에 같은 `--strict` 붙이기
- "보기 상자 없는 객관식"을 초등에서는 살리는 이유
- 앱의 로컬 문항 목록과 영역 카드에 초등 연결하기
- DB 반영 순서, 그리고 퇴역 스크립트를 학년 범위로 좁히기

## 1단계: 그림 문항에도 같은 점검

`scripts/22_aihub_b_figures.py` 는 B 등급 문항마다 원천 이미지(TS_/VS_ zip 안의 PNG)에서 `문항(이미지)` 상자 좌표만큼 그림을 잘라 붙입니다(05장). 21번과 같은 방법으로 경로 인자와 `--strict` 를 더하고, 규칙 함수에서 21번의 점검을 그대로 불러 씁니다.

```python
def apply_rules(r: dict, o: dict, cnt: Counter, strict: bool = False) -> str | None:
    """21_aihub_fix.py 와 같은 순서로 규칙을 적용. 빼야 하면 사유를 돌려준다.
    strict(초등): 21 --strict 와 같은 원본 번호 제거·R7 기호 정답·S1~S4 점검까지."""
    ...
    if strict:
        if "stem_md" not in o:
            ns = fix21.STRICT_STEM_NO.sub("", r["stem_md"], count=1)
            if ns != r["stem_md"]:
                r["stem_md"] = ns
                cnt["R6b_stem_number"] += 1
        if "stem_md" not in o:
            cnt["R1b_leftover_number"] += fix21.rule_leftover_number(r)
        cnt["R7_symbol_answer"] += fix21.rule_symbol_answer(r)
        return fix21.strict_check(r)
    return None
```

**핵심 설명**: 점검 코드를 22번에 복사하지 않고 21번 모듈(`fix21`)의 함수를 부릅니다. 점검을 고칠 때 한 곳만 고치면 A·B 모두에 적용됩니다. 22번은 이미 파일 맨 위에서 `importlib` 로 21번을 `fix21` 이라는 이름으로 불러 두고 있었습니다.

### 초등에서는 살린 문항: 보기 상자 없는 객관식

중·고등 때 22번은 "객관식인데 보기 상자가 없는" 문항(`mc_without_choices`)을 건너뛰었습니다. 그런데 초등에서는 이것이 그림 문항의 절반(1,749개)이었습니다. 표본을 열어 보니 대부분 이런 문항이었습니다.

```
Q: 직육면체를 보고 알맞은 말을 선택하세요. 꼭짓점 ㄷ에서 만나는 면들에 삼각자를 대어 보면,
   꼭짓점 ㄷ을 중심으로 모두 (직각입니다, 평행합니다).
A: 직각입니다
```

보기가 지문 괄호나 그림 안에 있어서, 정답을 그대로 쓰는 주관식으로 풀면 됩니다. 그래서 `--strict` 일 때만 이 건너뛰기를 끄고, 대신 S1~S9 점검을 받게 했습니다.

```python
        if not why:
            # 초등(--strict)은 '보기 상자 없는 객관식'(정답이 ㉠·낱말인 고르기 문항)을 주관식으로 살린다. 대신 S1~S4 점검을 받음
            skip = {k: v for k, v in SKIP_FLAGS.items() if not (a.strict and k == "mc_without_choices")}
            why = next((skip[f] for f in m.get("flags", []) if f in skip), None)
```

실행 결과는 다음과 같습니다.

```powershell
python scripts\22_aihub_b_figures.py --strict --units all --src data\aihub_elementary\aihub_B.jsonl --out data\aihub_elementary\elementary_B_sel.jsonl --ov data\aihub_elementary\review\elementary_b_overrides.jsonl
```

```
남김 1810 / 뺌 1639 -> data\aihub_elementary\elementary_B_sel.jsonl
```

`--units all` 은 단원 제한 없이 모두 처리하라는 뜻입니다(중·고등 때는 그림이 필요한 단원만 골랐습니다). 그림은 1,985장이 `data/aihub_normalized/figures/e3_…png` 같은 이름으로 저장됩니다. 파일 이름이 학년 코드(`e3`)로 시작해 중·고등 그림(`m1_…`)과 섞이지 않습니다.

잘린 그림은 반드시 몇 장 열어 봅니다. 원천 이미지 아래쪽에는 **정답과 해설이 함께 찍혀 있어서**, 좌표가 틀리면 정답이 그림에 보일 수 있기 때문입니다. 22번은 `문항(이미지)` 상자만 자르고, 상자가 `정답(이미지)` 쪽이면 그 문항을 뺍니다.

## 2단계: 앱이 초등 파일을 읽게 하기

앱은 DB 가 없을 때(로컬 시험, 11장) 정해진 파일 목록을 읽습니다. 여기에 초등 두 파일을 더했습니다.

```python
    elem = root / "data" / "aihub_elementary"            # 초등 3~6학년 (21·22 --strict 결과)
    return ",".join(str(p) for p in [a, aihub / "aihub_B_sel.jsonl",
                                     elem / "elementary_A_fixed.jsonl", elem / "elementary_B_sel.jsonl",
                                     *(root / "data" / "ebsi" / "load" / f"ebsi_h{g}.jsonl" for g in (1, 2, 3))]
                    if p == a or p.exists())
```

`app/data_source.py` 의 `default_local` 함수 끝부분입니다(함수 전체는 02-3).

**핵심 설명**: `p.exists()` 조건 덕분에 초등 파일이 없는 PC 에서도 앱이 그대로 뜹니다. 이 목록은 오류 신고 조회 도구(13장)도 함께 쓰므로, 한 곳에 더하면 두 곳에 모두 반영됩니다.

영역 카드 아이콘도 더했습니다(`app/main.py`).

```python
AREA_ICON = {"common": "\U0001F4D8", "math1": "\U0001F4D7", "math2": "\U0001F4D9", "stats": "\U0001F3B2", "middle": "\U0001F9E9",
             "e3": "\U0001F331", "e4": "\U0001F33F", "e5": "\U0001F333", "e6": "\U0001F34E"}
```

영역 카드와 단원 카드를 만드는 코드는 YAML(07-2)을 읽어 자동으로 만들기 때문에 더 고칠 것이 없었습니다. 실제 앱 코드를 학생 계정 조건으로 불러와 확인한 결과입니다.

```
영역 버튼: ['common', 'math1', 'math2', 'stats', 'middle', 'e3', 'e4', 'e5', 'e6']
e3 보이는 단원 11
e4 보이는 단원 12
e5 보이는 단원 12
e6 보이는 단원 12
```

3학년이 11개인 것은 "분수 (2학기)"(E10) 단원에 남은 문항이 5개(하 3·중 2, 12-15 파일 기준)뿐이어서입니다. 단원 카드는 문항이 10개 이상일 때만 보입니다(08장 `min_pool`).

## 3단계: DB 반영 순서

DB 와 Storage 에 쓰는 일은 순서가 중요합니다. 문항(`questions`)의 `unit_id` 는 단원 표(`units`)를 가리키는 외래 키라서, **단원이 먼저 있어야** 문항이 들어갑니다.

| 순서 | 할 일 | 도구 |
|---|---|---|
| 1 | `db/002_seed_units.sql` 실행 (제약 변경 + 단원 125개) | Supabase SQL Editor |
| 2 | 그림 1,985장을 `figures` 버킷의 `aihub/b/` 에 업로드 | Supabase Storage |
| 3 | 글자 문항 적재 | `06_load_supabase.py` |
| 4 | 그림 문항 적재 | `06_load_supabase.py` |
| 5 | 코드 커밋, 배포, Space 재시작 | `deploy_hf.ps1` |

```powershell
python scripts\06_load_supabase.py --file data\aihub_elementary\elementary_A_fixed.jsonl --dry-run
python scripts\06_load_supabase.py --file data\aihub_elementary\elementary_A_fixed.jsonl
python scripts\06_load_supabase.py --file data\aihub_elementary\elementary_B_sel.jsonl --dry-run
python scripts\06_load_supabase.py --file data\aihub_elementary\elementary_B_sel.jsonl
```

`--dry-run` 은 네트워크를 쓰지 않고 파일만 검사합니다. 학년·난이도 분포가 예상과 맞는지 먼저 확인합니다.

```
읽음: 적재 대상 1571개 / 제외 0개 / 파일 안 중복 0개
  출처: ['aihub']  학년: {'e3': 360, 'e4': 315, 'e5': 346, 'e6': 550}  난이도: {'low': 1362, 'mid': 196, 'high': 13}
```

업로드할 그림이 헷갈리지 않도록, 실제로 쓰는 그림만 따로 모아 두었습니다. 점검을 강화하기 전에 잘라 둔 그림(나중에 빠진 문항의 그림)까지 올릴 필요는 없기 때문입니다.

```python
names = {p.split("/")[-1] for l in open("data/aihub_elementary/elementary_B_sel.jsonl", encoding="utf-8")
         for p in json.loads(l)["figure_paths"]}
for n in names:
    shutil.copy2(src / n, dst / n)          # data/aihub_elementary/figures_upload/aihub/b/
```

## 4단계: 숨은 위험 막기 — 퇴역 스크립트

`scripts/07_retire_missing.py` 는 "적재 파일에 더 이상 없는 AI Hub 문항"을 DB 에서 `retired` 로 바꿉니다(12장). 문제는 이 스크립트가 **학년을 가리지 않았다는 것**입니다. 초등 문항을 DB 에 넣은 뒤, 예전 습관대로 중·고등 A·B 두 파일만 주고 실행하면 이렇게 됩니다.

```
DB 의 aihub 문항 = 중·고등 6,467 + 초등 3,381
주어진 파일    = 중·고등 6,467
→ 파일에 없는 초등 3,381문항이 모두 퇴역!
```

그래서 퇴역 대상을 **주어진 파일에 들어 있는 학년**으로 좁혔습니다.

```python
def retire_targets(db_rows: list[dict], keep_refs: set[str], keep_grades: set[str]) -> list[str]:
    """DB 문항 중 퇴역시킬 source_ref: 주어진 파일의 학년(grade_code)에 속하면서 파일에는 없는 것."""
    return sorted(r["source_ref"] for r in db_rows
                  if r.get("grade_code") in keep_grades and r["source_ref"] not in keep_refs)
```

DB 에서 문항을 읽을 때 `grade_code` 도 함께 가져오고(`select=source_ref,grade_code`), 파일을 읽을 때 학년 집합을 모읍니다. 이제 A·B 파일(m1~h1)만 주면 초등(e3~e6)은 아예 대상이 아닙니다. 미리보기 출력에도 이 사실이 보이게 했습니다(초등 적재 뒤 예상 출력).

```
파일 학년 ['h1', 'm1', 'm2', 'm3'] | DB 의 aihub draft/review 9848개 중 이 학년 6467개,
새 파일 6467개 -> 퇴역 대상 0개 (다른 학년 3381개는 건드리지 않음)
```

**핵심 설명**: 판단 부분을 DB 와 상관없는 순수 함수 `retire_targets` 로 떼어 낸 덕분에, DB 없이 테스트할 수 있습니다.

```python
def test_only_grades_in_files(self):
    db = [{"source_ref": "m-1", "grade_code": "m1"}, {"source_ref": "m-2", "grade_code": "m1"},
          {"source_ref": "e-1", "grade_code": "e3"}, {"source_ref": "h-1", "grade_code": "h1"}]
    keep_refs, keep_grades = {"m-1", "h-1"}, {"m1", "h1"}
    self.assertEqual(R07.retire_targets(db, keep_refs, keep_grades), ["m-2"])     # e-1 은 안전
```

새 데이터를 더할 때는 "새 기능이 동작하는가"만큼 **"기존 도구가 새 데이터를 망가뜨리지 않는가"** 를 살펴야 합니다. 이 위험은 코드를 읽다가 찾았고, 실제로 사고가 나기 전에 막았습니다.

## 직접 해 보기

1. 로컬에서 앱을 띄우고(`python -m app.main`, 11장) 초등 영역 카드가 보이는지 확인합니다.
2. 초등 3학년 → 아무 단원 → 하 단계를 골라 몇 문제를 풀어 봅니다. 그림 문항의 그림이 보이는지 확인합니다.
3. `07_retire_missing.py` 를 A·B 파일만 주고 **미리보기로**(`--apply` 없이) 실행해, "다른 학년 … 건드리지 않음"이 출력되는지 확인합니다.
