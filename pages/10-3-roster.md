구글 계정은 누구나 만들 수 있으므로, "우리 학교 사람" 을 가르는 것은 학교가 올린 **허용 명단**입니다. 명단에는 이메일과 함께 역할(학생·교사·관리자)과 학급이 들어 있어서, 로그인하는 순간 학생은 자기 반에, 교사는 담임 학급에 자동으로 연결됩니다.

## 이 장에서 배울 것

- `allowed_users` 표와 로그인 때 역할·학급 자동 배정
- CSV 열 형식과 검증 규칙
- 관리자 화면 업로드와 스크립트 업로드

## 1. 명단 표: allowed_users

`db/003_roster.sql` 입니다.

```sql
create table if not exists allowed_users (
  email        text primary key check (email = lower(email)),   -- 항상 소문자
  name         text,
  role         user_role not null,
  school_year  smallint not null default 2026,                  -- 학년도 (3월에 새 학년이 되면 새로 적재)
  grade        smallint check (grade between 1 and 3),
  class_no     smallint check (class_no >= 1),
  student_no   smallint,                                        -- 번호 (학생)
  subject      text,                                            -- 담당 과목 (교사)
  active       boolean not null default true,                   -- false 로 바꾸면 신규 가입 불가
  created_at   timestamptz not null default now(),
  updated_at   timestamptz not null default now()
);

-- 명단은 개인정보: 앱 서버(service_role)만 다룹니다. 일반 로그인 사용자에게는 정책을 주지 않습니다.
alter table allowed_users enable row level security;
grant select, insert, update, delete on allowed_users to service_role;
```

- **이메일이 열쇠**이고 항상 소문자입니다. 구글은 `Kim.Student@gmail.com` 과 `kim.student@gmail.com` 을 같은 계정으로 보지만 DB 글자 비교는 다르게 보므로, 넣을 때와 찾을 때 모두 소문자로 맞춥니다(`check (email = lower(email))`, 10-1 `login_user` 의 `.lower()`).
- **RLS(행 수준 보안)를 켜고 정책을 주지 않았습니다.** 학생이 로그인한 권한으로는 명단을 한 줄도 읽을 수 없고, 서버 비밀 키(`service_role`)로만 다룹니다. 명단은 학생 이름과 이메일이 든 개인정보이기 때문입니다.
- `grade between 1 and 3` 은 중·고등학교 기준입니다. 초등학교(4~6학년) 명단은 이 제약 때문에 넣을 수 없습니다(12-10 기준 미해결, 초등 학교에서 쓰려면 이 제약을 바꾸는 SQL 이 필요).

## 2. 처음 로그인할 때: handle_new_user 트리거

```sql
-- 구글 로그인으로 auth.users 가 새로 생길 때: 명단에 있어야만 통과
create or replace function handle_new_user()
returns trigger language plpgsql security definer set search_path = public as $$
declare r allowed_users;
begin
  select * into r from allowed_users where email = lower(new.email) and active;
  if not found then
    raise exception 'not_allowed: 허용 명단에 없는 계정입니다.';
  end if;
  insert into profiles (id, email, name, role)
  values (
    new.id, lower(new.email),
    coalesce(r.name, new.raw_user_meta_data ->> 'full_name', new.raw_user_meta_data ->> 'name'),
    r.role
  )
  on conflict (id) do nothing;
  perform apply_roster_row(new.id, r);
  return new;
end $$;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created after insert on auth.users
  for each row execute function handle_new_user();
```

- 구글로 **처음** 로그인하면 Supabase 가 `auth.users` 에 한 줄을 넣고, 이 트리거가 돕니다. 명단에 없으면 예외를 내서 **가입 자체가 취소**됩니다. 명단에 없는 사람의 계정은 DB 에 남지 않습니다.
- 이름은 명단의 이름이 먼저입니다. 학생 구글 계정의 이름이 별명이어도 교사 화면에는 명단의 실명이 보입니다.
- `apply_roster_row` 가 학급을 연결합니다. 학생이면 `class_members` 에 번호와 함께, 교사면 그 학급의 `homeroom_teacher_id` 로 넣습니다. 학급(`classes`)이 아직 없으면 만듭니다.

