06-1 의 YAML 은 사람이 고치는 파일이고, Supabase DB 에는 SQL 로 넣어야 합니다. `scripts/gen_seed_units.py` 는 그 사이를 잇습니다. YAML 이 맞는지 **먼저 검사하고**, 통과하면 `db/002_seed_units.sql` 을 만듭니다.

## 이 장에서 배울 것

- 생성기가 검사하는 것: 개수·중복·값·선수 단원 이름·방향·순환
- 여러 번 실행해도 안전한 시드 SQL(`on conflict … do update`)
- SQL 안에 넣은 적재 결과 점검
- 난이도 `low`/`mid`/`high` 와 화면의 하·중·상

## 1. 실행

```powershell
python scripts\gen_seed_units.py
```

```
[완료] db\002_seed_units.sql
단원 125개 (고등 42 + 중학교 35 + 초등 48) | 시범 운영(pilot) 102개
영역 소속 126건 | 선수 관계 105건 (그중 고등->중학교 20건)
```

YAML 을 고치지 않고 다시 돌리면 **같은 파일**이 나옵니다. 집필 중에 실행 전후의 파일 지문(MD5)을 비교해 보니 `c4fac2327a1d8655921002b49f759bc7` 로 같았습니다. 같은 입력이면 같은 출력이라서, 생성된 SQL 을 Git 으로 관리하며 무엇이 바뀌었는지 비교할 수 있습니다.

## 2. 검사: 틀린 YAML 은 SQL 이 되지 않는다

생성기는 맨 앞에서 기대하는 개수를 상수로 적어 둡니다.

```python
EXPECTED = {"high": 42, "middle": 35, "elementary": 48}
PREFIX = {"high": "U", "middle": "M", "elementary": "E"}
ELEM_AREAS = ("e3", "e4", "e5", "e6")
EXPECTED_TOTAL = sum(EXPECTED.values())
EXPECTED_STATS = 7  # 확률과 통계 영역 단원 수 (순열과 조합 포함)
```

`validate` 가 확인하는 것입니다.

| 검사 | 예 |
|---|---|
| id·이름 중복 없음 | 같은 이름의 단원 두 개 |
| `level` 값, `pilot` 이 true/false | `level: highschool` |
| id 머리글자가 학교급과 맞음 | 고등 단원인데 `M40` |
| 영역이 실제로 있음, 학교급별 영역 규칙 | 중학교 단원이 `[middle]` 이 아님, 초등 단원이 학년 영역 둘 |
| 학교급별 개수 | 초등이 47개 |
| 선수 단원 이름이 실제 단원 | `"복소 수"` (띄어쓰기 오타) |
| 방향 | 중학교 단원이 고등 단원을, 초등 단원이 중·고등 단원을 선수로 요구 |
| 순환 없음 | A → B → C → A |

일부러 틀리게 고친 YAML 을 넣어 본 실제 결과입니다(원본 파일은 고치지 않고, 읽은 내용을 복사해 바꾼 뒤 `validate` 만 불렀습니다).

```
① 순환 -> [오류] 선수단원 순환: 다항식의 연산 -> 이차방정식 -> 복소수 -> 인수분해 -> 나머지정리 -> 다항식의 연산
② 거꾸로 -> [오류] 중학교 단원 '이차방정식 (중3)' 이(가) 고등 단원 '복소수' 을(를) 선수로 요구합니다.
③ 오타 -> [오류] 이차방정식: 선수단원 '복소 수' 이(가) 단원 목록에 없습니다.
④ 개수 -> [오류] elementary 단원이 47개입니다 (기대: 48).
```

①은 `U01 다항식의 연산` 의 선수 단원에 `이차방정식` 을 하나 더한 것입니다. 원래 이차방정식이 다항식의 연산을 (여러 단계 거쳐) 선수로 두고 있으므로 고리가 생깁니다. 오류 메시지가 **고리 전체 경로**를 보여 주므로 어느 줄을 고칠지 바로 압니다.

### 핵심 코드: 순환 찾기

