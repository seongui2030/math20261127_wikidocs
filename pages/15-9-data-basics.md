이 앱은 데이터를 **세 가지 그릇**에 나누어 담습니다. 앞의 장들에서 `aihub_A_fixed.jsonl`, `questions` 표, `figures` 버킷이라는 말이 계속 나왔지만, 그 그릇들이 각각 무엇이고 왜 나누어 쓰는지는 따로 설명하지 않았습니다. 이 쪽에서 데이터베이스를 처음 배우는 사람도 따라올 수 있게 정리합니다. 비유는 쉽게 들되, **용어는 교과서와 현장에서 쓰는 정확한 말**을 씁니다.

| 그릇 | 정확한 이름 | 이 앱에서 담는 것 | 비유 |
|---|---|---|---|
| 글자 파일 | **JSON**, **JSONL** | 문항 파일(`aihub_A_fixed.jsonl` 5,555줄 등), AI Hub 원본 라벨, API 가 주고받는 데이터 | 규칙대로 쓴 메모장 |
| 표 | **관계형 데이터베이스**(PostgreSQL) | 단원·문항·명단·풀이 기록·학사 일정 | 규칙을 스스로 지키는 엑셀 |
| 파일 보관소 | **객체 저장소**(Supabase Storage) | 문항 그림 PNG | 번호표가 붙은 사물함 |

- 손으로 해 보는 실습(설치 없이 Python 만으로)은 2권 10-10 에 있습니다. 실습 파일 `data-basics.zip`.

## 이 쪽에서 배울 것

- JSON 의 값 6종류와 문법 규칙, 직렬화·역직렬화
- JSONL 이 무엇이고 문항 파일에 왜 JSONL 을 쓰는지
- 관계형 데이터베이스의 표·행·열·스키마, 기본 키·외래 키·제약 조건, SQL
- Supabase 가 표를 웹 주소로 열어 주는 방식(PostgREST)과, 그 응답이 다시 JSON 이 되는 흐름
- Storage 의 버킷·객체·경로, 그림을 데이터베이스에 넣지 않고 **경로만** 넣는 까닭

## 다룰 소스코드

앱 저장소(`math20261127`) 기준 경로입니다.

- `db/001_schema.sql` — `units`, `unit_areas`, `questions` 표 정의
- `scripts/06_load_supabase.py` — JSONL 을 읽어 `questions` 표에 넣기(`read_rows`, `post_rows`)
- `app/store.py` — Supabase 에서 표 읽기(`get`, `exceptions`)
- `app/images.py` — Storage 에서 그림 받기(`_fetch`)


## 0. 한눈에 보기: 이 앱의 데이터 흐름

```text
 AI Hub 원본                    내 PC                           Supabase
 ───────────                    ─────                           ────────
 문항마다 라벨 JSON 1개  ──04──▶  aihub_A_fixed.jsonl ──06──▶  [데이터베이스] questions 표
 (S3_중등_1_000630.json)          (한 줄 = 문항 1개)              (한 행 = 문항 1개)
                                                                    │ figure_path = 'aihub/b/m1_000630_1.png'
 문항 그림 PNG          ──22──▶  figures/m1_000630_1.png ─올리기─▶ [Storage] figures 버킷
                                                                    │
 학생 화면  ◀── app/store.py: 표를 JSON 으로 받음 ──────────────────┘
            ◀── app/images.py: FIGURE_BASE_URL + figure_path 로 그림 받음
```

세 그릇은 서로 **이어져** 있습니다. JSONL 한 줄이 표의 한 행이 되고, 표의 `figure_path` 칸에 적힌 글자가 Storage 속 그림의 위치를 가리킵니다.


## 1. JSON: 규칙대로 쓴 데이터 한 덩어리

### 1-1. 정의

**JSON**(JavaScript Object Notation, 제이슨)은 데이터를 **글자(텍스트)** 로 적는 국제 표준 형식입니다(RFC 8259, ECMA-404). 이름에 JavaScript 가 들어 있지만 파이썬·자바 등 거의 모든 언어가 읽고 씁니다. 메모장으로 열어 사람이 읽을 수 있고, 프로그램도 정확히 읽을 수 있는 것이 장점입니다.

단원 하나를 JSON 으로 쓰면 이렇습니다.

```json
{"unit_id": "M23", "name_ko": "삼각형의 작도", "keywords": ["작도", "삼각형"], "pilot": true, "sort_order": 23, "memo": null}
```

### 1-2. 값의 종류는 여섯 가지뿐