### 명단을 고친 뒤: sync_roster

트리거는 **처음 가입할 때만** 돕니다. 이미 가입한 학생의 반이 바뀌거나 교사가 관리자가 되면, 명단을 고친 뒤 `sync_roster()` 를 불러 맞춥니다. 08 스크립트와 관리자 화면 업로드가 명단을 올린 뒤 자동으로 부릅니다.

```sql
revoke execute on function sync_roster() from public, anon, authenticated;
grant execute on function sync_roster() to service_role;
```

이 함수도 학생·교사 권한으로는 부를 수 없게 막았습니다. `security definer`(만든 사람 권한으로 실행) 함수는 막지 않으면 누구나 불러 역할을 바꿀 수 있기 때문입니다.

**실행 순서가 중요합니다.** 파일 첫머리 주석에 적어 두었습니다.

```sql
-- 실행 순서 (중요): 이 파일 실행 -> 08_import_roster.py 로 명단 적재 -> 그 다음에 구글로 로그인
--   (명단을 넣기 전에 로그인하면 관리자도 거절됩니다. 거절돼도 명단 적재 후 다시 로그인하면 됩니다.)
```

## 3. CSV 형식

```python
"""학생·교사 명단 CSV 읽기·검증 (scripts/08_import_roster.py 와 관리자 '학년도 전환' 화면이 함께 씀).

CSV 열
  학생 : name,grade,class,number,email      (학생 이메일은 gmail.com 이어야 함)
  교사 : name,grade,class,subject,email     (name 이 admin 인 행은 관리자, 나머지는 교사. 관리자는 grade/class 비워도 됨)
문제 목록에는 행 번호와 이름만 쓰고 이메일은 쓰지 않는다.
"""
```

학생 CSV 예(이메일은 가린 예시):

```
name,grade,class,number,email
가학생,1,5,1,xxxx@gmail.com
나학생,1,5,2,xxxx@gmail.com
다학생,1,6,1,xxxx@gmail.com
```

교사 CSV 예:

```
name,grade,class,subject,email
가교사,1,5,수학,xxxx@학교도메인
나교사,1,6,국어,xxxx@학교도메인
admin,,,,xxxx@학교도메인
```

- **학생 이메일은 `@gmail.com` 만** 받습니다. 학교에서 학생에게 개인 구글 계정을 만들게 하는 운영을 전제로 했고, 오타(`gmial.com`)나 다른 메일(`naver.com`)을 걸러 내기 위함입니다.
- **교사 CSV 에서 `name` 이 `admin` 인 줄이 관리자**입니다. 관리자도 사람 이름 대신 `admin` 이라고 적는 점이 헷갈리기 쉬우므로 2권 08-2 에서 따로 강조해 안내합니다.
- 담임이 아닌 교사는 `grade`, `class` 를 비워 둡니다.

## 4. 검증: build

```python
def build(students, teachers, year):
    """CSV 행 -> allowed_users 행 목록, 문제 목록."""
    out, problems = [], []
    for i, r in enumerate(students, 2):
        email = (r.get("email") or "").strip().lower()
        name = (r.get("name") or "").strip()
        if not EMAIL_RE.match(email) or not email.endswith("@gmail.com"):
            problems.append(f"학생 {i}행({name}): 이메일 형식 이상")
            continue
        try:
            out.append({"email": email, "name": name, "role": "student", "school_year": year,
                        "grade": to_int(r.get("grade")), "class_no": to_int(r.get("class")),
                        "student_no": to_int(r.get("number")), "subject": None})
        except ValueError:
            problems.append(f"학생 {i}행({name}): 학년·반·번호가 숫자가 아님")
    ...
    seen, dup = set(), []
    for r in out:
        if r["email"] in seen:
            dup.append(r["name"])
        seen.add(r["email"])
    if dup:
        problems.append(f"이메일이 겹치는 사람: {', '.join(dup)}")
    return out, problems
```

