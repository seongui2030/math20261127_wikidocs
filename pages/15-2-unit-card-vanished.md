15-1 은 코드가 실패를 기억해서 생긴 일이었습니다. 이번에는 **규칙 두 개가 각자는 맞는데, 만나서 틀린 결과를 낸** 경우입니다. 같은 날(12-08), 같은 신고 묶음에서 일어났습니다.

## 이 장에서 배울 것

- 증상: 신고로 2문항이 숨겨지자 11개 → 9개가 되어 단원 카드가 통째로 사라짐
- 원인: '자동 숨김' 규칙과 '얇은 단원' 규칙이 같은 숫자를 함께 씀
- 결정: 숨긴 문항도 단원 합계에는 셈(사용자 결정)
- 고친 곳을 되돌려 테스트가 빨강이 되는지 확인하기
- 숫자가 기록과 안 맞을 때 끝까지 맞춰 보기

## 다룰 소스코드

앱 저장소(`math20261127`) 기준 경로입니다. 카드 규칙 코드 자체는 08-3 에서 설명했으므로, 여기서는 **두 규칙이 만나는 지점**만 발췌합니다.

- `app/reports.py` 의 `should_hide`, `AUTO_HIDE_STUDENTS` — 신고가 몇 건이면 숨기는가
- `app/main.py` 의 `load_hidden` — 앱 시작 때 숨김 목록을 출제에 적용
- `app/engine.py` 의 `Pool.cell`, `usable_levels` — 숨긴 문항이 숫자에서 빠지는 곳
- `tests/test_engine.py` — 추가한 테스트 2개

## 1. 증상: 숫자로 적기

12-08 에 들어온 신고는 문항 11개, 12건이었습니다(신고 판정 기록 `data/review/report_triage_20261208.md`). 그중 8건이 중학교 '상관관계'(M33) 단원의 "그림이 없어요" 였고, 그림이 안 나온 까닭은 15-1 의 Storage 400 이었습니다.

신고 처리 중에 다른 증상이 하나 더 보였습니다.

| 항목 | 신고 전 | 신고 뒤 |
|---|---|---|
| M33 문항(하·중·상) | 6 · 4 · 1 = 11 | 숨기지 않은 것 6 · 2 · 1 = 9 |
| 숨김 상태 문항 | 0 | 2 (AI Hub B `013156`·`013134`) |
| 학생 화면의 M33 카드 | 있음 | **없음** |

문항 두 개에 오류 신고가 있었을 뿐인데, 멀쩡한 나머지 9문항까지 학생이 고를 수 없게 된 것입니다. 데이터는 하나도 지워지지 않았습니다. 숨김 상태만 생겼을 뿐입니다.

## 2. 원인: 두 규칙이 만나는 곳

각 규칙은 혼자 볼 때 모두 맞습니다.

**규칙 ① 자동 숨김(`app/reports.py`)** — 서로 다른 학생 둘이, 또는 교사·관리자 한 명이 신고하면 일단 출제에서 뺍니다. 틀렸을지 모르는 문제를 계속 내는 것보다 잠시 빼는 편이 낫기 때문입니다.

```python
# app/reports.py
AUTO_HIDE_STUDENTS = 2                     # 서로 다른 학생 몇 명이 신고하면 자동 숨김

def should_hide(reports: list[dict]) -> bool:
    """처리 중인 신고가 서로 다른 학생 AUTO_HIDE_STUDENTS 명 이상이거나 교사·관리자 1건 이상이면 숨긴다."""
    live = [r for r in reports if r.get("status", "new") in OPEN]
    if any(r.get("reporter_role") in ("teacher", "admin") for r in live):
        return True
    return len({r.get("reporter_id") for r in live if r.get("reporter_role") == "student"}) >= AUTO_HIDE_STUDENTS
```

숨김은 DB 의 `question_flags` 에 남고, 앱이 다시 시작해도 이어집니다.

```python
# app/main.py
def load_hidden() -> int:
    """앱 시작 때 DB 의 숨김 문항(question_flags)을 학생 출제에 적용한다."""
    ...
    for qid in ids:
        TUTORS["student"].pool.hide(qid)
```

**규칙 ② 얇은 단원(`app/engine.py`, 08-3)** — 단원 합계가 `min_pool`(10) 미만이면 카드를 열지 않습니다. 문항이 너무 적으면 같은 문제가 금방 되풀이되기 때문입니다.

문제는 ①이 숨긴 문항이 ②의 **합계에서도 빠진다**는 점이었습니다. 숨긴 문항은 `cell` 에서 걸러지고, 12-07 규칙(`ba036bd`)은 그 `cell` 로 센 `counts` 를 합계로 썼습니다.