| JSON 값 | 쓰는 모양 | 파이썬에서 | 위 예에서 |
|---|---|---|---|
| **객체**(object) | `{"이름": 값, …}` | `dict` | 전체 |
| **배열**(array) | `[값, 값, …]` | `list` | `keywords` |
| **문자열**(string) | `"…"` (큰따옴표) | `str` | `"M23"` |
| **수**(number) | `23`, `3.14`, `-1e3` | `int` 또는 `float` | `23` |
| **참·거짓**(boolean) | `true`, `false` | `True`, `False` | `pilot` |
| **null** | `null` | `None` | `memo` |

객체의 `"이름"` 부분을 **키**(key), 오른쪽을 **값**(value)이라 합니다. 객체 안에 배열, 배열 안에 객체처럼 **겹쳐 넣을 수**(중첩) 있습니다.

### 1-3. 문법 규칙 (자주 틀리는 곳)

- 키와 문자열은 **큰따옴표**만. `{'unit_id': 'M23'}` 은 JSON 이 아닙니다(파이썬 dict 를 그대로 출력한 모양이라 자주 헷갈립니다).
- 마지막 값 뒤에 **쉼표를 붙이지 않습니다.** `{"a": 1,}` 은 오류.
- **주석이 없습니다.** `// 설명` 이나 `# 설명` 을 넣을 수 없습니다.
- 글자 인코딩은 **UTF-8**.

### 1-4. 직렬화와 역직렬화

```python
import json
data = json.loads(text)                      # JSON 텍스트 -> 파이썬 값  (역직렬화, deserialization)
text = json.dumps(data, ensure_ascii=False)  # 파이썬 값 -> JSON 텍스트  (직렬화, serialization)
```

**직렬화**는 프로그램 속 값을 파일에 쓰거나 네트워크로 보낼 수 있게 **한 줄의 글자로 펴는 것**, **역직렬화**는 그 반대입니다. `ensure_ascii=False` 를 빼면 한글이 `"작도"` 처럼 바뀌어 저장됩니다. 틀린 것은 아니지만 사람이 읽기 어렵고 파일도 커져서, 이 앱의 스크립트는 모두 `ensure_ascii=False` 를 씁니다.

### 1-5. 이 앱에서 JSON 이 쓰이는 곳

- **AI Hub 원본 라벨**: 문항 하나마다 JSON 파일 하나(`S3_중등_1_000630.json`).
- **API 가 주고받는 데이터**: 나이스 급식·학사일정 응답(15-7, 15-8), Supabase 의 응답(아래 4절)이 모두 JSON 입니다.
- **데이터베이스 안의 JSON 칸**: `questions.choices`(선택지 배열), `questions.source_meta`(원본 정보) — 3-7 에서 다룹니다.


## 2. JSONL: 한 줄에 JSON 하나

### 2-1. 정의

**JSONL**(JSON Lines)은 **한 줄에 JSON 값 하나**씩 적고 줄바꿈으로 구분한 파일 형식입니다. 확장자는 `.jsonl` 입니다. 이 앱의 문항 파일이 이 형식입니다. 실제 파일 `aihub_B_sel.jsonl` 의 한 줄(줄여 옮김)입니다.

```json
{"source": "aihub", "source_ref": "S3_중등_1_000630", "grade_code": "m1", "unit_id": "M23", "difficulty": "mid", "qtype": "multiple_choice", "stem_md": "오른쪽 그림은 여러 가지 크기의 정삼각형을 작도한 것이다. …", "choices": ["① 세 변의 길이가 주어지면 삼각형은 하나로 정해진다.", "…"], "answer": "4", "figure_path": "aihub/b/m1_000630_1.png", "verified": false, "status": "draft", "source_meta": {"dataset": "aihub-71859", "standard_2022": "[9수03-03] 삼각형을 작도하고, …", "…": "…"}}
```

> **주의**: JSONL 파일 **전체**는 JSON 이 아닙니다. 줄마다 따로 JSON 이므로, 파일 전체를 `json.loads` 로 읽으면 두 번째 줄에서 `Extra data` 오류가 납니다. 반대로 한 줄 한 줄은 완전한 JSON 입니다.

### 2-2. 문항 파일에 JSONL 을 쓰는 까닭

문항 5,555개를 JSON 배열 하나(`[{…}, {…}, …]`)로 저장할 수도 있습니다. 그런데도 JSONL 을 쓰는 까닭은 다음과 같습니다.