- 행 번호는 `enumerate(students, 2)` 로 **2부터** 셉니다. 엑셀에서 머리글이 1행이므로, 문제 목록의 "3행" 이 엑셀 화면의 3행과 같습니다.
- **문제 목록에는 이메일을 쓰지 않습니다.** 화면이나 터미널에 학생 이메일이 줄줄이 찍히지 않게, 행 번호와 이름만 씁니다.
- 문제가 하나라도 있으면 **아무것도 올리지 않습니다.** 반만 올라간 명단은 "누구는 되고 누구는 안 되는" 혼란을 만듭니다.

## 5. 스크립트로 올리기: 08_import_roster.py

먼저 `--dry-run` 으로 검사만 합니다. 가상의 학생 3명·교사 2명·관리자 1명 CSV 로 돌린 실제 결과입니다.

```powershell
python scripts\08_import_roster.py --students data\roster\grade_1.csv --teachers data\roster\teacher.csv --dry-run
```

```
읽음: 학생 3명, 교사 2명, 관리자 1명 / 학급 2개
(미리보기: 검사만 했고 올리지 않았습니다)
```

일부러 틀린 학생 CSV(3행 반이 `오`, 4행 `naver.com`, 5행 이메일 중복)로 돌린 결과입니다.

```
읽음: 학생 2명, 교사 2명, 관리자 1명 / 학급 1개
[문제]
  - 학생 3행(라학생): 학년·반·번호가 숫자가 아님
  - 학생 4행(마학생): 이메일 형식 이상
  - 이메일이 겹치는 사람: 바학생
문제를 고친 뒤 다시 실행하세요. (아무것도 올리지 않았습니다)
```

관리자 줄이 없으면 멈춥니다.

```
읽음: 학생 3명, 교사 0명, 관리자 0명 / 학급 2개
관리자(name 이 admin 인 행)가 없습니다. 올리지 않았습니다.
```

관리자 없이 명단을 올리면 아무도 관리자 화면에 들어갈 수 없게 되기 때문입니다. 그래서 **스크립트로 올릴 때는 학생 CSV 만 올리더라도 관리자 줄이 든 교사 CSV 를 함께** 줘야 합니다.

`--dry-run` 을 빼면 실제로 올립니다.

```python
    for i in range(0, len(rows), 100):
        call("POST", base + "/allowed_users?on_conflict=email", key, rows[i:i + 100],
             {"Prefer": "resolution=merge-duplicates,return=minimal"})
    n = call("POST", base + "/rpc/sync_roster", key, {})
    print(f"명단 {len(rows)}명 올림. 이미 가입한 사람 중 {n.strip()}명의 역할·학급을 명단대로 맞췄습니다.")
```

- 100명씩 나눠 보냅니다. 한 번에 수천 줄을 보내다 시간이 초과되는 일을 막기 위함입니다.
- `on_conflict=email` + `merge-duplicates` 는 **같은 이메일이면 고쳐 쓰기**입니다. 같은 CSV 를 두 번 올려도 줄이 늘지 않고, 반을 고친 CSV 를 다시 올리면 그대로 반영됩니다.
- 마지막에 `sync_roster` 로 이미 가입한 사람의 역할·학급을 맞춥니다.
- `sb_publishable_` 키로는 실행하지 않습니다. 명단 표는 서버 비밀 키로만 쓸 수 있기 때문에, 잘못된 키로 돌렸을 때 알 수 없는 403 대신 분명한 안내를 냅니다.

**알려진 한계**: 스크립트는 CSV 를 UTF-8 로만 읽습니다. 엑셀에서 "CSV(쉼표로 분리)" 로 저장하면 기본이 CP949 라 `UnicodeDecodeError` 가 납니다. 엑셀에서 **"CSV UTF-8(쉼표로 분리)"** 로 저장하거나, 아래 관리자 화면 업로드를 쓰면 됩니다.