```python
# app/engine.py
    def cell(self, unit_id: str, level: str) -> list[dict]:
        cs = self._cell.get((unit_id, level), [])
        return [q for q in cs if q["id"] not in self.hidden] if self.hidden else cs
```

그래서 "오류가 의심되니 잠시 빼자" 는 ①의 뜻이, ②를 거치며 "이 단원은 너무 얇으니 닫자" 로 바뀌었습니다. ①은 **문항 하나**를 다루는 규칙이고 ②는 **단원 전체**를 다루는 규칙인데, 같은 숫자(`counts`)를 함께 쓴 것이 원인입니다.

### 왜 테스트가 못 잡았나

12-07 까지의 얇은 단원 테스트는 모두 `make_pool(하, 중, 상)` 으로 만든 묶음에서 숨김 없이 숫자만 바꿔 보았습니다. 숨김은 숨김대로, 카드 규칙은 카드 규칙대로 시험했고 둘을 함께 본 테스트는 없었습니다. **두 기능이 만나는 경우는 어느 한쪽의 테스트에도 들어가지 않기 쉽습니다.**

## 3. 결정: 어느 쪽을 바꿀까

고칠 길은 여럿입니다.

| 길 | 결과 | 문제 |
|---|---|---|
| `min_pool` 을 낮춤 | M33 은 열림 | 신고와 상관없는 단원까지 얇아짐 |
| 자동 숨김 기준을 올림(예: 학생 3명) | 숨김이 덜 일어남 | 틀린 문제가 더 오래 나옴, 근본 해결 아님 |
| **숨긴 문항도 합계에는 셈** | 카드는 그대로, 숨긴 문항만 안 나옴 | 숨김이 오래 쌓이면 실제로 낼 문항이 적어짐 |

사용자는 12-08 에 셋째 길을 골랐습니다. 숨김은 '고칠 때까지 잠시' 이고, 고친 뒤에는 다시 공개하는 것이 운영 순서이기 때문입니다. 셋째 길의 문제는 운영으로 막습니다. 신고를 처리하면 숨김을 풀고(4절), 관리자의 오류 신고 화면(`/admin/reports`)에서 '숨긴 문항' 숫자와 숨김 열을 봅니다.

결정을 코드로 옮기기 전에 **결정을 테스트로 먼저 적었습니다.** 두 테스트와 코드 변경(`9d27ba9`)은 08-3 의 3절에 그대로 있습니다. 요점만 다시 적습니다.

```diff
# app/engine.py (9d27ba9)
-        c = self.counts(unit_id)
-        if sum(c.values()) < rules.min_pool:
+        total = sum(len(self._cell.get((unit_id, lv), [])) for lv in LEVELS)
+        if total < rules.min_pool:
             return []
+        c = self.counts(unit_id)
         return [lv for lv in LEVELS if c[lv] > 0]
```

- 합계는 `_cell`(숨긴 것 포함)로 셉니다. → 카드를 열지 말지는 **단원의 크기**로 정합니다.
- 난이도는 `counts`(숨긴 것 뺌)로 봅니다. → 낼 문제가 없는 난이도는 닫습니다.

**숫자 두 개를 나눠 쓴 것**이 고친 내용의 전부입니다. 08-3 의 규칙 변경 표를 보면 이 규칙은 12-03·12-07·12-08 세 번 바뀌었고, 매번 운영에서 문제가 드러나서였습니다.

## 4. 결과 확인과 복구

그날 남은 일은 다음 순서였습니다(`PROJECT_STATUS.md` 12-08 기록).

1. 카드 규칙 배포 → 숨김 2개가 그대로여도 M33 카드가 다시 보임
2. 그림 원인(15-1) 수정 배포 → 그림이 보임
3. 두 문항은 데이터 문제가 아니었으므로 **숨김을 다시 공개** → M33 카드 하 6·중 4·상 1 로 복구

2026-12-14 에 학생 계정으로 다시 로그인해 보았을 때도 M33 카드는 하 6·중 4·상 1 로 보였습니다. 6절의 출처별 합계(11)와 같고, 지금 숨김 상태인 M33 문항은 없다는 뜻입니다.

1과 3을 나눈 것이 중요합니다. 1은 "신고가 와도 카드가 사라지지 않게" 하는 **재발 방지**이고, 3은 이번 신고의 **처리**입니다. 3만 했다면 다음 신고 때 같은 일이 생겼을 것입니다.

### 다른 단원은 괜찮았나