| 까닭 | JSON 배열 하나라면 | JSONL 이라면 |
|---|---|---|
| 큰 파일 읽기 | 파일 전체를 한 번에 메모리에 올려야 함 | 한 줄씩 읽고 버림 |
| 고장 난 문항 | 쉼표 하나만 틀려도 파일 전체를 못 읽음 | 그 줄만 건너뛰고 나머지는 읽음 |
| 문항 더하기 | 끝의 `]` 를 지우고 다시 써야 함 | 파일 끝에 한 줄 덧붙이면 끝 |
| 개수 세기 | 읽어서 세야 함 | **줄 수 = 문항 수** |
| git 비교 | 한 문항을 고쳐도 비교가 어지러움 | 고친 문항의 **그 줄**만 바뀜 |

줄 수가 곧 문항 수라서, 이 앱의 보고서들은 줄 수로 개수를 확인했습니다.

```text
PS> (Get-Content data\aihub_normalized\aihub_A_fixed.jsonl | Measure-Object -Line).Lines
5555
```

### 2-3. 코드: 한 줄씩 읽고, 고장 난 줄은 표시만

`scripts/06_load_supabase.py` 의 `read_rows` 입니다.

```python
def read_rows(paths: list[Path], limit: int | None):
    n = 0
    for p in paths:
        with p.open(encoding="utf-8") as f:
            for ln, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue
                try:
                    yield p, ln, json.loads(line)
                except json.JSONDecodeError:
                    yield p, ln, None
                n += 1
                if limit and n >= limit:
                    return
```

- `for ln, line in enumerate(f, 1)`: 파일을 **한 줄씩** 읽습니다. `ln` 은 1부터 세는 줄 번호입니다.
- `yield`: 읽은 문항을 목록에 모아 두지 않고 **하나씩 내보냅니다**(제너레이터). 파일이 아무리 커도 메모리를 조금만 씁니다.
- 고장 난 줄은 멈추지 않고 `None` 을 내보냅니다. 부르는 쪽이 "몇 번째 줄이 고장"이라고 보고서에 적고 나머지를 계속 처리합니다. 15-8 의 학사일정에서 "잘못된 날짜 한 행 때문에 전체가 멈추지 않게" 한 것과 같은 생각입니다.


## 3. 관계형 데이터베이스: 규칙을 스스로 지키는 표

### 3-1. 표·행·열·스키마

**데이터베이스**(database)는 데이터를 정해진 구조로 모아 두고, 여러 사람·프로그램이 동시에 안전하게 읽고 쓰게 해 주는 시스템입니다. 그중 **관계형 데이터베이스**(relational database)는 데이터를 **표** 모양으로 저장합니다. Supabase 가 쓰는 **PostgreSQL**(포스트그레스큐엘)이 대표적인 관계형 데이터베이스입니다.

| 정확한 용어 | 영어 | 뜻 | 이 앱의 예 |
|---|---|---|---|
| 표(테이블) | table (이론에서는 relation) | 같은 종류의 데이터 모음 | `units`, `questions` |
| 행 | row (record, tuple) | 데이터 한 건 | 문항 하나 |
| 열 | column (attribute) | 모든 행이 가지는 항목 | `unit_id`, `answer` |
| 자료형 | data type | 그 열에 들어갈 값의 종류 | `text`, `smallint`, `boolean`, `date` |
| 스키마 | schema | 표들의 구조(열·자료형·규칙)를 정한 설계 | `db/001_schema.sql` |

엑셀 시트와 비슷해 보이지만 결정적인 차이가 있습니다. 엑셀은 아무 칸에나 아무 값을 넣을 수 있지만, 데이터베이스는 **스키마에 적은 규칙을 어기는 값을 거부**합니다. 이 앱의 단원 표를 만든 SQL 입니다.

```sql
create table if not exists units (
  unit_id     text primary key,            -- U01~U42(고등), M01~M35(중학교), E01~E48(초등). 바뀌지 않는 식별자
  name_ko     text not null unique,
  keywords    text[] not null default '{}',-- 04_tag_curriculum_meta.py 키워드 (1차 태깅용)
  sort_order  smallint not null
);
```

한 줄씩 읽으면: `units` 표를 만든다(이미 있으면 그대로). 열은 넷. `unit_id` 는 글자이고 **기본 키**, `name_ko` 는 글자이고 **비어 있으면 안 되고 겹치면 안 됨**, `keywords` 는 글자 **배열**이고 없으면 빈 배열, `sort_order` 는 작은 정수이고 비어 있으면 안 됨.

