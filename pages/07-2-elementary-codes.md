이 쪽에서는 앱이 초등 문항을 "어느 학년, 어느 단원"으로 분류할 수 있게 만듭니다. 손으로 YAML 과 CSV 를 고치는 대신 **생성 스크립트** `scripts/23_elementary_units.py` 를 만들었습니다. 대응 규칙을 코드 안에 두면 나중에 규칙 하나를 바꿔도 스크립트만 다시 돌리면 됩니다.

## 이 장에서 배울 것

- 단원 이름의 출처와 "이름 (n학기)" 규칙
- (학년, 학기, 성취기준) → 단원 대응 규칙을 코드로 적기
- 원본 라벨과 실제 문항이 다를 때 판단하는 법 (confidence: medium)
- 단원 SQL 생성기와 DB 제약 고치기

## 단원 이름: 학기마다 6개, 모두 48개

단원 이름은 `docs/초등_단원목록_2022.md` 에 학기별로 적어 둔 목록을 씁니다. 형식은 단순합니다.

```markdown
### 3학년 1학기

1. 덧셈과 뺄셈
2. 평면도형
3. 나눗셈
...
```

문제는 **이름이 겹친다**는 것입니다. 3학년 1학기와 2학기에 모두 "곱셈", "나눗셈"이 있고, 6학년 1·2학기에 모두 "분수의 나눗셈", "소수의 나눗셈"이 있습니다. DB 의 `units` 표는 단원 이름이 겹치면 안 되도록(`name_ko unique`) 만들어져 있습니다. 그래서 초등 단원은 모두 **"이름 (n학기)"** 로 씁니다. 학생 화면에서도 학기가 보여 고르기 쉽습니다.

```python
def read_unit_names(path: Path = LIST_MD) -> dict[tuple[int, int], list[str]]:
    """'### 3학년 1학기' 아래 '1. 덧셈과 뺄셈' 형식 -> {(3,1): [6개]}. 괄호 보충 설명은 뗀다."""
    out: dict[tuple[int, int], list[str]] = {}
    cur = None
    for line in path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^###\s*(\d)학년\s*(\d)학기", line.strip())
        if m:
            cur = (int(m.group(1)), int(m.group(2)))
            out[cur] = []
            continue
        m = re.match(r"^\d+\.\s*(.+?)\s*$", line.strip())
        if cur and m:
            out[cur].append(re.sub(r"\s*\(.*?\)\s*$", "", m.group(1)).strip())
    return out


def build_units(names: dict[tuple[int, int], list[str]]) -> list[dict]:
    units, n = [], 0
    for g in (3, 4, 5, 6):
        for s in (1, 2):
            lst = names[(g, s)]
            if len(lst) != 6:
                raise SystemExit(f"[오류] {g}학년 {s}학기 단원이 {len(lst)}개입니다 (6개여야 함).")
            for name in lst:
                n += 1
                units.append({"id": f"E{n:02d}", "name": f"{name} ({s}학기)", "grade": g, "semester": s})
    return units
```

**핵심 설명**

- 단원 id 는 `E01`~`E48` 입니다. 기존 규칙(고등 `U`, 중학교 `M`)에 초등 `E` 를 더했습니다. id 는 한 번 정하면 바꾸지 않습니다. 학생 풀이 기록이 id 로 남기 때문입니다.
- 목록에 "원의 둘레와 넓이 (원의 넓이)" 처럼 괄호 보충 설명이 있어 `re.sub(r"\s*\(.*?\)\s*$", …)` 로 뗍니다. 그 뒤에 학기 괄호를 붙입니다.
- 학기마다 단원이 정확히 6개가 아니면 **바로 멈춥니다**(`SystemExit`). 목록 파일을 잘못 고쳤을 때 엉뚱한 id 가 매겨지는 것을 막습니다.

## 대응 규칙을 코드로 적기

07-1 의 조사 결과(109개 조합)를 보고, 학기마다 "몇 번째 단원에 어떤 코드가 들어가는지"를 사전으로 적었습니다.

```python
# (학년, 학기, 2022 성취기준 코드) -> 그 학기 단원 번호(1~6)
RULES: dict[tuple[int, int], dict[int, list[str]]] = {
    (3, 1): {1: ["4수01-03"], 2: ["4수03-01", "4수03-02", "4수03-09", "4수03-10"], 3: ["4수01-05", "4수01-06"],
             4: ["4수01-04"], 5: ["4수03-13", "4수03-14", "4수03-15", "4수03-16"],
             6: ["4수01-09", "4수01-11", "4수01-12", "4수01-14"]},
    (3, 2): {1: ["4수01-04", "4수01-08"], 2: ["4수01-05", "4수01-06"], 3: ["4수03-06", "4수03-07"],
             ...
}
```

