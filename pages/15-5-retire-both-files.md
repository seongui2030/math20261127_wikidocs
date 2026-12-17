15-1~15-4 는 실제로 일어난 고장이었습니다. 마지막 사례는 다릅니다. **일어나기 전에 막은 함정** 입니다. 명령 한 줄을 잘못 주면 학생 화면에서 문항 수백 개가 한 번에 사라질 수 있었고, 새 데이터를 넣을 때마다 그 함정이 새로 생겼습니다. 두 번(12-03, 12-09) 미리 막은 과정을 따라갑니다.

## 이 장에서 배울 것

- `07` 은 '주어진 파일에 **없는**' AI Hub 문항을 퇴역시킨다
- A 파일만 주면 B 그림 문항 912개가 모두 퇴역 대상이 된다
- 새 데이터를 넣을 때마다 "이 명령이 무엇을 '없다' 고 볼까" 를 다시 묻기
- 네트워크 없이 퇴역 대상을 흉내 내 숫자로 확인하기
- 미리보기(기본) → 숫자 확인 → `--apply`, 그리고 되돌리기가 어려운 까닭

## 다룰 소스코드

앱 저장소(`math20261127`) 기준 경로입니다. `07` 의 사용법과 '지우지 않고 퇴역' 하는 까닭은 12-2 의 4절에 있으므로, 여기서는 **'없다' 를 고르는 설계가 어디서 위험해지는가** 만 봅니다.

- `scripts/07_retire_missing.py` 의 `retire_targets`, `main` — 쉼표로 여러 파일, 학년 범위
- `tests/test_elementary.py` 의 `RetireScopeTest` — 학년 범위 테스트
- `scripts/06_load_supabase.py` 의 `CONTENT_COLS` — 되돌리기가 어려운 까닭

## 1. '없는 것' 을 고르는 명령

`07` 이 하는 일은 한 문장입니다. **DB 에는 있는데 새 파일에는 없는 AI Hub 문항을 `retired` 로 바꾼다.** 보정 과정에서 등급이 내려가 A 파일에서 빠진 문항이 학생에게 계속 나오지 않게 하려는 것입니다.

```python
# scripts/07_retire_missing.py (main 의 일부)
        q = f"{base}?select=source_ref,grade_code&source=eq.aihub&status=in.(draft,review)&order=source_ref"
...
    gone = retire_targets(db, keep, grades)
```

'있는 것' 을 고르는 명령(06 적재)은 실수해도 피해가 파일 안에 머뭅니다. '**없는 것**' 을 고르는 명령은 다릅니다. 파일에 무엇이 빠졌는지에 따라 피해가 **파일 밖** 으로 번집니다. 명령에 준 파일이 '세상의 전부' 라고 믿고 나머지를 지우기 때문입니다.

처음 `07` 을 만들 때는 AI Hub 문항 파일이 `aihub_A.jsonl` 하나뿐이었으므로, 이 믿음이 맞았습니다.

```python
# scripts/07_retire_missing.py (12-03 전)
    ap.add_argument("--file", type=Path, required=True)
...
    keep = {json.loads(l)["source_ref"] for l in a.file.open(encoding="utf-8") if l.strip()}
```

## 2. 첫 번째 함정: B 를 넣은 날(12-03)

12-03 에 그림이 필요한 AI Hub B 문항 912개를 `aihub_B_sel.jsonl` 로 따로 만들어 DB 에 넣기로 했습니다(05-3, 22번). 얇아서 닫혀 있던 단원 카드를 살리기 위해서입니다. 이 순간 '파일 하나가 세상의 전부' 라는 전제가 깨졌습니다.

| 그날 이후 | DB 의 AI Hub 문항 | `07 --file aihub_A_fixed.jsonl` 이 '없다' 고 볼 것 |
|---|---|---|
| A 만 있던 때 | A | A 에서 빠진 문항(의도한 것) |
| B 를 넣은 뒤 | A + **B 912** | A 에서 빠진 문항 + **B 912개 전부** |