### 3-2. 기본 키: 행마다 하나뿐인 이름표

**기본 키**(primary key)는 표에서 **행 하나를 정확히 가리키는 열**입니다. 두 가지가 보장됩니다: 값이 **겹치지 않고**(unique), **비어 있지 않습니다**(not null). 학교에서 이름은 같은 학생이 있을 수 있지만 학번은 하나뿐인 것과 같습니다.

- `units.unit_id`: `'M23'` 이라고 하면 단원 하나가 정해집니다.
- **합성 기본 키**(composite key): 열 두 개를 합쳐야 하나로 정해지는 경우입니다.

```sql
create table if not exists unit_areas (
  unit_id     text not null references units(unit_id) on delete cascade,
  area_id     text not null references areas(area_id) on delete cascade,
  sort_order  smallint not null,           -- 영역 안에서의 표시 순서
  primary key (unit_id, area_id)
);
```

한 단원이 여러 영역에 들어갈 수 있으므로 `unit_id` 만으로는 겹칩니다. `(unit_id, area_id)` 짝이 겹치지 않게 합니다.

- `questions` 는 `id uuid primary key default gen_random_uuid()` 로, 데이터베이스가 만든 **무작위 번호**(UUID)를 기본 키로 씁니다. 이런 키를 **대리 키**(surrogate key)라 합니다. 원본 기준의 이름표 `(source, source_ref)` 에는 `unique` 를 따로 걸어, 같은 원본 문항이 두 번 들어가지 않게 합니다(이런 키를 **자연 키**라 합니다). 아래 4-3 의 "다시 넣어도 겹치지 않게"가 이 `unique` 덕분입니다.

### 3-3. 외래 키: 다른 표를 가리키는 열

**외래 키**(foreign key)는 **다른 표의 기본 키를 가리키는 열**입니다. `unit_areas.unit_id references units(unit_id)` 는 "여기에 적는 단원 번호는 `units` 표에 **실제로 있는** 단원이어야 한다"는 뜻입니다. 없는 단원 `M99` 를 적으면 데이터베이스가 거부합니다. 이 성질을 **참조 무결성**(referential integrity)이라 합니다.

`on delete cascade` 는 가리키던 단원이 지워지면 이 행도 **함께 지운다**는 규칙입니다. 이렇게 하면 "없는 단원을 가리키는 행"이 남지 않습니다.

**관계형**이라는 이름은 이렇게 **표와 표가 키로 관계를 맺는** 데서 왔습니다. 정보를 한 표에 몰아 넣지 않고 나누어 둔 뒤 필요할 때 이어 봅니다. 단원 이름을 문항 5,555개마다 적지 않고 `unit_id` 만 적어 두면, 단원 이름을 고칠 때 `units` 표의 한 행만 고치면 됩니다. 같은 정보를 여러 곳에 두지 않도록 표를 나누는 설계를 **정규화**(normalization)라 합니다.

### 3-4. 제약 조건: 데이터베이스가 지키는 규칙

**제약 조건**(constraint)은 표에 들어갈 수 있는 값을 제한하는 규칙입니다. `questions` 표에서 골라 봅니다.

```sql
  grade_code        text not null check (grade_code in ('e3','e4','e5','e6','m1','m2','m3','h1','h2','h3')),
  unit_id           text references units(unit_id),    -- 태깅 전에는 null
  difficulty        difficulty,                        -- 태깅 전에는 null
  ...
  unique (source, source_ref),

  -- 객관식은 선택지가 있어야 함
  check (qtype <> 'multiple_choice' or jsonb_array_length(choices) >= 2),

  -- 게시(published) 조건: 단원·난이도 태깅 + 검증 + 이용 허락 확인
  check (
    status <> 'published'
    or (unit_id is not null and difficulty is not null
        and verified and rights_status = 'cleared'
        and solution_md is not null)
  )
```

| 제약 조건 | 뜻 | 위의 예 |
|---|---|---|
| `not null` | 비울 수 없음 | `grade_code` |
| `unique` | 겹칠 수 없음 | `(source, source_ref)` |
| `check (조건)` | 조건이 참이어야 함 | 학년 코드는 10개 중 하나 |
| `references` | 다른 표에 있는 값만 | `unit_id` |
| `default` | 안 주면 넣을 값 | `verified ... default false` |
| 열거형(enum) | 정해 둔 값만 받는 자료형 | `difficulty` 형은 `'low','mid','high'` 만 |

