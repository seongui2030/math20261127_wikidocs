학생 화면의 카드 흐름은 "영역 → 단원 → 난이도" 입니다. 어떤 단원 카드를 보여 줄지, 그 단원에서 어떤 난이도 카드를 보여 줄지는 문항이 몇 개 있느냐로 정합니다. 이 쪽은 문항을 단원 × 난이도로 묶는 `Pool` 과, 문항이 적은 '얇은' 단원을 다루는 규칙이 세 번 바뀐 과정을 다룹니다.

## 이 장에서 배울 것

- 단원 × 난이도 칸(`cell`)과 문항 수(`counts`)
- 단원 합계 10개(`min_pool`) 이상일 때만 카드 열기
- 오류 신고로 숨긴 문항(`hide`)도 합계에는 세는 이유
- 요청한 난이도가 비었을 때 가까운 난이도로 옮기기(`_nearest_usable`)

## 1. Pool: 단원 × 난이도 칸

```python
class Pool:
    """문항 목록을 단원·난이도로 찾기 쉽게 묶는다. 문항은 dict (questions 표의 열 이름)."""

    def __init__(self, questions: Iterable[dict]):
        self.by_id: dict[str, dict] = {}
        self.hidden: set[str] = set()          # 오류 신고로 잠시 숨긴 문항(출제·반복 오답에서 빠짐, 원본은 by_id 에 남김)
        self._cell: dict[tuple[str, str], list[dict]] = defaultdict(list)
        for q in questions:
            qid = str(q.get("id") or q.get("source_ref"))
            q = dict(q, id=qid)
            if qid in self.by_id or q.get("difficulty") not in LEVELS or not q.get("unit_id"):
                continue
            self.by_id[qid] = q
            self._cell[(q["unit_id"], q["difficulty"])].append(q)

    def cell(self, unit_id: str, level: str) -> list[dict]:
        cs = self._cell.get((unit_id, level), [])
        return [q for q in cs if q["id"] not in self.hidden] if self.hidden else cs

    def hide(self, qid: str) -> None:
        self.hidden.add(str(qid))

    def unhide(self, qid: str) -> None:
        self.hidden.discard(str(qid))

    def counts(self, unit_id: str) -> dict[str, int]:
        return {lv: len(self.cell(unit_id, lv)) for lv in LEVELS}
```

- 문항을 `(단원, 난이도)` 열쇠로 칸(`_cell`)에 나눠 담습니다. `("U05", "mid")` 칸에는 이차방정식 '중' 문항들이 들어 있습니다.
- **들어오지 못하는 문항**: id 가 겹치는 것, 난이도가 `low`/`mid`/`high` 가 아닌 것, 단원이 없는 것. 06장의 매핑이 실패한 문항은 여기서 조용히 빠지므로, 04장 보고서의 "매핑 실패 0개" 가 중요합니다.
- `hide` 는 문항을 **지우지 않고** 숨김 목록에만 넣습니다. 원본은 `by_id` 에 남아 있어서 `unhide` 하면 바로 돌아옵니다. `cell` 과 `counts` 는 숨긴 문항을 빼고 돌려줍니다.

앱은 시작할 때 Pool 을 두 개 만듭니다(`app/main.py`).

```python
TUTORS = {"teacher": Tutor(Pool(_ALL_ROWS), _UNITS), "student": Tutor(Pool(_STUDENT_ROWS), _UNITS)}
```

교사용은 검수 전(draft) 문항까지 모두, 학생용은 공개 문항만 담습니다(`STUDENT_POOL=draft` 이면 학생용도 전체). 오류 신고로 숨기는 것은 **학생용 Pool** 입니다. 교사는 숨긴 문항도 계속 보며 확인할 수 있습니다.

## 2. 카드를 여는 규칙: usable_levels

```python
    def usable_levels(self, unit_id: str, rules: Rules = Rules()) -> list[str]:
        """풀 수 있는 난이도. 단원 전체 문항이 min_pool 개 이상이면 문항이 1개 이상 있는 난이도를 모두 쓴다.
        단원 합계에는 오류 신고로 숨긴 문항도 센다(신고 몇 건으로 단원 카드가 사라지지 않게). 난이도는 숨기지 않은 문항이 있어야 쓴다."""
        total = sum(len(self._cell.get((unit_id, lv), [])) for lv in LEVELS)
        if total < rules.min_pool:
            return []
        c = self.counts(unit_id)
        return [lv for lv in LEVELS if c[lv] > 0]
```

이 함수 하나가 화면의 카드를 정합니다.

| 화면 | 쓰는 곳 | 규칙 |
|---|---|---|
| 영역 카드 | `card_visibility` | 그 영역에 열린 단원이 하나라도 있으면 보임 |
| 단원 카드 | `card_visibility` | `usable_levels` 가 비어 있지 않으면 보임 |
| 난이도 카드 | `pick_unit` | `usable_levels` 에 든 난이도만 보임, 제목 옆에 `하: 6, 중: 4, 상: 1` 처럼 문항 수 |

실제 결과입니다(하·중·상 문항 수를 바꿔 가며 `Pool` 을 만들어 확인).