## 6. 관리자 화면으로 올리기

관리자 화면의 '📦 학년도 전환' → ④ 명단 올리기(13-2)는 같은 `build` 규칙을 씁니다. 스크립트와 다른 점은 이렇습니다.

| | 스크립트 `08_import_roster.py` | 관리자 화면 |
|---|---|---|
| 글자 형식 | UTF-8 만 | UTF-8 과 엑셀 기본(CP949) 모두(`decode_csv`) |
| 관리자 줄 | 반드시 있어야 함 | 없어도 됨. **올리는 관리자 본인은 관리자로 유지** |
| 크기 | 제한 없음 | 파일 1MB, 3,000명까지 |
| 확인 | `--dry-run` | 미리보기(학급별 학생 수) → '이대로 명단 올리기'(10분 안에) |
| 필요한 것 | 내 PC 에 서버 비밀 키 | 관리자 로그인만 |

```python
        me = (user.get("email") or "").lower()
        kept_admin = False
        for r in rows:                                     # 관리자 본인이 교사로 바뀌어 잠기지 않게
            if r["email"] == me and r["role"] != "admin":
                r["role"], kept_admin = "admin", True
```

관리자가 교사 CSV 에 자기 이름을 담임 교사로 적어 올리면, 명단대로라면 관리자가 교사로 바뀌어 **관리자 화면에서 잠깁니다.** 화면 업로드는 올리는 사람 본인은 관리자로 남겨 이 사고를 막습니다.

```python
def decode_csv(data: bytes) -> str:
    """UTF-8(BOM 포함) 또는 엑셀 기본 저장(CP949). 둘 다 아니면 ValueError."""
    for enc in ("utf-8-sig", "cp949"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    raise ValueError("CSV 글자 형식을 읽을 수 없어요. UTF-8 또는 엑셀 CSV 로 저장해 주세요.")
```

UTF-8 을 먼저 시도하는 까닭은, CP949 로 먼저 읽으면 UTF-8 파일도 (깨진 글자로) 읽혀 버리는 경우가 있기 때문입니다. UTF-8 은 규칙이 엄격해서 CP949 파일을 UTF-8 로 읽으면 거의 항상 오류가 나므로, "UTF-8 먼저, 안 되면 CP949" 순서가 안전합니다.

## 7. 테스트

```powershell
python -m unittest tests.test_roster
```

```
Ran 6 tests in 0.001s

OK
```

## 핵심 설명

- **명단이 출입증, 트리거가 문.** 명단에 없는 계정은 가입 단계에서 DB 가 거절하고, 가입한 뒤에도 로그인마다 서버가 다시 확인합니다.
- **명단은 개인정보.** RLS 로 학생 권한에서는 아예 읽을 수 없게 하고, 문제 목록·로그에도 이메일을 찍지 않습니다.
- **반만 올리지 않습니다.** 검증에서 하나라도 걸리면 모두 멈추고, 같은 CSV 를 다시 올려도 안전하게(고쳐 쓰기) 만들었습니다.

## 직접 해 보기

1. 2권 08-2 의 예시 CSV 로 `--dry-run` 을 돌려 "읽음: …" 줄을 확인해 보세요.
2. 일부러 학생 한 명의 이메일을 대문자로 바꿔 올리면 로그인할 때 어떻게 될지, 4절의 `.lower()` 와 1절의 `check` 를 보고 설명해 보세요.
3. 전학 간 학생을 막으려면 명단에서 줄을 지우는 것과 `active` 를 `false` 로 바꾸는 것 중 어느 쪽이 나을까요? 풀이 기록과 13-2 의 학년도 전환을 함께 생각해 보세요.

## 2권에서 더 보기

- 2권 08-2 명단 만들기(엑셀에서 CSV UTF-8 로 저장하기)
- 2권 09-3 학년도 전환: 새 명단 올리기