같은 일이 다른 단원에서도 생길 수 있었는지 2026-12-14 에 로컬 기본 데이터(교사용 12,788문항)로 세어 보았습니다. 옛 규칙(`ba036bd`)이었다면 숨김이 몇 개일 때 카드를 잃는 단원이 있는지입니다.

```text
문항 12788 단원 125 min_pool 10
카드 열림 124
숨김 1개면 옛 규칙(ba036bd)으로 닫혔을 단원 0
숨김 2개면 옛 규칙(ba036bd)으로 닫혔을 단원 1
숨김 3개면 옛 규칙(ba036bd)으로 닫혔을 단원 2
   M30 {'low': 1, 'mid': 5, 'high': 6} 합계 12
   M33 {'low': 6, 'mid': 4, 'high': 1} 합계 11
```

열린 124개 단원 중 합계가 경계에 붙은 단원은 M33(11)과 M30(12) 둘뿐이었습니다. 하필 신고가 몰린 단원이 가장 얇은 단원이었던 것입니다. 얇은 단원일수록 문항 하나하나의 무게가 크고, 그래서 신고에도 더 약합니다. 이 계산은 저장소 밖 스크립트로 읽기만 했습니다.

```python
# 저장소 밖 스크립트(요점)
from app.data_source import load_local
from app.engine import Pool, Rules

pool = Pool(load_local(mode="teacher"))
units = sorted({k[0] for k in pool._cell})
open_units = [u for u in units if pool.usable_levels(u)]
for k in (1, 2, 3):
    edge = [u for u in open_units if sum(pool.counts(u).values()) - k < Rules().min_pool]
    print(f"숨김 {k}개면 옛 규칙(ba036bd)으로 닫혔을 단원", len(edge))
```

## 5. 고친 곳을 되돌려 보기

15-1 처럼, 테스트가 이 문제를 정말 지키는지 고친 곳을 되돌려 확인했습니다. 2026-12-14 에 저장소 밖 사본(`app/engine.py`·`tests/test_engine.py` 만 복사)에서 `usable_levels` 를 12-07 모양으로 되돌렸습니다.

```python
        c = self.counts(unit_id)
        if sum(c.values()) < rules.min_pool:
            return []
        return [lv for lv in LEVELS if c[lv] > 0]
```

```text
FAIL: test_hidden_still_count_toward_min_pool (tests.test_engine.ThinUnitTests.test_hidden_still_count_toward_min_pool)
AssertionError: Lists differ: [] != ['low', 'mid', 'high']

FAIL: test_level_with_only_hidden_is_not_usable (tests.test_engine.ThinUnitTests.test_level_with_only_hidden_is_not_usable)
AssertionError: Lists differ: [] != ['low']

Ran 31 tests in 0.385s
FAILED (failures=2)
```

- 첫째 테스트의 `[]` 가 바로 12-08 의 증상입니다. 11개 중 2개를 숨기자 카드가 없어졌습니다.
- 둘째 테스트도 빨강입니다. `make_pool(9, 0, 1)` 은 합계 10 이라, 상 1개를 숨기는 순간 옛 규칙으로는 9 가 되어 단원 전체가 닫힙니다. 이 테스트는 "숨김뿐인 난이도는 닫힌다" 를 보려고 쓴 것인데, 합계 경계 위에 놓여 있어 옛 규칙도 함께 잡아냈습니다.

원래 코드로 되돌리면 31개가 모두 통과합니다. 앱 저장소 전체 테스트도 그대로입니다.

```text
Ran 31 tests in 0.375s
OK
```

```text
Ran 482 tests in 17.189s
OK
```

## 6. 숫자가 기록과 안 맞을 때

이 쪽을 준비하며 이상한 점이 하나 있었습니다. `PROJECT_STATUS.md` 의 07장 기록에는 "M33 은 A 2 + B 5 = 7 로 열리지 않음" 이라고 적혀 있는데, 12-08 운영 화면의 M33 은 11개였습니다. 7개라면 애초에 카드가 없었어야 하고, 2개를 숨겨도 사라질 카드가 없습니다.

넘어가지 않고 출처별로 다시 세었습니다. 답은 **EBSi 고1 M33 4문항**(2021년 3월 12번, 2022년 3월 15번, 2023년 3월 5번, 2026년 3월 10번)이었습니다.

| 출처 | 하 | 중 | 상 | 합 |
|---|---|---|---|---|
| AI Hub A | 2 | 0 | 0 | 2 |
| AI Hub B | 4 | 1 | 0 | 5 |
| EBSi 고1 | 0 | 3 | 1 | 4 |
| **합** | **6** | **4** | **1** | **11** |