예전처럼 A 파일 하나로 `07 --apply` 를 하면, 막 살린 B 문항이 모두 퇴역합니다. 그 단원 카드들은 다시 닫힙니다. B 를 넣는 같은 커밋(`aac824e`)에서 `07` 을 고쳤습니다.

```diff
# scripts/07_retire_missing.py (aac824e)
+B 그림 문항(aihub_B_sel.jsonl)을 DB 에 넣은 뒤에는 반드시 두 파일을 함께 준다 (안 그러면 B 문항이 모두 퇴역됨):
+    python scripts\\07_retire_missing.py --file data\\aihub_normalized\\aihub_A_fixed.jsonl,data\\aihub_normalized\\aihub_B_sel.jsonl
...
-    ap.add_argument("--file", type=Path, required=True)
+    ap.add_argument("--file", required=True,
+                    help="적재 파일. 여러 개면 쉼표로 (예: aihub_A_fixed.jsonl,aihub_B_sel.jsonl) — "
+                         "DB 에 있는 AI Hub 문항 파일을 모두 주지 않으면 빠진 파일의 문항이 퇴역됨")
...
-    keep = {json.loads(l)["source_ref"] for l in a.file.open(encoding="utf-8") if l.strip()}
+    keep = set()
+    for one in [s.strip() for s in a.file.split(",") if s.strip()]:
+        keep |= {json.loads(l)["source_ref"] for l in Path(one).open(encoding="utf-8") if l.strip()}
```

- 파일을 쉼표로 여러 개 받아 '있는 것' 을 합칩니다.
- 파일 맨 위 설명과 `--help` 에 **"모두 주지 않으면 빠진 파일의 문항이 퇴역됨"** 을 적었습니다.
- 그리고 이 규칙을 AI 코딩 도구의 메모리에도 남겼습니다. 다음에 07 을 안내할 때 두 파일을 함께 쓰도록 하기 위해서입니다.

## 3. 두 번째 함정: 초등을 넣은 날(12-09)

12-09 에 초등 3~6학년 문항(초등 A·B, 3,381개)을 더했습니다(07장). 이번에도 같은 질문을 했습니다. **"이제 07 은 무엇을 '없다' 고 볼까?"**

중·고등 A·B 두 파일만 주면, 초등 문항 3,381개가 모두 '파일에 없음' 이 됩니다. 앞으로 중·고등 보정을 반영할 때마다 초등 파일 두 개를 빠짐없이 함께 줘야 하고, 하나라도 잊으면 초등이 통째로 퇴역합니다. 파일이 늘수록 사람이 기억할 것이 늘어나는 설계입니다.

그래서 이번에는 기억에 맡기지 않고 **범위를 좁혔습니다.** 주어진 파일에 들어 있는 **학년** 의 문항만 퇴역 대상으로 봅니다(`9284be9`).

```python
# scripts/07_retire_missing.py (9284be9)
def retire_targets(db_rows: list[dict], keep_refs: set[str], keep_grades: set[str]) -> list[str]:
    """DB 문항 중 퇴역시킬 source_ref: 주어진 파일의 학년(grade_code)에 속하면서 파일에는 없는 것."""
    return sorted(r["source_ref"] for r in db_rows
                  if r.get("grade_code") in keep_grades and r["source_ref"] not in keep_refs)
```

```python
# main 에서: 파일을 읽으며 학년도 모은다
    keep, grades = set(), set()
    for one in [s.strip() for s in a.file.split(",") if s.strip()]:
        for line in Path(one).open(encoding="utf-8"):
            if line.strip():
                r = json.loads(line)
                keep.add(r["source_ref"])
                grades.add(r.get("grade_code"))
```

미리보기 출력에도 범위를 보이게 했습니다.

```python
    print(f"파일 학년 {sorted(g for g in grades if g)} | DB 의 aihub draft/review {len(db)}개 중 이 학년 {in_scope}개, "
          f"새 파일 {len(keep)}개 -> 퇴역 대상 {len(gone)}개 (다른 학년 {len(db) - in_scope}개는 건드리지 않음)")
```