마지막 `check` 는 "**게시**(published)하려면 단원·난이도·검증·이용 허락·해설이 모두 갖춰져야 한다"는 규칙입니다. 프로그램 코드에 실수가 있어도 해설 없는 문항이 학생에게 공개되는 일을 **데이터베이스가 막아 줍니다.** 규칙을 코드에만 두지 않고 데이터베이스에도 두는 까닭입니다.

### 3-5. SQL: 데이터베이스에 말을 거는 언어

**SQL**(Structured Query Language)은 관계형 데이터베이스를 다루는 표준 언어입니다. 두 무리로 나뉩니다.

| 무리 | 하는 일 | 명령 |
|---|---|---|
| **DDL**(데이터 정의어) | 표의 구조를 만들고 바꿈 | `create table`, `alter table`, `drop table` |
| **DML**(데이터 조작어) | 행을 읽고 쓰기 | `select`, `insert`, `update`, `delete` |

이 앱의 `db/001~011` SQL 파일은 대부분 DDL 이고, 사용자가 Supabase SQL Editor 에서 실행했습니다. 단원별로 게시된 문항 수를 세는 DML 예입니다.

```sql
select u.unit_id, u.name_ko, count(q.id) as published
from units u
left join questions q on q.unit_id = u.unit_id and q.status = 'published'
group by u.unit_id, u.name_ko, u.sort_order
order by u.sort_order;
```

- `select … from units u`: `units` 표에서 고른다(`u` 는 짧은 별명).
- `left join questions q on …`: 문항 표를 **단원 번호로 잇는다**(**조인**, join). `left` 는 문항이 하나도 없는 단원도 결과에 남긴다는 뜻.
- `group by`: 단원별로 **묶어서** `count` 로 센다.

**UPSERT**: "있으면 고치고, 없으면 넣는다"는 뜻의 줄임말입니다. PostgreSQL 에서는 `insert … on conflict (열) do update …` 로 씁니다. 문항을 고쳐 다시 올릴 때 이 방식이 쓰입니다(4-3).

### 3-6. 인덱스: 찾아보기

```sql
create index if not exists idx_questions_pick
  on questions (unit_id, difficulty) where status = 'published';
```

**인덱스**(index)는 책 뒤의 찾아보기처럼, 특정 열로 빨리 찾게 해 주는 보조 구조입니다. 학생이 "M23 단원 중 난이도 문제"를 받을 때마다 문항 전체를 훑지 않도록, 게시된 문항의 `(unit_id, difficulty)` 에 인덱스를 둡니다.

### 3-7. 데이터베이스 안의 JSON: `jsonb` 와 배열

```sql
  source_meta       jsonb not null default '{}'::jsonb,-- 원본 메타(ai_hub_meta 등)
  choices           jsonb not null default '[]'::jsonb,-- ["①...", "②..."]  객관식만
  accepted_answers  text[] not null default '{}',      -- 동치 표기 허용 목록
```

PostgreSQL 은 칸 하나에 JSON 을 통째로 넣는 **`jsonb`** 자료형(이진 JSON)과 **배열** 자료형(`text[]`)을 지원합니다. 원본마다 항목이 제각각인 `source_meta` 나, 개수가 문항마다 다른 `choices` 는 열을 하나하나 만들기보다 `jsonb` 한 칸에 담는 편이 알맞습니다.

> **기준**: 검색·정렬·규칙 검사에 쓰는 값(`unit_id`, `difficulty`, `status`)은 **열**로, 그대로 보여 주거나 가끔 참고하는 값(`choices`, `source_meta`)은 **`jsonb`** 로. 모든 것을 `jsonb` 에 넣으면 3-4 의 제약 조건을 걸기 어렵습니다.


## 4. Supabase: 표를 웹 주소로 열어 주는 서비스

### 4-1. Supabase 의 구성

**Supabase** 는 PostgreSQL 데이터베이스를 중심으로 몇 가지 기능을 묶은 클라우드 서비스입니다. 이 앱이 쓰는 것은 셋입니다.

| 기능 | 하는 일 | 이 앱 |
|---|---|---|
| Database | PostgreSQL 데이터베이스 | 모든 표 |
| **PostgREST**(REST API) | 표를 **웹 주소**로 읽고 쓰게 해 줌 | `app/store.py`, `06_load_supabase.py` |
| Storage | 파일 보관소 | 문항 그림 |

(로그인은 이 앱이 구글 로그인과 허용 명단으로 따로 처리합니다.)

