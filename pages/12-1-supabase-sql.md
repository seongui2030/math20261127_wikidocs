앱이 쓰는 표·권한·트리거·함수는 모두 저장소의 `db` 폴더에 SQL 파일 11개로 들어 있습니다. Supabase 화면에서 표를 손으로 만들지 않고, 이 파일들을 **SQL Editor 에 통째로 붙여 넣어 번호 순서대로** 실행합니다. 그래서 새 학교에 앱을 세울 때도, 실수로 표를 지웠을 때도 같은 결과를 다시 만들 수 있습니다.

클릭 순서(SQL Editor → New query → 붙여 넣기 → Run)와 결과 화면은 2권 08-1 에 있습니다. 이 쪽은 **각 파일이 무엇을 만들고, 왜 그렇게 만들었는지**를 코드로 봅니다. 표·기본 키·외래 키·제약 조건 같은 용어가 낯설면 15-9 를 먼저 보세요.

## 이 장에서 배울 것

- 001~011 이 각각 만드는 것과 실행 순서
- "여러 번 실행해도 안전" 하게 만드는 SQL 문법
- 보안 원칙: RLS 를 켜고 정책을 주지 않으면 서버만 읽는다
- 풀이 기록(004)·오류 신고(008)·학년도 전환(009)·학사 일정(010·011) 표 설계
- 이미 운영 중인 DB 에 열·구분을 더하는 방법(010·011)

## 다룰 소스코드

앱 저장소(`math20261127`) 기준 경로입니다.

- `db/001_schema.sql` — 머리말의 보안 원칙, 열거형, `profiles` 트리거, RLS 정책
- `db/003_roster.sql` — 실행 순서 주의
- `db/004_records.sql` 의 `answer_log` — 풀이 기록
- `db/008_question_reports.sql` 의 `question_issue_reports` — 오류 신고
- `db/009_year_rollover.sql` 의 `school_settings`, `item_stats_archive` — 학년도 전환
- `db/010_calendar_network.sql`, `db/011_calendar_info.sql` — 학사 일정 구분


## 1. 파일 11개와 순서

| 파일 | 만드는 것 | 없으면 |
|---|---|---|
| `001_schema.sql` | 열거형, 영역·단원·문항·프로필·학급 표, 가입 트리거, RLS 정책 | 아무것도 안 됨 |
| `002_seed_units.sql` | 단원 125개·영역·선수 단원 (자동 생성 파일, 06-3) | 단원 카드가 비어 있음 |
| `003_roster.sql` | 허용 명단 `allowed_users`, 가입 때 역할·학급 자동 배정 | 누구나 가입(명단 검사 없음) |
| `004_records.sql` | 풀이 기록 `answer_log`, 서버 권한 | 풀이 기록이 저장되지 않음 |
| `005_ebsi_search.sql` | 그림 여러 장(`figure_paths`) 등 추가 열, 글자 검색 | 그림 문항(B) 적재 실패 |
| `006_ebsi_embedding.sql` | 벡터 열(pgvector), 의미 검색 함수 | 의미 검색만 못 씀 |
| `007_mentoring.sql` | 멘토 신청·학급 멘토 스위치·배웠어요 기록 | 멘토 기능이 보이지 않음 |
| `008_question_reports.sql` | 오류 신고·임시 숨김 | 신고 버튼이 보이지 않음 |
| `009_year_rollover.sql` | 학교 설정·익명 통계·관리자 작업 기록·파기 함수 | 학년도 전환 화면 안내만 |
| `010_calendar_network.sql` | 학사 일정 구분(`kind`), 교사 학교 밖 접속 허락 | 학사 일정·접속 제한 화면 안내만 |
| `011_calendar_info.sql` | 학사 일정 구분에 '표시만'(`info`) 추가 | 나이스 학사일정 저장 실패 |

번호가 곧 순서입니다. 뒤 파일이 앞 파일의 표를 참조하기 때문입니다(예: 004 의 `answer_log.student_id` 는 001 의 `profiles` 를 가리킴). 각 파일 머리말에 "먼저 실행할 것" 이 적혀 있습니다.