`retire_targets` 를 DB 와 떼어 순수 함수로 꺼낸 것도 이때입니다. DB 없이 테스트할 수 있게 하기 위해서입니다.

```python
# tests/test_elementary.py
class RetireScopeTest(unittest.TestCase):
    """07: 주어진 파일에 있는 학년만 퇴역 대상 -> A·B 두 파일만 줘도 초등 문항은 퇴역되지 않음"""

    def test_only_grades_in_files(self):
        db = [{"source_ref": "m-1", "grade_code": "m1"}, {"source_ref": "m-2", "grade_code": "m1"},
              {"source_ref": "e-1", "grade_code": "e3"}, {"source_ref": "h-1", "grade_code": "h1"}]
        keep_refs, keep_grades = {"m-1", "h-1"}, {"m1", "h1"}
        self.assertEqual(R07.retire_targets(db, keep_refs, keep_grades), ["m-2"])

    def test_all_grades_when_elementary_file_given(self):
        db = [{"source_ref": "e-1", "grade_code": "e3"}, {"source_ref": "e-2", "grade_code": "e3"}]
        self.assertEqual(R07.retire_targets(db, {"e-1"}, {"e3"}), ["e-2"])
```

## 4. 숫자로 확인하기: 네트워크 없이 흉내 내기

`07` 은 DB 를 읽어야 하므로 그냥 시험해 볼 수 없습니다. 그래서 2026-12-14 에 **가짜 DB** 를 만들어 흉내 냈습니다. 로컬 적재 파일 네 개(중·고 A·B, 초등 A·B)를 합친 것을 'DB 에 있는 문항' 으로 보고, 저장소의 `retire_targets` 를 그대로 불러 여러 방식으로 적용했습니다(저장소 밖 스크립트, 읽기만).

```python
# retire_sim.py (저장소 밖, 핵심 부분)
spec = importlib.util.spec_from_file_location("r07", ROOT + "scripts/07_retire_missing.py")
r07 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r07)                       # main() 은 실행되지 않음(if __name__ == "__main__")
...
def show(title, db, names, old=False):
    refs, grades = keep_of(names)
    if old:                                   # 9284be9 전: 학년 범위 없이 '파일에 없는 것' 모두
        gone = sorted({r["source_ref"] for r in db} - refs)
    else:
        gone = r07.retire_targets(db, refs, grades)
```

```text
가짜 DB(A+B+초등A+초등B): 9848 {'e3': 725, 'e4': 787, 'e5': 829, 'e6': 1040, 'h1': 845, 'm1': 2174, 'm2': 2040, 'm3': 1408}
(1) A 만 (지금 코드)                                퇴역 대상   912  {'h1': 9, 'm1': 412, 'm2': 486, 'm3': 5}
(2) A,B (지금 코드)                                퇴역 대상     0  {}
(3) A,B (학년 범위 전 코드, 9284be9 이전)               퇴역 대상  3381  {'e3': 725, 'e4': 787, 'e5': 829, 'e6': 1040}
(4) A,B,초등A,초등B (지금 코드)                        퇴역 대상     0  {}
(5) 초등A 만 (지금 코드)                              퇴역 대상  1810  {'e3': 365, 'e4': 472, 'e5': 483, 'e6': 490}

가짜 DB(A원본+B): 6586
(6) 보정 뒤 A,B (지금 코드)                           퇴역 대상   119  {'h1': 18, 'm1': 87, 'm2': 9, 'm3': 5}
```

한 줄씩 읽어 봅니다.

- **①** 학년 범위가 있어도 A 만 주면 B 912개가 그대로 대상입니다. A 와 B 는 **같은 학년**(중1~고1)이기 때문입니다. 학년 범위는 첫 번째 함정을 막지 못합니다. 그래서 지금도 A·B 는 **함께** 줘야 합니다.
- **②** 두 파일을 함께 주면 0. 바뀐 것이 없으면 퇴역도 없습니다. 12-08 신고 처리 때의 미리보기도 "퇴역 0" 이었습니다(`PROJECT_STATUS.md`).
- **③** 학년 범위가 없던 코드였다면, 중·고 A·B 두 파일을 올바르게 줘도 초등 3,381개가 모두 대상이었습니다. 두 번째 함정의 크기입니다.
- **⑤** 초등도 같은 구조입니다. 초등 A 만 주면 초등 B 1,810개가 대상입니다.
- **⑥** 실제로 퇴역이 필요한 경우입니다. DB 에 원본 A 가 있을 때 보정본 A·B 를 주면 119개가 나옵니다. 15-3 에서 본 "예전에만 119" 와 같은 숫자입니다. 미리보기에서 **기대한 숫자와 같은지** 를 보면 됩니다.