```
(12, 3, 0) counts {'low': 12, 'mid': 3, 'high': 0} usable ['low', 'mid']
(3, 7, 3) counts {'low': 3, 'mid': 7, 'high': 3} usable ['low', 'mid', 'high']
(0, 8, 2) counts {'low': 0, 'mid': 8, 'high': 2} usable ['mid', 'high']
(2, 2, 2) counts {'low': 2, 'mid': 2, 'high': 2} usable []
(6, 4, 1) counts {'low': 6, 'mid': 4, 'high': 1} usable ['low', 'mid', 'high']
```

- 합계 6개인 `(2, 2, 2)` 는 카드가 열리지 않습니다. 몇 문제 풀면 같은 문제가 반복되기 때문입니다.
- 합계가 10개를 넘으면 **문항이 1개라도 있는 난이도는 모두** 열립니다. `(6, 4, 1)` 의 '상' 카드는 1문제뿐이지만 열립니다. 그 문제를 풀고 나면 08-4 의 규칙대로 가까운 난이도로 이어집니다.

### 실제 데이터에서

집필 때 로컬 기본 데이터(AI Hub 중·고·초등 적재 파일 4개 + EBSi 고1~고3 적재 파일 3개, 교사용 전체 12,788문항)로 세어 본 결과입니다.

```
문항 12788 단원 후보 125
카드 열림 124 안 열림 1
열렸지만 어떤 난이도가 10개 미만 99
   ('M33', '상관관계', {'low': 6, 'mid': 4, 'high': 1})
   ('M30', '원의 성질', {'low': 1, 'mid': 5, 'high': 6})
   ('U42', '통계적 추정', {'low': 1, 'mid': 13, 'high': 0})
   ('M34', '경우의 수', {'low': 10, 'mid': 4, 'high': 1})
   ...
안 열린 단원 예(문항 1개 이상):
   E10 분수 (2학기) {'low': 3, 'mid': 2, 'high': 0}
```

열린 단원 124개 중 99개는 적어도 한 난이도의 문항이 10개 미만입니다. 처음 규칙("난이도마다 10개 이상") 그대로였다면 이 단원들의 상당수가 카드를 잃었을 것입니다. 이 숫자가 아래 규칙 변경의 이유입니다.

1권 실습 압축파일(12-15 판)에는 `data/` 가 없어 예시 문항 130개로 세므로, 같은 계산을 하면 단원 8개가 모두 열리고 위 숫자는 나오지 않습니다(02-3).

## 3. 규칙이 바뀐 과정

얇은 단원 규칙은 실제 운영에서 문제가 드러날 때마다 바뀌었습니다. `git log -- app/engine.py` 로 따라가 봅니다.

| 날짜·커밋 | 규칙 | 드러난 문제 |
|---|---|---|
| 처음 | 난이도마다 문항이 10개 이상이어야 그 난이도를 씀 | 문항이 적은 단원은 카드가 아예 안 열림 |
| 12-03 `aac824e` | 보통은 10개 이상인 난이도만, 어느 난이도도 10개가 안 되면 단원 합계 10개 이상일 때 문항 있는 난이도 모두 | 한 난이도라도 10개를 넘으면 10개 미만인 난이도는 쓰지 않음 → 학생이 고른 난이도 카드와 첫 문제의 난이도가 다르게 나옴 |
| 12-07 `ba036bd` | 단원 합계 10개 이상이면 문항 있는 난이도 모두 | 신고로 숨긴 문항이 합계에서 빠져 카드가 사라짐(아래) |
| 12-08 `9d27ba9` | 합계에는 숨긴 문항도 셈, 난이도는 숨기지 않은 문항이 있어야 씀 | (현재) |

### 12-08: 신고 두 건에 단원 카드가 사라졌다

중학교 '상관관계'(M33) 단원은 하 6·중 4·상 1, 모두 11문항이었습니다. 오류 신고로 문항 두 개가 자동으로 숨겨지자 남은 문항이 9개가 되어 `min_pool` 10 에 못 미쳤고, **단원 카드 전체가 사라졌습니다.** 문항 두 개의 오류 때문에 멀쩡한 나머지 9문항까지 못 풀게 된 것입니다.

고친 방법은 단원 합계를 `counts`(숨긴 것 뺌)가 아니라 `_cell`(숨긴 것 포함)로 세는 것입니다.

```diff
-        c = self.counts(unit_id)
-        if sum(c.values()) < rules.min_pool:
+        total = sum(len(self._cell.get((unit_id, lv), [])) for lv in LEVELS)
+        if total < rules.min_pool:
             return []
+        c = self.counts(unit_id)
         return [lv for lv in LEVELS if c[lv] > 0]
```

고친 뒤의 같은 상황입니다.

```
숨김 2개 뒤 counts {'low': 6, 'mid': 2, 'high': 1} usable ['low', 'mid', 'high']
```

- **카드는 그대로 열립니다.** 합계는 숨긴 문항을 포함해 11입니다.
- **화면의 문항 수와 출제는 숨긴 문항을 뺍니다.** '중' 카드 옆 숫자는 2이고, 숨긴 두 문항은 나오지 않습니다.
- 어느 난이도의 문항이 **모두** 숨겨지면 그 난이도 카드는 닫힙니다. 숨긴 문항만 남은 칸에서는 낼 문제가 없기 때문입니다.