007 이후의 파일은 **없어도 앱이 멈추지 않게** 만들었습니다. 앱이 표가 있는지 먼저 확인하고, 없으면 그 기능만 숨기거나 "010 SQL 을 실행해 주세요" 같은 안내를 보여 줍니다. 기능을 하나씩 더하며 운영해 왔기 때문에, 새 SQL 을 실행하기 전에 새 코드를 배포해도 학생 화면이 깨지지 않아야 했습니다.

### 1-1. 003 의 실행 순서 주의

```sql
-- 실행 순서 (중요): 이 파일 실행 -> 08_import_roster.py 로 명단 적재 -> 그 다음에 구글로 로그인
--   (명단을 넣기 전에 로그인하면 관리자도 거절됩니다. 거절돼도 명단 적재 후 다시 로그인하면 됩니다.)
```

003 은 "명단에 없으면 가입 거절" 트리거를 겁니다(코드는 2권 08-1 3절). 그래서 명단이 비어 있을 때는 **관리자 자신도** 들어갈 수 없습니다. 003 실행 → 명단 올리기(10-3) → 로그인 순서를 지킵니다.


## 2. 여러 번 실행해도 안전하게

모든 파일 머리말에 "여러 번 실행해도 안전합니다" 가 있습니다. 같은 파일을 두 번 실행해도 오류가 나지 않고 결과가 같다는 뜻입니다. 이런 성질을 **멱등성**(idempotency)이라 합니다. 쓰는 문법은 다섯 가지입니다.

| 만드는 것 | 문법 | 이미 있으면 |
|---|---|---|
| 표 | `create table if not exists …` | 건너뜀 |
| 인덱스 | `create index if not exists …` | 건너뜀 |
| 함수 | `create or replace function …` | 새 내용으로 바꿈 |
| 트리거·정책 | `drop … if exists` 다음 `create …` | 지우고 다시 만듦 |
| 열거형 | `do $$ begin create type … exception when duplicate_object then null; end $$` | 오류를 삼킴 |
| 기본 행 | `insert … on conflict (id) do nothing` | 건너뜀 |

`001` 의 열거형입니다.

```sql
do $$ begin
  create type difficulty     as enum ('low', 'mid', 'high');          -- 하 / 중 / 상
exception when duplicate_object then null; end $$;

do $$ begin
  create type question_status as enum ('draft', 'review', 'published', 'retired');
exception when duplicate_object then null; end $$;

do $$ begin
  create type rights_status  as enum ('unreviewed', 'cleared', 'restricted'); -- 이용 허락 확인 상태
exception when duplicate_object then null; end $$;
```

PostgreSQL 에는 `create type if not exists` 가 없습니다. 그래서 `do $$ … $$` 블록 안에서 만들어 보고, "이미 있음(`duplicate_object`)" 오류가 나면 아무것도 하지 않습니다(`null`).

멱등하게 만든 덕분에 "어디까지 실행했는지 모르겠다" 싶으면 **처음부터 다시 실행**하면 됩니다. 중간에 오류가 나면 메시지를 복사해 두고, 앞 번호 파일을 실행했는지부터 확인합니다.


## 3. 보안 원칙: 서버만 읽는다

`001` 머리말입니다.

```sql
-- 보안 원칙
--  * 학생 브라우저/패드는 Supabase 에 직접 접속하지 않습니다.
--    Gradio 서버(HF Space)만 service_role 키로 접속합니다. (키는 HF Secrets 에만 보관)
--  * 그래도 만일을 대비해 모든 테이블에 RLS 를 켜고, 정답/해설이 든
--    questions 는 service_role 외에는 읽을 수 없게 둡니다.
```

**RLS**(Row Level Security, 행 수준 보안)를 켠 표는 **정책(policy)이 허락한 행만** 보입니다. 정책이 하나도 없으면 publishable 키나 로그인 사용자로는 한 줄도 읽을 수 없고, RLS 를 건너뛰는 secret 키(service_role)를 가진 서버만 읽습니다.