### 4-2. 읽기: 주소가 곧 질의

PostgREST 는 표마다 `https://<프로젝트>.supabase.co/rest/v1/<표 이름>` 주소를 만들어 줍니다. 조건은 주소 뒤에 붙입니다. `app/store.py` 의 학사 일정 읽기입니다.

```python
    def exceptions(self) -> set[str]:
        """앱을 쓰지 않는 날. 'info'(표시만, db/011)는 수업하는 날이라 뺀다. 010 전(kind 열 없음)이면 모든 날."""
        try:
            rows = self.get_all("calendar_exceptions?select=exception_date&kind=neq.info&order=exception_date.asc")
```

이 주소는 다음 SQL 과 같은 뜻입니다.

```sql
select exception_date from calendar_exceptions where kind <> 'info' order by exception_date asc;
```

| 주소에 붙이는 것 | SQL 에서 | 뜻 |
|---|---|---|
| `select=a,b` | `select a, b` | 고를 열 |
| `kind=eq.exam` | `where kind = 'exam'` | 같다(equal) |
| `kind=neq.info` | `where kind <> 'info'` | 같지 않다(not equal) |
| `exception_date=gte.2026-03-01` | `where exception_date >= '2026-03-01'` | 크거나 같다 |
| `order=exception_date.asc` | `order by exception_date asc` | 정렬 |
| `limit=1000&offset=1000` | `limit 1000 offset 1000` | 1000개씩 끊어 읽기 |

응답은 **JSON 배열**입니다. 표의 한 행이 JSON 객체 하나가 됩니다.

```json
[{"exception_date": "2026-03-01"}, {"exception_date": "2026-03-02"}, …]
```

즉 **표 → JSON → 파이썬 `list[dict]`** 순서로 바뀌어 앱에 들어옵니다. `get` 이 이 일을 합니다.

```python
    def get(self, path: str) -> list:
        """한 번 조회(최대 1000행)."""
        status, data = self.http("GET", self._url(path), self._headers())
        if status != 200 or not isinstance(data, list):
            ...
            raise StoreError(f"조회 실패({status}): {path.split('?')[0]}")
        return data
```

한 번에 최대 1000행이라서, 그보다 많을 수 있는 표는 `get_all` 이 `limit`·`offset` 으로 끝까지 나누어 읽습니다.

### 4-3. 쓰기: JSONL 한 줄 → JSON → 표의 한 행

`06_load_supabase.py` 의 `post_rows` 가 문항을 올리는 부분입니다.

```python
    def post_rows(self, rows: list[dict], refresh: bool, retries: int = 3) -> None:
        prefer = "resolution=merge-duplicates,return=minimal" if refresh else "resolution=ignore-duplicates,return=minimal"
        qs = urllib.parse.urlencode({"on_conflict": "source,source_ref"})
        req_url = f"{self.base}/{TABLE}?{qs}"
        data = json.dumps(rows, ensure_ascii=False).encode("utf-8")
```

- JSONL 에서 읽은 문항 여러 개(`rows`)를 **JSON 배열 하나로 직렬화**해서 `POST` 로 보냅니다.
- `on_conflict=source,source_ref`: 3-2 의 `unique (source, source_ref)` 로 **겹침을 판단**합니다.
- `Prefer: resolution=merge-duplicates`(`--refresh` 를 줄 때): 이미 있으면 **고칩니다**. 3-5 의 UPSERT 입니다. 주지 않으면 `ignore-duplicates`: 이미 있는 문항은 **건드리지 않고** 새 문항만 넣습니다.

그래서 같은 JSONL 파일로 06 을 여러 번 실행해도 문항이 두 번 들어가지 않습니다. 10-3 의 명단 올리기(`allowed_users?on_conflict=email`)도 같은 방식이라, 같은 CSV 를 두 번 올려도 줄이 늘지 않습니다.

### 4-4. 열쇠와 행 수준 보안

PostgREST 에 요청할 때는 열쇠(API key)를 함께 보냅니다. **Secret key**(예전 이름 service_role key)는 모든 표를 읽고 쓸 수 있는 **관리자 열쇠**라서 서버(Space 의 Secret)에만 두고, 코드·책·대화창에 절대 적지 않습니다. 이 앱의 표들은 `alter table … enable row level security` 로 **행 수준 보안**(RLS, Row Level Security)을 켜 두어, 관리자 열쇠가 아닌 요청은 정해진 행만 볼 수 있게 했습니다.


## 5. Storage: 그림은 사물함에, 표에는 번호표만