정리하면 지금의 규칙은 이렇습니다.

| 막는 것 | 방법 | 사람이 지킬 것 |
|---|---|---|
| 같은 학년의 다른 파일(A↔B) | 쉼표로 함께 주기(`aac824e`) | **필요함**: 같은 학년의 파일을 모두 준다 |
| 다른 학년의 파일(중·고↔초등) | 학년 범위(`9284be9`) | 필요 없음 |
| 그래도 빠뜨렸을 때 | 미리보기가 기본, 숫자 확인 | 기대한 숫자와 다르면 멈춘다 |

## 5. 고친 곳을 되돌려 보기

저장소 밖 사본(`scripts/`·`app/`·`configs/`·`tests/test_elementary.py`)에서 `retire_targets` 의 학년 조건을 지워 `9284be9` 전처럼 만들었습니다.

```python
    return sorted(r["source_ref"] for r in db_rows
                  if r["source_ref"] not in keep_refs)
```

```text
FAIL: test_only_grades_in_files (tests.test_elementary.RetireScopeTest.test_only_grades_in_files)
AssertionError: Lists differ: ['e-1', 'm-2'] != ['m-2']
Ran 2 tests in 0.001s
FAILED (failures=1)
```

`e-1`(초등) 이 퇴역 대상에 끼어들었습니다. 4절 ③의 3,381개를 네 줄짜리 가짜 DB 로 줄인 모습입니다. 둘째 테스트는 통과합니다. 초등 파일만 주고 초등 문항만 있는 경우라 학년 조건이 있든 없든 결과가 같기 때문입니다. 원래대로 돌리면 2개 모두 통과합니다.

한편 첫 번째 함정(A 만 주기)을 지키는 테스트는 없습니다. 쉼표로 파일을 읽는 부분이 `main` 안에 있고, 더 근본적으로는 "어떤 파일을 줄지" 가 **사람의 선택** 이기 때문입니다. 코드가 대신 알 수 없는 것은 문서·`--help`·미리보기 숫자로 지킵니다.

## 6. 되돌리기가 어려운 까닭

만약 A 만 주고 `--apply` 를 했다면 어떻게 될까요? 12-2 의 직접 해 보기 4번이 물은 질문입니다.

첫 생각은 "두 파일로 06 을 다시 돌리면 되지 않을까" 입니다. 하지만 15-3 에서 본 대로, `06 --refresh` 는 내용 열만 보내고 **`status` 는 보내지 않습니다.**

```python
# scripts/06_load_supabase.py
CONTENT_COLS = ("source", "source_ref", "source_meta", "grade_code", "unit_id", "difficulty", "qtype", "stem_md",
                "choices", "figure_description", "answer", "accepted_answers")
```

기본 모드(insert-only)는 이미 있는 문항을 건드리지 않습니다. 그러니 **06 으로는 `retired` 가 풀리지 않습니다.** SQL 로 직접 되돌려야 하고, 그러려면 "잘못 퇴역한 문항이 무엇인지" 를 골라낼 수 있어야 합니다. 이 데이터에서는 B 문항의 `source_meta` 에 `tier = 'B'` 가 들어 있어 가능합니다(로컬 확인: 중·고 B 912개 모두 `B`, A 5,555개 모두 `A`).

```sql
-- 먼저 읽기만: 잘못 퇴역한 B 가 몇 개인지
select count(*) from questions
where source = 'aihub' and status = 'retired' and source_meta->>'tier' = 'B'
  and grade_code in ('m1','m2','m3','h1');
```