```sql
alter table questions           enable row level security;
...
-- 교육과정 마스터/일정: 로그인한 사용자는 읽기 가능
drop policy if exists read_units on units;
create policy read_units on units               for select to authenticated using (true);

-- 프로필: 본인 / 담임교사 / 관리자
drop policy if exists read_profiles on profiles;
create policy read_profiles on profiles for select to authenticated
  using (id = auth.uid() or is_teacher_of(id) or my_role() = 'admin');

-- 문제은행(questions): authenticated 용 정책을 만들지 않음 => service_role 만 접근
```

| 표 | 정책 | 누가 읽나 |
|---|---|---|
| `units`, `areas` | `using (true)` | 로그인한 누구나(공개돼도 되는 교육과정) |
| `profiles` | `id = auth.uid() or is_teacher_of(id) or my_role() = 'admin'` | 본인·담임·관리자 |
| `questions` | **없음** | 서버만(정답·해설 보호) |
| `allowed_users`, `answer_log`, 멘토·신고·학년도 표 | **없음** | 서버만(개인정보) |

003 이후의 표들은 모두 "RLS 를 켜고 정책을 만들지 않습니다. 앱 서버(service_role)만 읽고 씁니다" 를 머리말에 적고 그대로 따릅니다. `profiles` 처럼 정책을 둔 표는 처음 설계 때 학생 기기가 직접 읽는 경우를 대비한 것인데, 지금 앱은 그 경로를 쓰지 않습니다. 정책이 있어도 서버만 쓰므로 해가 없고, 나중에 기능을 바꿀 때 근거가 됩니다.

### 3-1. RLS 가 켜졌는지 확인

SQL Editor 에서 실행합니다(읽기만 함).

```sql
select tablename, rowsecurity
from pg_tables
where schemaname = 'public'
order by tablename;
```

`rowsecurity` 가 모두 `true` 여야 합니다. 하나라도 `false` 면 그 표를 만든 파일을 다시 실행합니다.


## 4. 풀이 기록: `answer_log` (004)

```sql
create table if not exists answer_log (
  id           uuid primary key default gen_random_uuid(),
  student_id   uuid not null references profiles(id) on delete cascade,
  session_key  text not null,                       -- 한 번의 풀이(앱이 만든 짧은 번호)
  unit_id      text not null,
  qid          text not null,                       -- 문항 식별자(source_ref)
  phase        text not null check (phase in ('ladder', 'retry')),
  level        text not null check (level in ('low', 'mid', 'high')),
  correct      boolean not null,
  done         boolean not null default false,      -- 이 제출로 오늘 풀이가 끝났는지
  answered_at  timestamptz not null default now(),
  day          date not null default ((now() at time zone 'Asia/Seoul')::date)   -- 한국 날짜
);
create index if not exists idx_answer_log_student_day on answer_log (student_id, day);
create index if not exists idx_answer_log_day on answer_log (day);
create index if not exists idx_answer_log_student_q on answer_log (student_id, qid);
```

- **제출 한 번 = 한 줄.** 학생 달력, 담임 현황, 반복 오답, 관리자 통계가 모두 이 표 하나에서 계산됩니다. 기록을 여러 표에 나누지 않아 계산 방법이 하나로 모입니다.
- **정답·문제 본문은 저장하지 않습니다.** `qid` 와 맞았는지(`correct`)만 남깁니다. 문항이 고쳐져도 기록이 어긋나지 않고, 기록 표가 새어 나가도 문제은행은 새지 않습니다.
- **`on delete cascade`**: 학생 계정(`profiles`)이 지워지면 그 학생의 기록도 함께 지워집니다. 학년도 전환의 개인정보 파기(009)가 이 성질을 이용합니다.
- **`day` 는 한국 날짜.** 서버 시계는 세계 표준시(UTC)라서 `now()::date` 를 쓰면 오전 9시 전의 풀이가 전날로 잡힙니다. `now() at time zone 'Asia/Seoul'` 로 한국 시각으로 바꾼 뒤 날짜를 잘라 둡니다.
- **인덱스 셋**은 화면이 자주 묻는 질문 모양 그대로입니다: "이 학생의 이 날"(달력), "이 날 전체"(오늘 현황), "이 학생의 이 문항"(반복 오답).


## 5. 오류 신고: `question_issue_reports` (008)