### 5-1. 버킷·객체·경로

**Storage** 는 그림·PDF 같은 **파일을 보관하는 곳**입니다. 이런 저장소를 **객체 저장소**(object storage)라 합니다.

| 용어 | 뜻 | 이 앱 |
|---|---|---|
| **버킷**(bucket) | 파일을 담는 큰 통. 공개/비공개를 정함 | `figures` (공개) |
| **객체**(object) | 저장된 파일 하나 | 그림 한 장 |
| **경로**(path, key) | 버킷 안에서 객체의 이름 | `aihub/b/m1_000630_1.png` |

경로의 `/` 는 폴더처럼 보이지만, 실제로는 **이름의 일부**입니다(탐색기 화면은 보기 좋게 폴더처럼 묶어 보여 줄 뿐). 공개 버킷의 객체는 다음 주소로 누구나 받을 수 있습니다.

```text
https://<프로젝트>.supabase.co/storage/v1/object/public/figures/aihub/b/m1_000630_1.png
└──────────── FIGURE_BASE_URL (Space 변수) ─────────────────┘ └──── figure_path ────┘
```

### 5-2. 코드: 경로를 이어 붙여 그림 받기

`app/images.py` 입니다.

```python
def _base_url() -> str:
    """FIGURE_BASE_URL (Space 변수에 붙여 넣을 때 섞이는 앞뒤 공백·줄바꿈·끝의 / 는 지움. 공백이 남으면 Storage 가 400)"""
    return os.environ.get("FIGURE_BASE_URL", "").strip().rstrip("/")


@lru_cache(maxsize=512)
def _fetch(path: str):
    from PIL import Image
    base = _base_url()
    if base:
        req = urllib.request.Request(f"{base}/{path}", headers=UA)
        with urllib.request.urlopen(req, timeout=15) as r:
            return Image.open(io.BytesIO(r.read())).convert("RGB")
```

- `questions.figure_path` 칸의 글자(`path`)를 `FIGURE_BASE_URL` 뒤에 붙여 그림을 받습니다.
- 주소에 공백이 섞이거나 경로의 글자가 하나라도 다르면(대소문자 포함) Storage 는 그림을 찾지 못합니다. Supabase Storage 는 객체가 없을 때 404 가 아니라 `400` 과 `{"error":"not_found"}` 를 돌려줍니다. 이 앱에서 실제로 겪은 이 오류와 고친 과정이 09-3 의 4절에 있습니다.
- `@lru_cache`: 한 번 받은 그림을 기억해 두어 같은 그림을 다시 받지 않습니다.

### 5-3. 그림을 데이터베이스에 넣지 않는 까닭

PostgreSQL 에도 파일을 넣을 수는 있습니다(`bytea` 자료형). 그래도 나누는 까닭은 이렇습니다.

- **크기**: 그림 한 장은 수십~수백 KB 이지만 경로는 수십 바이트입니다. 표가 가벼워야 문항 고르기·백업이 빠릅니다.
- **전달**: Storage 는 파일을 내려보내는 데 맞춰져 있어, 브라우저나 앱이 주소 하나로 바로 받습니다.
- **역할 나누기**: 표는 "어느 문항에 어떤 그림"이라는 **관계**를, Storage 는 **파일 자체**를 맡습니다.

그 대신 **표의 경로와 Storage 의 실제 파일이 어긋나지 않게** 사람이 관리해야 합니다. 그림을 올리기 전에 문항을 공개하면 "그림이 안 나와요" 신고가 들어옵니다. 이 앱의 작업 순서가 늘 "**그림 먼저 올리고 → 문항 적재**"인 까닭입니다(2권 07장·08-5).


## 6. 어떤 그릇에 담을까

| 이런 데이터 | 그릇 | 까닭 |
|---|---|---|
| 내 PC 에서 만들고 고치는 문항 묶음, 원본 보관 | **JSONL** 파일 | 한 줄씩 처리, 줄 단위 비교, 덧붙이기 쉬움 |
| 설정·작은 목록(단원 3개 등) | **JSON** 파일 | 한 덩어리로 읽고 쓰기 |
| 여러 사람이 동시에 읽고 쓰는 것(풀이 기록, 명단, 게시 문항) | **관계형 데이터베이스** | 규칙 검사, 동시 접근, 조건 검색, 표 잇기 |
| 그림·PDF 같은 파일 | **Storage** | 크기, 전달, 표에는 경로만 |
| 프로그램끼리 주고받는 데이터 | **JSON** (API 응답) | 거의 모든 언어가 읽음 |