```python
    # 순환 검사 (DFS)
    state: dict[str, int] = {}

    def dfs(name: str, path: list[str]) -> None:
        if state.get(name) == 1:
            raise SystemExit("[오류] 선수단원 순환: " + " -> ".join(path + [name]))
        if state.get(name) == 2:
            return
        state[name] = 1
        for p in by_name[name]["prerequisites"]:
            dfs(p, path + [name])
        state[name] = 2

    for n in by_name:
        dfs(n, [])
```

- 단원마다 상태를 셋으로 둡니다. 없음 = 아직 안 봄, `1` = 지금 따라가는 길 위에 있음, `2` = 끝까지 확인함.
- 선수 단원을 따라 내려가다가 **지금 길 위에 있는(1) 단원을 다시 만나면** 고리입니다.
- 끝까지 확인한(2) 단원은 다시 보지 않으므로, 단원 125개·관계 105건을 금방 검사합니다.

선수 관계에 고리가 있으면 "이 단원을 하려면 저 단원부터" 라는 안내가 끝없이 돕니다. 그래서 SQL 을 만들기 전에 막습니다.

## 3. 생성된 SQL

```sql
-- 자동 생성 파일: scripts/gen_seed_units.py (원본: configs/curriculum_units.yaml)
-- 직접 고치지 말고 YAML 을 고친 뒤 다시 생성하세요. 여러 번 실행해도 안전합니다.
-- 실행 순서: 001_schema.sql -> 002_seed_units.sql
begin;

-- 단원 level 에 초등(elementary) 허용 (이미 만든 DB 도 여러 번 실행해도 안전)
alter table units drop constraint if exists units_level_check;
alter table units add constraint units_level_check check (level in ('high', 'middle', 'elementary'));

-- 영역
insert into areas (area_id, name_ko, sort_order) values ('common', '공통수학', 1) on conflict (area_id) do update set name_ko = excluded.name_ko, sort_order = excluded.sort_order;
```

단원 한 줄과, 두 영역에 속하는 '순열과 조합' 의 영역 소속입니다.

```sql
insert into units (unit_id, name_ko, level, pilot, keywords, sort_order) values ('U20', '순열과 조합', 'high', true, array['순열', '조합', '\mathrm{P}', '\mathrm{C}']::text[], 20) on conflict (unit_id) do update set …;
insert into unit_areas (unit_id, area_id, sort_order) values ('U20', 'common', 20);
insert into unit_areas (unit_id, area_id, sort_order) values ('U20', 'stats', 1);
```

**여러 번 실행해도 안전한 이유**

- 영역·단원은 `on conflict … do update` 입니다. 이미 있으면 이름·순서를 새 값으로 바꾸고, 없으면 넣습니다. 그래서 단원 **이름을 바꿔도** id 가 같으므로 그 단원을 가리키는 문항과 풀이 기록은 그대로 이어집니다.
- 영역 소속(`unit_areas`)과 선수 관계(`unit_prerequisites`)는 `delete` 로 비운 뒤 다시 넣습니다. 관계는 YAML 에서 지워진 것도 DB 에서 사라져야 하기 때문입니다.
- 전체가 `begin; … commit;` 한 트랜잭션입니다. 중간에 실패하면 아무것도 바뀌지 않습니다.
- 단원을 **지우는 문장은 없습니다.** 이미 문항과 기록이 그 단원을 가리키고 있을 수 있으므로, 단원은 지우지 않고 `pilot` 이나 문항으로 화면에서 빼는 것이 안전합니다.

### SQL 안의 점검

생성된 SQL 의 끝에는 적재 결과를 DB 안에서 다시 세는 블록이 있습니다.

```sql
do $$ begin
  if (select count(*) from units) <> 125 then
    raise exception 'units 개수가 125개가 아닙니다';
  end if;
  …
  if (select count(*) from unit_areas where area_id = 'stats') <> 7 then
    raise exception '확률과 통계 단원이 7개가 아닙니다';
  end if;
end $$;
```