```sql
create table if not exists question_issue_reports (
  id             uuid primary key default gen_random_uuid(),
  qid            text not null,                                   -- 문항 id(source_ref)
  reporter_id    uuid not null references profiles(id) on delete cascade,
  reporter_role  text not null check (reporter_role in ('student', 'teacher', 'admin')),
  kind           text not null check (kind in ('stem', 'figure', 'answer', 'math', 'other')),
  note           text not null default '' check (char_length(note) <= 300),
  screen         text not null check (screen in ('quiz', 'stuck')),
  snapshot       jsonb not null default '{}'::jsonb,
  status         text not null default 'new' check (status in ('new', 'checking', 'fixed', 'no_issue', 'retire')),
  ...
  day            date not null default ((now() at time zone 'Asia/Seoul')::date),
  unique (qid, reporter_id, day)
);
```

- **`unique (qid, reporter_id, day)`**: 같은 사람이 같은 문항을 같은 날 여러 번 눌러도 **한 건**입니다. 장난으로 버튼을 연타해도 신고 수가 부풀지 않고, "학생 2명 이상이 신고하면 자동 숨김" 규칙(`question_flags`)이 공정하게 동작합니다.
- **`snapshot jsonb`**: 신고한 순간 화면에 보인 지문·보기·그림 경로를 통째로 담습니다. 나중에 문항을 고쳐도 "학생이 무엇을 보고 신고했는지" 가 남습니다. 정답·해설은 넣지 않습니다(15-9 3-7 의 `jsonb` 쓰임).
- **`check (char_length(note) <= 300)`**: 자유 입력 칸의 길이를 데이터베이스가 직접 제한합니다. 화면에서도 막지만, 화면을 거치지 않은 요청까지 막는 것은 DB 의 제약 조건입니다.

신고를 처리하는 절차는 13-1 에 있습니다.


## 6. 학년도 전환: `school_settings`, `item_stats_archive` (009)

```sql
create table if not exists school_settings (
  id           smallint primary key default 1 check (id = 1),
  school_name  text not null default '',
  school_year  smallint not null default 2026 check (school_year between 2020 and 2100),
  term_start   date,
  ...
);
insert into school_settings (id) values (1) on conflict (id) do nothing;

create table if not exists item_stats_archive (
  school_year  smallint not null,
  qid          text not null,
  answers      integer not null default 0,
  correct      integer not null default 0,
  students     integer not null default 0,
  reports      integer not null default 0,
  archived_at  timestamptz not null default now(),
  primary key (school_year, qid)
);
```

- **`check (id = 1)`**: 기본 키가 1 만 될 수 있으니 이 표에는 **행이 하나뿐**입니다. 학교 설정처럼 "하나만 있어야 하는 값" 을 표로 둘 때 쓰는 방법입니다. 바로 아래 `insert … on conflict do nothing` 으로 그 한 행을 미리 만들어 둡니다(멱등).
- **`item_stats_archive`**: 학년도·문항별 **익명** 통계입니다. 풀이 수·정답 수·푼 학생 수만 있고 학생 정보는 없습니다. 개인정보를 파기한 뒤에도 "이 문항은 정답률이 낮았다" 는 다음 해에 쓸 수 있습니다. 기본 키 `(school_year, qid)` 라 같은 해를 다시 저장하면 덮어씁니다.

파기 함수 `rollover_purge(학년도, 학교 이름)` 는 학교 이름이 설정과 다르면 아무것도 하지 않습니다. 실수로 다른 학교 이름을 넣거나 버튼을 잘못 눌러 개인정보가 지워지는 일을 막는 확인 장치입니다. 전체 절차는 13-2 에서 봅니다.


## 7. 운영 중인 DB 를 바꾸기: 010 과 011

이미 학생이 쓰고 있는 DB 에 기능을 더할 때는 표를 새로 만드는 대신 **열과 규칙을 고칩니다.** 학사 일정에 구분(`kind`)을 더한 010 입니다.

```sql
alter table calendar_exceptions add column if not exists kind text not null default 'holiday';
alter table calendar_exceptions drop constraint if exists calendar_exceptions_kind_check;
alter table calendar_exceptions add constraint calendar_exceptions_kind_check
  check (kind in ('holiday', 'vacation', 'exam', 'event'));
```