숫자가 기대(912)와 맞을 때만, 같은 조건으로 `update … set status = 'draft'` 를 실행하는 방식입니다. 다만 B 문항 중에 **원래 퇴역해야 했던 것** 이 섞여 있었다면 그것까지 살아납니다. 되돌리기는 언제나 원래 상태를 정확히 알 때만 깔끔합니다. 그래서 이 앱은 **되돌리기보다 미리보기** 에 무게를 둡니다. 이 SQL 은 이 쪽을 쓰며 설계만 해 본 것이고, 실제로 실행한 적은 없습니다.

### 이 쪽을 쓰며 본 것: `published` 는 보지 않는다

`07` 은 DB 에서 `status` 가 `draft`·`review` 인 문항만 읽습니다(1절의 `q`). 이 앱은 `STUDENT_POOL=draft` 로 운영하므로 AI Hub 문항이 모두 `draft` 라 문제가 없습니다(12-2 5절). 하지만 12-2 의 '권장 방법' 대로 단원별로 `published` 로 바꾼 문항은 파일에서 빠져도 `07` 이 퇴역시키지 않습니다. 검수까지 끝낸 문항을 자동으로 내리지 않는 보수적인 동작으로 볼 수도 있지만, 그런 운영으로 바꾼다면 기억해 둘 점입니다(코드는 바꾸지 않았습니다).

## 7. 돌아보기

| 때 | 바뀐 데이터 | 물은 질문 | 한 일 |
|---|---|---|---|
| 처음 | A 파일 하나 | — | `07 --file A` |
| 12-03 `aac824e` | B 912 추가 | A 만 주면 B 는? | 여러 파일, 설명·`--help` 경고, 메모리에 남김 |
| 12-09 `9284be9` | 초등 3,381 추가 | 중·고만 주면 초등은? | 학년 범위, 순수 함수 `retire_targets`, 테스트 2개, 미리보기에 범위 표시 |
| 12-14 | — | 지금 규칙으로 정말 안전한가? | 가짜 DB 로 ①~⑥ 흉내, 되돌리기 실험 |

두 번 모두 **사고가 난 뒤가 아니라 데이터를 넣는 그 커밋에서** 막았습니다. 새 출처를 넣는 일과 "기존 명령이 이 출처를 어떻게 볼까" 를 묻는 일을 한 묶음으로 했기 때문입니다.

## 핵심 설명

- **'없는 것' 을 고르는 명령은 위험하다.** 주어진 입력이 세상의 전부라고 믿기 때문입니다. 지우기·퇴역·동기화 명령이 모두 그렇습니다.
- **새 데이터를 넣을 때 옛 명령을 다시 본다.** "이 명령은 새 데이터를 '없다' 고 볼까?" 를 같은 커밋에서 묻습니다.
- **기억에 맡길 것과 코드로 막을 것을 나눈다.** 다른 학년은 코드(학년 범위)로 막았고, 같은 학년의 파일은 사람이 함께 줘야 합니다. 나눈 결과를 표로 적어 둡니다.
- **흉내 내서 숫자로 본다.** DB 없이도 순수 함수와 로컬 파일로 "이렇게 주면 몇 개가 사라지나" 를 미리 셀 수 있습니다.
- **외부에 쓰는 명령은 기본이 미리보기.** 기대한 숫자(예: 0, 119)를 먼저 적고, 미리보기 숫자가 다르면 멈춥니다.
- **되돌리기는 생각보다 어렵다.** 06 은 `status` 를 보내지 않으므로 퇴역은 06 으로 풀리지 않습니다. 그래서 미리보기가 더 중요합니다.

## 직접 해 보기

네트워크를 쓰지 않습니다. 저장소는 읽기만 합니다.

1. 아래를 `D:\연습\retire_sim.py` 로 저장하고 실행해 4절과 같은 숫자가 나오는지 보세요.