읽는 법: `(3, 1)` 은 3학년 1학기, `1: ["4수01-03"]` 은 "1번 단원(덧셈과 뺄셈)에 `4수01-03`(세 자리 수의 덧셈과 뺄셈)이 들어간다"는 뜻입니다.

이 규칙으로 CSV 를 만드는 함수는 다음과 같습니다.

```python
def map_rows(units: list[dict], counts: Counter | None = None) -> list[dict]:
    by_pos = {(u["grade"], u["semester"], i % 6 + 1): u for i, u in enumerate(units)}
    rows, seen = [], set()
    for (g, s), table in RULES.items():
        for idx, codes in table.items():
            u = by_pos[(g, s, idx)]
            for code in codes:
                key = (g, s, code)
                if key in seen:
                    raise SystemExit(f"[오류] 대응표에 같은 열쇠가 두 번: {key}")
                seen.add(key)
                rows.append({"grade_code": f"e{g}", "semester": f"{s}학기", "code_2022": code,
                             "problem_count": (counts or {}).get(key, ""), "unit_id": u["id"], "unit_name": u["name"],
                             "confidence": "medium" if key in MEDIUM else "high", "note": MEDIUM.get(key, "")})
    return sorted(rows, key=lambda r: (r["grade_code"], r["semester"], r["code_2022"]))
```

**핵심 설명**

- `by_pos` 는 "(학년, 학기, 몇 번째)"로 단원을 찾는 사전입니다. 단원이 학기마다 6개씩 순서대로 있으므로 `i % 6 + 1` 이 학기 안 순서가 됩니다.
- 같은 열쇠를 두 단원에 넣는 실수를 하면 바로 멈춥니다. 규칙을 손으로 적을 때 가장 흔한 실수입니다.
- `--count` 를 주면 실제 라벨을 읽어 `problem_count` 를 채우고, **대응표에 없는 조합이 있는지** 출력합니다. 처음 실행 결과는 다음과 같았습니다.

```
단원 48개 -> configs\curriculum_units.yaml
대응표 109줄 (medium 4) -> configs\elementary_unit_map.csv
라벨 문항 8052개, 대응표에 없는 (학년,학기,코드): 0개
```

"없는 조합 0개"가 이 스크립트가 끝났다는 기준입니다.

## 라벨과 실제 문항이 다를 때: medium 4개

대부분의 코드는 단원이 분명했지만, 네 개는 라벨만 보고 정할 수 없었습니다. 이럴 때는 **그 코드가 붙은 실제 문항 몇 개를 열어 봅니다.**

```python
MEDIUM = {(5, 1, "6수01-12"): "분수와 소수의 관계: 2015 교과서 5-1 '약분과 통분' 끝부분에서 다룸",
          (4, 1, "6수03-02"): "라벨은 선대칭(6수03-02)이나 실제 문항은 밀기·뒤집기 무늬 -> 평면도형의 이동",
          (5, 2, "6수01-15"): "라벨은 소수의 나눗셈이나 실제 문항은 소수 곱셈의 어림 -> 소수의 곱셈",
          (6, 1, "4수04-01"): "그림그래프 복습 문항 -> 여러 가지 그래프"}
```

예를 들어 4학년 1학기에 붙은 `6수03-02`(선대칭도형, 5학년 내용) 44문항을 열어 보니 실제로는 "모양을 오른쪽으로 뒤집고 아래쪽으로 밀어서 만든 무늬" 같은 문제였습니다. 라벨이 틀렸고, 실제 내용은 4학년 1학기 "평면도형의 이동"입니다. 이런 판단은 `note` 열에 근거를 남겨 두었습니다. 나중에 다른 선생님이 대응표를 보고 왜 그렇게 정했는지 알 수 있게 하기 위해서입니다.

## YAML 에 넣기: 자동 생성 구역

단원 정보의 단일 출처는 `configs/curriculum_units.yaml` 입니다(06장). 초등 단원 48개를 손으로 넣는 대신, 스크립트가 **표시된 구역만** 다시 씁니다.

```python
BEGIN, END = "  # ---- 초등 단원 (자동 생성: scripts/23_elementary_units.py) ----", "  # ---- 초등 단원 끝 ----"

def write_yaml(units: list[dict], path: Path = YAML) -> None:
    text = path.read_text(encoding="utf-8")
    block = yaml_block(units)
    if BEGIN in text:
        text = re.sub(re.escape(BEGIN) + r".*?" + re.escape(END), lambda _: block, text, flags=re.S)
    else:
        text = text.rstrip("\n") + "\n" + block + "\n"
    path.write_text(text, encoding="utf-8")
```