## 7. 용어 정리

| 용어 | 영어 | 한 줄 뜻 |
|---|---|---|
| 직렬화 / 역직렬화 | serialization / deserialization | 값 → 글자 / 글자 → 값 |
| 객체·배열 (JSON) | object, array | `{키: 값}` / `[값, …]` |
| JSONL | JSON Lines | 한 줄에 JSON 하나 |
| 관계형 데이터베이스 | relational database | 키로 이어진 표들에 데이터를 저장 |
| 표·행·열 | table, row, column | 모음·한 건·항목 |
| 스키마 | schema | 표의 구조와 규칙 설계 |
| 기본 키 | primary key | 행을 하나로 정하는 열, 겹침·빈칸 없음 |
| 합성 키 | composite key | 열 여러 개를 합친 키 |
| 대리 키 / 자연 키 | surrogate / natural key | 데이터베이스가 만든 번호 / 데이터에 원래 있는 이름표 |
| 외래 키 | foreign key | 다른 표의 기본 키를 가리키는 열 |
| 참조 무결성 | referential integrity | 가리키는 대상이 실제로 있다는 보장 |
| 제약 조건 | constraint | not null, unique, check 등 |
| 정규화 | normalization | 같은 정보를 한 곳에만 두도록 표를 나누는 설계 |
| SQL · DDL · DML | — | 데이터베이스 언어 · 구조 정의 · 행 조작 |
| 조인 | join | 키로 표를 이어 보기 |
| 업서트 | upsert | 있으면 고치고 없으면 넣기 |
| 인덱스 | index | 빨리 찾기 위한 찾아보기 |
| REST API | — | 웹 주소와 GET·POST 등으로 데이터를 주고받는 방식 |
| 행 수준 보안 | row level security (RLS) | 요청자마다 볼 수 있는 행을 제한 |
| 객체 저장소 · 버킷 · 객체 · 경로 | object storage, bucket, object, path | 파일 보관소 · 큰 통 · 파일 하나 · 파일 이름 |

## 직접 해 보기

- 2권 10-10 의 `data-basics.zip` 으로 JSON → JSONL → 표(SQLite) → Storage 경로를 순서대로 실행해 보세요. 기본 키·외래 키·CHECK 가 실수를 막는 오류 메시지를 직접 볼 수 있습니다. 실습 파일은 2권 저장소에 있습니다(2권 저장소를 `D:\math20261127_wikidocs_handon` 에 받았을 때).

  | 무엇 | 전체 경로 |
  |---|---|
  | `downloads` 폴더 | `D:\math20261127_wikidocs_handon\downloads` |
  | 실습 압축파일 | `D:\math20261127_wikidocs_handon\downloads\data-basics.zip` |
  | 압축 전 원본 폴더 | `D:\math20261127_wikidocs_handon\downloads\data-basics\` |
  | 실습 쪽 본문 | `D:\math20261127_wikidocs_handon\pages\10-10-data-basics-lab.md` |
  | 압축을 다시 만드는 스크립트 | `D:\math20261127_wikidocs_handon\tools\make_data_zip.py` |

  ```powershell
  explorer D:\math20261127_wikidocs_handon\downloads
  Expand-Archive -Path D:\math20261127_wikidocs_handon\downloads\data-basics.zip -DestinationPath D:\실습 -Force
  Set-Location D:\실습\data-basics
  $env:PYTHONIOENCODING = "utf-8"
  python step1_json.py
  ```
- Supabase **Table Editor** 에서 `units` 표를 열고, `questions` 표의 `unit_id` 를 눌러 보세요. 외래 키로 이어진 단원 행으로 넘어갑니다.
- `data\aihub_normalized\aihub_B_sel.jsonl` 의 첫 줄을 VS Code 로 열어 `figure_path` 를 찾고, Supabase **Storage > figures** 에서 같은 경로의 그림을 찾아보세요.

## 앱 바로가기 QR

휴대폰 카메라로 아래 QR 을 비추면 이 책에서 만든 학생용 수학 AI 튜터 앱 접속 화면이 열립니다. 학교에서 직접 앱을 배포했다면 자기 Space 주소로 QR 을 새로 만들어 교실 게시물이나 가정통신문에 붙이면 학생들이 주소를 입력하지 않고 바로 들어올 수 있습니다.

![학생용 수학 AI 튜터 앱 접속 QR](../assets/15-9-app-qr.png)