07장의 7은 AI Hub 만 센 숫자였고, 05-3 에 적은 대로 EBSi 를 더해 11 이 되었습니다. 기록이 틀린 것이 아니라 **세는 범위가 달랐던** 것입니다. 확인한 뒤 `PROJECT_STATUS.md` 의 해당 줄을 "해결됨(12-14 확인)" 으로 바꿨습니다.

실제로 그림 신고 8건 중 3건은 이 EBSi 고1 문항에 온 것이었습니다. 출처를 여럿 섞어 한 단원을 채우면, 단원 숫자를 말할 때마다 **어느 출처까지 셌는지**를 함께 적어야 합니다.

## 7. 돌아보기

| 단계 | 이번 일에서 |
|---|---|
| 증상 | 신고 뒤 M33 카드가 없어짐(11 → 9) |
| 확인 | 데이터는 그대로, 숨김 상태 문항 2개 |
| 원인 | 문항 단위 규칙(숨김)과 단원 단위 규칙(min_pool)이 같은 숫자(`counts`)를 씀 |
| 결정 | 숨긴 문항도 합계에는 셈(사용자, 12-08) |
| 수정·테스트 | `9d27ba9`, 테스트 2개, 되돌리면 2개 빨강 |
| 처리 | 그림 수정 뒤 숨김을 풂, 카드 복구 |
| 재발 방지 | 규칙 수정으로 다음 신고에도 카드 유지, 관리자 화면에서 숨김 수 확인 |

## 핵심 설명

- **규칙은 혼자 맞아도 만나면 틀릴 수 있다.** 새 규칙을 넣을 때 "이 규칙이 바꾸는 숫자를 누가 또 쓰는가" 를 찾아봅니다. 여기서는 `counts` 였습니다.
- **크기와 쓸 수 있는 양은 다른 숫자다.** 카드를 열지는 단원 크기(`_cell`)로, 무엇을 낼지는 지금 낼 수 있는 문항(`counts`)으로 정합니다.
- **결정을 먼저 테스트로 적는다.** 사용자가 고른 규칙이 테스트 이름과 주석에 남아(`12-08 M33`) 나중에 왜 이렇게 됐는지 알 수 있습니다.
- **처리와 재발 방지를 나눈다.** 숨김을 푸는 것만으로는 다음 신고를 막지 못합니다.
- **경계에 붙은 것부터 깨진다.** 합계 11 인 단원은 신고 두 건에 닫힙니다. 얇은 단원 목록은 위험 목록이기도 합니다.
- **숫자가 기록과 다르면 세는 범위부터 맞춘다.** 7 과 11 의 차이는 오류가 아니라 출처 범위의 차이였습니다.

## 직접 해 보기

저장소는 건드리지 않고 사본에서 합니다.

```powershell
cd D:\math2026113-_pdf\math20261127
mkdir D:\연습\breakpool\app, D:\연습\breakpool\tests
copy app\engine.py D:\연습\breakpool\app\
copy tests\test_engine.py D:\연습\breakpool\tests\
New-Item D:\연습\breakpool\app\__init__.py, D:\연습\breakpool\tests\__init__.py
cd D:\연습\breakpool
python -m unittest tests.test_engine
```

1. `Ran 31 tests ... OK` 가 나오는지 확인하세요.
2. `app\engine.py` 의 `usable_levels` 를 5절의 옛 모양으로 바꾸고 다시 돌려, 실패 2개가 나오는지 보세요. 확인한 뒤 원래대로 돌려 놓으세요.
3. 숨김이 많이 쌓인 단원은 어떻게 되는지 봅니다. `D:\연습\breakpool` 에서 다음을 실행하세요.

```powershell
python -c "from tests.test_engine import make_pool; pool = make_pool(6, 4, 1); [pool.hide(f'U01-low-{i}') for i in range(5)]; print(pool.counts('U01'), pool.usable_levels('U01'))"
```

4. 출력에서 카드가 열려 있는지, 낼 수 있는 문항이 몇 개인지 보세요. 3절 표의 '숨김이 오래 쌓이면' 문제가 바로 이것입니다. 이 문제를 운영으로 막는다면 관리자는 무엇을 정기적으로 봐야 할지 적어 보세요.

<details>
<summary>3번 답</summary>

```text
{'low': 1, 'mid': 4, 'high': 1} ['low', 'mid', 'high']
```

합계는 숨긴 것까지 11 이라 카드는 열려 있지만, 실제로 낼 수 있는 문항은 6개뿐입니다. 그래서 숨김은 '고칠 때까지 잠시' 여야 하고, 관리자는 오류 신고 화면에서 숨김 상태로 오래 남은 문항을 정기적으로 확인해 고치거나 퇴역시켜야 합니다.

</details>