- **`add column if not exists … default 'holiday'`**: 이미 들어 있던 날짜들은 모두 `holiday` 가 됩니다. 기본값이 있어서 `not null` 을 걸어도 기존 행이 규칙을 어기지 않습니다.
- **제약 조건은 지우고 다시 만듭니다.** PostgreSQL 은 `check` 를 고치는 명령이 없으므로 `drop constraint if exists` 다음 `add constraint` 입니다. 이름을 정해 두었기(`calendar_exceptions_kind_check`) 때문에 다음 파일에서 같은 이름으로 찾아 바꿀 수 있습니다.

하루 뒤 나이스 학사일정 불러오기(15-8)에서 "달력에 이름만 보이는 날"(`info`)이 필요해졌습니다. 011 은 같은 제약 조건을 한 번 더 바꿀 뿐입니다.

```sql
alter table calendar_exceptions drop constraint if exists calendar_exceptions_kind_check;
alter table calendar_exceptions add constraint calendar_exceptions_kind_check
  check (kind in ('holiday', 'vacation', 'exam', 'event', 'info'));
```

이렇게 **번호를 붙인 변경 파일을 차례로 쌓는** 방식을 **마이그레이션**(migration)이라 합니다. 이미 실행한 파일은 고치지 않고 새 번호를 더합니다. 그래야 "010 까지 실행한 학교" 와 "011 까지 실행한 학교" 가 무엇이 다른지 파일 하나로 설명됩니다. 코드는 011 을 실행하기 전에도 동작하고(`info` 가 든 미리보기를 저장할 때만 안내), 011 을 실행하면 바로 새 구분을 씁니다.


## 8. 확인

```sql
select level, count(*) from units group by level order by level;
-- elementary 48 / high 42 / middle 35
select count(*) from allowed_users;   -- 명단을 올린 뒤(10-3) 학생·교사·관리자 수
select count(*) from questions;       -- 문항을 적재한 뒤(12-2) 문항 수
select pg_get_constraintdef(oid) from pg_constraint where conname = 'calendar_exceptions_kind_check';
-- CHECK ((kind = ANY (ARRAY['holiday'::text, 'vacation'::text, 'exam'::text, 'event'::text, 'info'::text])))
```

마지막 줄의 결과에 `'info'` 가 보이면 011 까지 실행된 것입니다. 표 목록은 **Table Editor** 에서도 볼 수 있습니다(2권 08-1 5절).

## 핵심 설명

- **SQL 파일이 곧 설계도.** 표를 화면에서 손으로 만들지 않고 파일로 둡니다. 새 학교에서도, 다시 만들 때도 같은 결과가 나옵니다.
- **멱등하게.** `if not exists`, `or replace`, `drop … if exists`, `on conflict do nothing` 으로 몇 번을 실행해도 같은 결과. 헷갈리면 처음부터 다시 실행합니다.
- **RLS 를 켜고 정책을 주지 않는다.** 정답·명단·기록은 secret 키를 가진 서버만 읽습니다. 학생 기기는 Supabase 에 닿지 않습니다.
- **규칙은 DB 에도.** `unique (qid, reporter_id, day)`, `check (id = 1)`, 글자 수 제한처럼 화면 코드가 놓쳐도 DB 가 막습니다.
- **바꿀 때는 새 번호로.** 운영 중인 DB 는 이미 실행한 파일을 고치지 않고 010·011 처럼 변경 파일을 쌓습니다(마이그레이션).

## 직접 해 보기

1. `003_roster.sql` 을 한 번 더 실행해 오류 없이 끝나는지 확인합니다.
2. 3-1 의 RLS 확인 SQL 을 실행해 `rowsecurity` 가 모두 `true` 인지 봅니다.
3. 8절의 `pg_get_constraintdef` 로 내 DB 가 011 까지 실행됐는지 확인합니다.
4. (생각) `answer_log` 에 문제 본문과 정답을 함께 저장했다면 어떤 문제가 생길지 4절을 보고 두 가지를 적어 봅니다.

## 2권에서 더 보기

- 2권 08-1 "Supabase 프로젝트와 SQL": 프로젝트 만들기, 실행 화면, 002 의 스스로 점검, 003 의 가입 거절 트리거 코드.