개수가 다르면 예외가 나고 트랜잭션 전체가 취소됩니다. 예를 들어 예전 판의 DB 에 쓰지 않는 단원 줄이 남아 있어 126개가 되면, Supabase SQL Editor 에 이 메시지가 나오고 아무것도 바뀌지 않습니다. 생성기의 검사(파이썬)와 SQL 의 점검(DB) 두 겹으로 지킵니다.

## 4. 난이도: low / mid / high 와 하·중·상

단원과 함께 문항을 묶는 또 하나의 값이 난이도입니다. AI Hub 라벨의 `하`·`중`·`상` 을 정규화에서 영문 코드로 바꿉니다.

```python
DIFF_CODE = {"하": "low", "중": "mid", "상": "high"}
```

`scripts/04_normalize_aihub.py` 입니다. 앱의 엔진은 이 코드를 순서가 있는 단계로 쓰고, 화면에는 다시 한글로 보여 줍니다.

```python
LEVELS = ("low", "mid", "high")
LEVEL_KO = {"low": "하", "mid": "중", "high": "상"}
```

`app/engine.py` 입니다.

- **DB 와 파일에는 영문 코드, 화면에는 한글**로 나눈 까닭: 코드는 정렬·비교(`LEVELS.index`)에 쓰고, 화면 글자는 바꿀 수 있게 하려는 것입니다. 학습 사다리가 "하 → 중 → 상" 으로 오르내리는 규칙은 `LEVELS` 의 순서를 따릅니다(08-4).
- EBSi 문항은 라벨이 없어 배점으로 난이도를 정합니다(14-6). 정한 뒤에는 같은 세 코드를 씁니다.
- 단원의 `level`(`high`/`middle`/`elementary`, 학교급)과 문항의 `difficulty`(`low`/`mid`/`high`, 난이도)는 **다른 값**입니다. 둘 다 `high` 라는 낱말을 쓰므로 코드를 읽을 때 헷갈리지 않게 조심합니다.

## 5. YAML 을 고친 뒤 반영 순서

```
① configs/curriculum_units.yaml 고치기
② python scripts\gen_seed_units.py              → 검사 통과, db/002_seed_units.sql 갱신
③ python -m unittest discover -s tests          → 전체 테스트 OK
④ Supabase SQL Editor 에서 db/002_seed_units.sql 실행   (DB 의 units·영역·선수 관계)
⑤ 커밋 → deploy_hf.ps1 로 배포                  (앱은 YAML 을 직접 읽으므로 배포해야 화면 반영)
```

④와 ⑤ 중 하나만 하면 DB 와 화면이 어긋납니다. 예를 들어 새 단원을 YAML 에 넣고 ⑤만 하면, 화면에는 카드가 생기지만 DB 의 `units` 에 그 id 가 없어 문항 적재(06)가 외래 키 오류로 막힙니다.

## 핵심 설명

- **생성기는 검사기이기도 합니다.** SQL 을 만드는 일보다, 틀린 단원 체계가 DB 로 들어가지 못하게 막는 일이 더 중요합니다.
- **같은 입력 → 같은 출력**, **여러 번 실행해도 안전**, **한 트랜잭션** 세 가지는 이 프로젝트의 모든 SQL 에 쓴 원칙입니다(12-1).
- 개수를 상수(`EXPECTED`)로 적어 두면, 단원을 더할 때 상수도 함께 고쳐야 하므로 "의도한 변경인가" 를 한 번 더 생각하게 됩니다.

## 직접 해 보기

1. YAML 을 복사해 선수 단원 하나에 오타를 넣고, 위 2절처럼 `validate` 가 어떤 메시지를 내는지 확인해 보세요. (원본 YAML 은 고치지 않습니다.)
2. `db/002_seed_units.sql` 에서 `insert into unit_prerequisites` 줄을 세어 105 인지 확인해 보세요.
3. 난이도 코드 `high` 와 학교급 `high` 가 함께 나오는 코드를 하나 찾아(예: 문항 행의 `difficulty` 와 단원의 `level`), 두 값이 어떻게 구분되는지 설명해 보세요.

## 2권에서 더 보기

- 2권 08-1 Supabase 프로젝트와 SQL 001~010