이 결정에 맞춰 테스트 두 개를 먼저 썼습니다.

```python
    def test_hidden_still_count_toward_min_pool(self):
        """오류 신고로 숨긴 문항도 단원 합계(min_pool)에는 센다 -> 신고 몇 건으로 단원 카드가 사라지지 않게 (12-08 M33)."""
        pool = make_pool(6, 4, 1)                                  # 합계 11
        pool.hide("U01-mid-0")
        pool.hide("U01-mid-1")                                     # 숨기지 않은 문항은 9개
        self.assertEqual(pool.usable_levels("U01"), ["low", "mid", "high"])
        self.assertEqual(pool.counts("U01"), {"low": 6, "mid": 2, "high": 1})   # 출제·화면 숫자는 숨긴 것 뺌

    def test_level_with_only_hidden_is_not_usable(self):
        pool = make_pool(9, 0, 1)
        pool.hide("U01-high-0")                                    # 상 난이도는 숨긴 문항뿐
        self.assertEqual(pool.usable_levels("U01"), ["low"])
        for i in range(9):
            pool.hide(f"U01-low-{i}")                              # 모두 숨기면 카드 없음
        self.assertEqual(pool.usable_levels("U01"), [])
```

## 4. 요청한 난이도가 비었을 때: _nearest_usable

```python
def _nearest_usable(pool: Pool, unit_id: str, level: str, rules: Rules) -> str | None:
    """요청한 난이도가 얇으면 가장 가까운 사용 가능 난이도 (아래쪽 우선)."""
    usable = pool.usable_levels(unit_id, rules)
    if not usable:
        return None
    i = LEVELS.index(level)
    for d in range(0, 3):
        for cand in (i - d, i + d):
            if 0 <= cand < 3 and LEVELS[cand] in usable:
                return LEVELS[cand]
    return None
```

거리 0(요청한 난이도), 1, 2 순서로 찾고, 같은 거리면 **아래쪽(쉬운 쪽)을 먼저** 봅니다. '중' 을 요청했는데 '중' 이 비어 있고 '하'·'상' 이 모두 있으면 '하' 로 시작합니다. 어려운 쪽으로 옮겨 처음부터 틀리게 하는 것보다, 쉬운 쪽에서 맞히고 올라가는 편이 낫다고 보았기 때문입니다.

화면이 문항 없는 난이도 카드를 숨기므로 보통은 이 함수가 일하지 않습니다. 그래도 엔진은 화면을 믿지 않고 스스로 확인합니다. 화면을 거치지 않는 경로(자연어 시작, 테스트)도 있기 때문입니다.

```
(0,8,2) 에서 '하'로 시작 -> level mid flags ['start_moved:low->mid', 'thin:high', 'thin:low', 'thin:mid']
```

옮긴 사실은 `start_moved:low->mid` 로 남기고, 문항이 `min_pool` 보다 적은 난이도마다 `thin:<난이도>` 표시를 남깁니다. 이 표시들은 세션 요약(`summary` 의 `flags`)에 담겨, 교사가 "어느 단원·난이도에 문항이 부족한지" 를 볼 수 있습니다.

## 핵심 설명

- **카드는 문항 수가 정합니다.** 단원 카드는 합계 10개, 난이도 카드는 1개 이상. 화면 코드는 이 규칙을 `usable_levels` 하나에서 가져다 씁니다.
- **숨김은 지우기가 아닙니다.** 신고된 문항은 출제에서만 빠지고 원본은 남습니다. 처리 뒤 `unhide` 하면 바로 돌아옵니다(13장 오류 신고).
- **신고 몇 건이 단원 전체를 막지 않게** 합계에는 숨긴 문항도 셉니다. 실제 운영에서 드러난 문제를 테스트로 먼저 적고 고친 사례입니다.

## 직접 해 보기

1. 하·중·상 문항이 `(9, 0, 0)` 인 단원과 `(9, 0, 1)` 인 단원의 `usable_levels` 를 예측하고 실행해 확인해 보세요.

   ```powershell
   python -c "from app.engine import Pool; mk=lambda n:[{'id':f'{l}{i}','unit_id':'U01','difficulty':l} for l,k in zip(('low','mid','high'),n) for i in range(k)]; print(Pool(mk((9,0,0))).usable_levels('U01'), Pool(mk((9,0,1))).usable_levels('U01'))"
   ```

2. 우리 학교 학생 수가 적어 "5문항만 있어도 열자" 고 결정했다면, 어디를 어떻게 고치면 될까요? (`Rules` 의 어느 숫자, 그리고 어떤 테스트가 바뀌는지)
3. 위 '실제 데이터' 의 E10 단원(하 3·중 2)을 열려면 문항이 몇 개 더 필요한지 계산하고, 07장에서 초등 문항을 고른 기준과 연결해 보세요.

## 2권에서 더 보기

- 2권 09-1 오류 신고 처리: 자동 숨김과 다시 공개