```python
"""07 의 퇴역 대상을 네트워크 없이 흉내 낸다 (저장소 밖, 읽기만)."""
import importlib.util
import json
import sys
from collections import Counter

sys.stdout.reconfigure(encoding="utf-8")
ROOT = "D:/math2026113-_pdf/math20261127/"
spec = importlib.util.spec_from_file_location("r07", ROOT + "scripts/07_retire_missing.py")
r07 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r07)

F = {"A": "data/aihub_normalized/aihub_A_fixed.jsonl",
     "B": "data/aihub_normalized/aihub_B_sel.jsonl",
     "eA": "data/aihub_elementary/elementary_A_fixed.jsonl",
     "eB": "data/aihub_elementary/elementary_B_sel.jsonl",
     "A원본": "data/aihub_normalized/aihub_A.jsonl"}


def rows(name):
    with open(ROOT + F[name], encoding="utf-8") as f:
        return [{"source_ref": r["source_ref"], "grade_code": r.get("grade_code")} for r in map(json.loads, f)]


def keep_of(names):
    refs, grades = set(), set()
    for n in names:
        for r in rows(n):
            refs.add(r["source_ref"])
            grades.add(r["grade_code"])
    return refs, grades


def show(title, db, names, old=False):
    refs, grades = keep_of(names)
    if old:
        gone = sorted({r["source_ref"] for r in db} - refs)
    else:
        gone = r07.retire_targets(db, refs, grades)
    g2 = {x["source_ref"]: x["grade_code"] for x in db}
    by = Counter(g2[g] for g in gone)
    print(f"{title:<44} 퇴역 대상 {len(gone):>5}  {dict(sorted(by.items()))}")


db = rows("A") + rows("B") + rows("eA") + rows("eB")
print("가짜 DB(A+B+초등A+초등B):", len(db), dict(sorted(Counter(r['grade_code'] for r in db).items())))
show("(1) A 만 (지금 코드)", db, ["A"])
show("(2) A,B (지금 코드)", db, ["A", "B"])
show("(3) A,B (학년 범위 전 코드, 9284be9 이전)", db, ["A", "B"], old=True)
show("(4) A,B,초등A,초등B (지금 코드)", db, ["A", "B", "eA", "eB"])
show("(5) 초등A 만 (지금 코드)", db, ["eA"])
db0 = rows("A원본") + rows("B")
print("\n가짜 DB(A원본+B):", len(db0))
show("(6) 보정 뒤 A,B (지금 코드)", db0, ["A", "B"])
```

```powershell
python D:\연습\retire_sim.py
```

2. `show("(7) …", db, ["B"])` 줄을 더해 B 파일만 주면 몇 개가 대상이 되는지 예측한 뒤 실행해 보세요.
3. (생각) 앞으로 고2 AI Hub 문항 파일을 새로 넣는다면, 07 을 쓸 때 어떤 파일들을 함께 줘야 할까요? 학년 범위 덕분에 줄어드는 것과 줄지 않는 것을 나눠 적어 보세요.

<details>
<summary>2·3번 답</summary>

2번: 5,555개입니다. ①과 반대로 이번에는 A 전부가 대상이 됩니다. B 912개가 중1~고1 네 학년에 모두 걸쳐 있어 학년 범위가 막지 못합니다. 실제로 실행하면 이렇게 나옵니다.

```text
(7) B 만                                        퇴역 대상  5555  {'h1': 836, 'm1': 1762, 'm2': 1554, 'm3': 1403}
```

3번: 고2 파일의 학년(`h2`)은 지금 DB 에 AI Hub 문항이 없으므로, 고2 파일을 주지 않아도 다른 파일 실행 때 고2 가 퇴역할 일은 없습니다(학년 범위). 하지만 고2 파일 하나에 고1 문항이 섞여 있다면 그 파일을 줄 때 `h1` 이 범위에 들어와, 고1 의 다른 파일(중·고 A·B)을 함께 주지 않으면 고1 문항이 대상이 됩니다. 결국 규칙은 하나입니다. **주는 파일들의 학년에 걸치는 파일은 모두 함께 준다.** 미리보기의 "파일 학년 […]" 줄이 이것을 확인하는 곳입니다.

</details>