**핵심 설명**: 처음 실행하면 파일 끝에 구역을 붙이고, 다음부터는 그 구역만 바꿉니다. 고등·중학교 단원(손으로 관리)은 건드리지 않습니다. `re.sub` 의 바꿀 값에 문자열 대신 `lambda _: block` 을 준 것은, 블록 안의 백슬래시가 정규식 치환 문법으로 해석되지 않게 하기 위해서입니다.

영역(카드)은 학년마다 하나씩 4개를 YAML 의 `areas` 에 직접 더했습니다.

```yaml
areas:
  ...
  - {id: middle, name: "중학교 복습", sort_order: 5}
  - {id: e3, name: "초등 3학년", sort_order: 6}
  - {id: e4, name: "초등 4학년", sort_order: 7}
  - {id: e5, name: "초등 5학년", sort_order: 8}
  - {id: e6, name: "초등 6학년", sort_order: 9}
```

## 단원 SQL 생성기와 DB 제약

YAML 을 고친 뒤에는 `scripts/gen_seed_units.py` 로 `db/002_seed_units.sql` 을 다시 만듭니다(06장). 생성기는 만들기 전에 YAML 을 검사하는데, 이 검사가 고등 42 + 중학교 35 로 고정되어 있었습니다. 초등을 받도록 넓혔습니다.

```python
EXPECTED = {"high": 42, "middle": 35, "elementary": 48}
PREFIX = {"high": "U", "middle": "M", "elementary": "E"}
ELEM_AREAS = ("e3", "e4", "e5", "e6")
...
        if lv == "elementary" and (len(u["areas"]) != 1 or u["areas"][0] not in ELEM_AREAS):
            raise SystemExit(f"[오류] {u['name']}: 초등 단원의 영역은 e3~e6 중 하나여야 합니다.")
        if lv != "elementary" and any(a in ELEM_AREAS for a in u["areas"]):
            raise SystemExit(f"[오류] {u['name']}: 중·고등 단원에 초등 영역을 넣을 수 없습니다.")
```

그리고 DB 쪽에도 걸림돌이 하나 있었습니다. `units` 표의 `level` 열에 다음 제약이 있었습니다.

```sql
check (level in ('high', 'middle'))
```

이 상태로 초등 단원을 넣으면 DB 가 거부합니다. 생성기가 SQL 맨 앞에 제약을 바꾸는 문장을 넣도록 했습니다.

```sql
-- 단원 level 에 초등(elementary) 허용 (이미 만든 DB 도 여러 번 실행해도 안전)
alter table units drop constraint if exists units_level_check;
alter table units add constraint units_level_check check (level in ('high', 'middle', 'elementary'));
```

`drop constraint if exists` 다음 `add constraint` 순서라서 여러 번 실행해도 안전합니다. 새로 DB 를 만드는 사람을 위해 `db/001_schema.sql` 의 같은 제약도 함께 고쳤습니다.

## 테스트

이 쪽의 결과는 다음 테스트로 지킵니다(`tests/test_elementary.py`).

```python
def test_48_units_12_per_grade_with_semester(self):
    self.assertEqual([u["id"] for u in ELEM_UNITS], [f"E{i:02d}" for i in range(1, 49)])
    per = Counter(u["areas"][0] for u in ELEM_UNITS)
    self.assertEqual(per, {"e3": 12, "e4": 12, "e5": 12, "e6": 12})

def test_unit_map_rows_match_grade_and_semester(self):
    ...
    for r in rows:
        u = by_id[r["unit_id"]]
        self.assertEqual(u["areas"], [r["grade_code"]], r)           # 3학년 코드는 3학년 단원으로
        self.assertTrue(u["name"].endswith(f"({r['semester']})"), r)  # 1학기 코드는 1학기 단원으로
```

두 번째 테스트가 중요합니다. 대응 규칙을 손으로 적다가 3학년 코드를 4학년 단원에 넣거나, 1학기 코드를 2학기 단원에 넣는 실수를 하면 이 테스트가 잡습니다.

## 직접 해 보기

```powershell
python scripts\23_elementary_units.py --count     # 단원·대응표 생성 + 빠진 조합 확인
python scripts\gen_seed_units.py                  # db\002_seed_units.sql 재생성
python -m unittest tests.test_elementary          # 테스트
```

`db\002_seed_units.sql` 은 Supabase SQL Editor 에서 실행합니다(12장).
