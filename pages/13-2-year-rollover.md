학교 앱은 한 해가 끝나면 정리해야 합니다. 학생은 진급하거나 졸업하고, 기간제 교사는 학교를 옮기기도 합니다. 이 앱을 만든 선생님도 2027년 3월에 다른 학교로 옮길 예정이라, 2026-12-08 에 **학년도 전환** 기능을 미리 만들었습니다.

원칙은 한 문장입니다. **문항·해설·보정 자료와 익명 통계는 이어서 쓰고, 예전 학교 학생의 개인정보는 인계한 뒤 파기한다.** Supabase 프로젝트와 Hugging Face Space 는 그대로 씁니다.

> 이 쪽을 쓴 2026-12-11 에는 실제 전환(2027년 2월 예정)을 아직 하지 않았습니다. 아래 동작은 가짜 저장소 테스트 30개로 확인한 것입니다.

## 이 장에서 배울 것

- 관리자 메뉴 `/admin/year` 의 ① 내보내기 → ② 익명 통계 → ③ 파기 → ④ 새 학교·명단
- 순서를 앱과 DB 가 **두 번** 지키게 하는 법
- 되돌릴 수 없는 작업을 안전하게: 미리보기, 이름 입력 확인, 한 번의 트랜잭션, 감사 기록
- 파기 뒤 비밀 값 교체와, 학교가 바뀌면 함께 바꿀 설정

## 다룰 소스코드

앱 저장소(`math20261127`) 기준 경로입니다.

- `app/admin_year.py` 의 `routes` — 학년도 전환 화면과 ①~④ 동작
- `app/store.py` 의 `audit`, `audited`, `rollover_preview`, `rollover_archive`, `rollover_purge` — DB 함수 호출
- `db/009_year_rollover.sql` — `school_settings`, `item_stats_archive`, `admin_audit` 표와 `rollover_*` 함수
- `app/roster.py` — 명단 CSV 읽기·검증
- `docs/100_학년도_전환_가이드.md` — 일정표와 자주 묻는 것


## 1. 일정표

| 언제 | 할 일 | 화면 |
|---|---|---|
| 2027년 2월, 종업식·학년말 업무가 끝난 뒤 **2월 28일까지** | ① 자료 내려받기 → 학교 지침대로 인계·보관 | ① |
| 같은 날 | ② 익명 통계 저장 | ② |
| 같은 날 | Supabase 대시보드에서 DB 백업 한 번 더(권장) | Supabase |
| 같은 날 | ③ 🔍 지울 내용 미리보기로 건수 확인 → **지금(예전) 학교 이름**을 똑같이 입력 → [휴지통] 파기 | ③ |
| 파기 직후 | 비밀 값 교체(5절) | Supabase·HF·Apps Script |
| 새 학교 이름을 알게 되면 | ④ 학교 이름·학년도 2027·학기 시작일 2027-03-02 저장 | ④ |
| 3월 2일 이후 명단을 받으면 | 학생·교사 CSV 를 ④ 에서 미리보기 → ✅ 올리기 | ④ |
| 학기 중 | 전입·반 이동이 있을 때 ④ 로 다시 올리기(같은 이메일은 갱신) | ④ |

**2월 28일까지** 하는 까닭: 계약이 끝나면 예전 학교 학생 정보를 다룰 근거가 없어집니다. 파기하는 순간부터 예전 학생·교사는 로그인할 수 없으니, 종업식 뒤에 합니다.

**③ 다음에 ④** 인 까닭: ③ 에서 입력하는 이름은 ④ 에 저장된 학교 이름과 같아야 합니다. ④ 를 새 학교로 먼저 바꾸면 파기 대상 학년도와 확인 이름이 바뀌어 버립니다.


## 2. 순서를 두 번 지키게 하기

되돌릴 수 없는 ③ 파기는 앱과 DB 양쪽에서 막혀 있습니다.

### 2-1. 앱: ①·② 를 했는가, 이름이 같은가

```python
    async def purge(request: Request):
        user, denied = post_guard(request)              # 관리자 + 같은 사이트에서 온 요청만
        if denied:
            return denied
        f = await form_of(request)
        s = settings_or_none()
        if s is None:
            return go("purge_fail")
        year, name = int(s["school_year"]), (s.get("school_name") or "")
        if not (store.audited("export", year) and store.audited("archive", year)):
            return go("purge_order")                    # (1)·(2) 를 안 했으면 거절
        confirm = (f.get("confirm") or "").strip()
        if not name or confirm != name:
            return go("purge_confirm")                  # 학교 이름이 다르면 거절
        try:
            res = await run_in_threadpool(store.rollover_purge, year, confirm)
        except StoreError:
            return go("purge_fail")
        store.audit(user["uid"], "purge", year, {k: int(v) for k, v in (res or {}).items() if isinstance(v, (int, float))})
        return go("purge_ok")
```

- "①·② 를 했는가" 는 따로 표시를 두지 않고 **감사 기록**(`admin_audit`)에서 찾습니다. ① 을 하면 `store.audit(uid, "export", year, …)` 가 한 줄을 남기고, `audited("export", year)` 가 그 줄이 있는지 봅니다. 기록이 곧 증거입니다.
- `post_guard` 는 관리자인지, 그리고 요청이 **같은 사이트**(이 앱의 화면)에서 왔는지(`same_site`) 봅니다. 다른 사이트에 숨겨 둔 폼이 관리자 브라우저를 이용해 파기를 누르게 하는 공격(CSRF)을 막습니다.
- 감사 기록에는 **건수만** 남습니다. 이름·이메일은 남기지 않습니다.

### 2-2. DB: 이름과 학년도를 한 번 더

```sql
create or replace function rollover_purge(p_year integer, p_confirm text)
returns jsonb language plpgsql security definer set search_path = public, auth as $$
declare s school_settings; t uuid[]; res jsonb;
begin
  select * into s from school_settings where id = 1;
  if not found or coalesce(s.school_name, '') = '' or p_confirm is distinct from s.school_name
     or p_year <> s.school_year then
    raise exception 'confirm_mismatch: 학교 이름 또는 학년도가 설정과 다릅니다.';
  end if;
  res := rollover_preview(p_year);
  select coalesce(array_agg(uid), '{}') into t from rollover_targets(p_year);
  delete from counseling_notes where student_id = any(t) or teacher_id = any(t);   -- teacher_id 는 cascade 가 아님
  delete from auth.users where id = any(t);                                          -- profiles 이하 cascade
  delete from allowed_users where school_year <= p_year and role <> 'admin';
  delete from classes where school_year <= p_year;
  delete from class_settings;
  delete from calendar_exceptions;
  return res;
end $$;
```

- 앱이 이미 확인했어도 **DB 가 다시 확인**합니다. 앱 코드에 실수가 생기거나 누군가 서비스 키로 함수를 직접 불러도, 이름·학년도가 맞지 않으면 아무것도 지우지 않습니다.
- PostgreSQL 함수 하나는 **한 트랜잭션**입니다. 중간의 `delete` 하나가 실패하면 앞의 `delete` 도 모두 취소됩니다. "반쯤 지워진" 상태가 생기지 않습니다.
- 지우기 **전에** `rollover_preview` 로 건수를 세어 돌려줍니다. 앱은 그 건수를 감사 기록에 남깁니다.
- `delete from auth.users` 한 줄이 `profiles` 와, 그에 `on delete cascade` 로 묶인 풀이 기록·학급 구성·멘토 기록·오류 신고를 함께 지웁니다(12-1). 상담 메모의 `teacher_id` 는 cascade 가 아니라서(`references profiles(id)` 만 있음) **먼저** 직접 지웁니다. 두 줄의 순서가 바뀌면, 교사 계정을 지울 때 그 교사가 쓴 상담 메모가 외래 키에 걸려 함수 전체가 실패합니다.
- 함수 실행 권한은 `service_role` 에만 있습니다(`revoke … from public, anon, authenticated`). 학생 브라우저에서는 부를 수 없습니다.

### 2-3. 누구를 지우나: `rollover_targets`

```sql
  select p.id
    from profiles p
   where p.role in ('student', 'teacher')
     and not exists (select 1 from allowed_users a
                      where a.email = lower(p.email) and (a.role = 'admin' or a.school_year > p_year))
```

- 관리자는 지우지 않습니다.
- **새 학년도 명단에 이미 오른 사람**(`school_year > p_year`)도 지우지 않습니다. 같은 학교에서 다음 해를 이어 가는 경우, 새 명단을 먼저 올리고 파기해도 계속 다니는 학생은 남습니다.


## 3. ① 내보내기와 ② 익명 통계

### 3-1. ① 내보내기: zip 하나에 CSV 12개

```python
# (파일 이름, 조회 경로, 꼭 있어야 하는지)
EXPORTS = [
    ("allowed_users.csv", "allowed_users?select=*&order=email.asc", True),
    ("profiles.csv", "profiles?select=id,email,name,role,created_at&order=id.asc", True),
    ...
    ("answer_log.csv", "answer_log?select=*&order=answered_at.asc", True),
    ("counseling_notes.csv", "counseling_notes?select=*&order=created_at.asc", True),
    ...
    ("question_issue_reports.csv", "question_issue_reports?select=*&order=created_at.asc", False),
    ("question_flags.csv", "question_flags?select=*&order=qid.asc", False),
]
```

- 세 번째 값이 `False` 인 표(멘토·신고 등)는 해당 SQL 을 실행하지 않은 학교에서도 앱이 돌도록, **없으면 건너뛰고** `README.txt` 에 "건너뜀" 으로 적습니다. `True` 인 표가 실패하면 내보내기 전체를 멈춥니다. 반쪽짜리 인계 자료를 받은 줄 모르고 파기하는 일을 막습니다.
- 모든 CSV 는 UTF-8(BOM) 이라 엑셀에서 바로 열립니다(15-9).
- `student_id` 같은 id 는 `profiles.csv` 의 `id` 와 이어 이름을 찾습니다. `profiles.csv` 가 **열쇠 파일**입니다.
- 파일 이름은 `tutor_2026_export_20270226.zip` 처럼 학년도와 날짜가 붙습니다.
- zip 은 서버에 저장하지 않고 바로 내려보냅니다. **개인정보가 든 파일**이니 학교 지침대로 인계하고 개인 PC 에서는 지웁니다.

각 CSV 의 열 설명은 `docs/100_학년도_전환_가이드.md` 2절에 표로 있습니다.

### 3-2. ② 익명 통계: 문항별 숫자만 남기기

```sql
  insert into item_stats_archive (school_year, qid, answers, correct, students, reports, archived_at)
  select p_year, s.qid, s.answers, s.correct, s.students, coalesce(r.n, 0), now()
    from (select qid, count(*) as answers, count(*) filter (where correct) as correct,
                 count(distinct student_id) as students
            from answer_log group by qid) s
    left join (select qid, count(*) as n from question_issue_reports group by qid) r on r.qid = s.qid
  on conflict (school_year, qid) do update
     set answers = excluded.answers, correct = excluded.correct, students = excluded.students,
         reports = excluded.reports, archived_at = now();
```

풀이 기록(누가 언제 무엇을 맞혔나)은 지우지만, **문항마다 몇 번 풀렸고 몇 번 맞았나**는 남깁니다. 학생 id 가 없으니 개인정보가 아닙니다. 다음 해에 "정답률이 너무 낮은 문항", "신고가 많았던 문항" 을 찾는 근거가 됩니다. `on conflict … do update` 라 두 번 눌러도 같은 결과입니다(12-1 의 멱등성).


## 4. ③ 파기 뒤에 남는 것과 지워지는 것

| 남는 것 | 지워지는 것 |
|---|---|
| 문항·해설·단원·그림 | 관리자가 아닌 학생·교사의 로그인 계정과 계정 정보 |
| 숨긴 문항 목록(`question_flags`) | 풀이 기록, 학급 구성, 멘토 신청·기록, 오류 신고 |
| 익명 통계(`item_stats_archive`) | 상담 메모 |
| 관리자 계정·관리자 명단 행 | 그 학년도까지의 명단(관리자 제외)과 학급 |
| 감사 기록, 학교 설정 | 학급 멘토 설정, 학사 일정(`calendar_exceptions`) |
| | 학교 밖 접속 허락(`remote_access`) |

맨 아래 두 칸은 12-10 에 생긴 기능과 관련됩니다(13-4). 학사 일정은 **예전 학교의** 시험·방학 날짜라 함께 지우는 것이 맞고, 새 학교에서 나이스로 다시 가져옵니다. 학교 밖 접속 허락은 `remote_access.email` 이 `allowed_users(email)` 에 `on delete cascade` 로 묶여 있어 명단 행이 지워질 때 함께 지워집니다. 기간이 지나면 끝나는 임시 허락이라 ① 내보내기에는 들어가지 않습니다.


## 5. 파기 직후: 비밀 값 바꾸기

예전 학교에서 쓰던 비밀 값은 새 학교에 그대로 가져가지 않습니다. 예전 학교 PC 나 공유 문서 어딘가에 남아 있을 수 있기 때문입니다.

| 비밀 값 | 바꾸는 곳 | 바꾼 뒤 |
|---|---|---|
| `SUPABASE_SERVICE_KEY` | Supabase → Project Settings → API Keys 에서 새 secret key 를 만들고 옛 키 삭제 | HF Secret 갱신 |
| `APP_SECRET` | 새 무작위 값(아래 명령) | HF Secret 갱신. 로그인 쿠키가 모두 풀려 다시 로그인 |
| `REPORT_NOTIFY_TOKEN` | Apps Script 스크립트 속성과 HF Secret **둘 다** 같은 새 값 | 시험 신고로 알림 메일 확인 |

무작위 값은 Python 으로 만듭니다. 43자가 나오며, 화면에만 출력되니 바로 HF Secret 에 붙여 넣고 창을 닫습니다.

```powershell
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

HF Secret 을 바꾸면 Space 가 다시 시작합니다(12-4). 내 PC 의 `.env` 도 같이 바꿉니다.

### 5-1. 학교가 바뀌면 함께 바꿀 설정 (가이드 이후 생긴 것)

`docs/100` 은 12-08 에 썼고, 12-10·12-11 에 학교에 묶인 설정이 늘었습니다. 학교를 옮길 때는 이것도 바꿉니다.

| 설정 | 무엇 | 새 학교에서 |
|---|---|---|
| `NEIS_SCHOOL` (Variable) | 나이스 교육청·학교 코드 `X00:0000000` | 새 학교 코드로 → Restart → `/admin/calendar` 에서 학사 일정 다시 가져오기(13-4) |
| `ALLOWED_NETWORKS` (Secret) | 학교 와이파이 공인 IP | 새 학교에서 공인 IP 를 확인해 입력. 비워 두면 제한이 꺼짐(13-4) |
| 오늘 점심 카드 | `NEIS_SCHOOL` 을 함께 씀 | 위를 바꾸면 따라 바뀜 |


## 6. ④ 새 학교 정보와 명단 올리기

### 6-1. 명단 CSV 형식

```text
학생: name,grade,class,number,email
교사: name,grade,class,subject,email
```

- 학교에서 받는 명단에는 보통 gmail 이 없습니다. 학생 이메일은 **`@gmail.com` 만** 받으므로 학생에게 gmail 주소를 받아 `email` 열에 넣습니다.
- 엑셀에서 "CSV(쉼표로 분리)" 로 저장해도 됩니다. UTF-8 과 엑셀 기본 형식(CP949)을 둘 다 읽습니다(15-9).
- 파일 하나 1 MB, 한 번에 3000명까지입니다.
- 담임 교사는 `grade`·`class` 를 적고, 비담임은 비워도 됩니다.

### 6-2. 미리보기 → 올리기 두 단계

```python
        token = secrets.token_urlsafe(16)
        PENDING[token] = (user["uid"], rows, now + PENDING_TTL)
        out += ('<form method="post" action="/admin/year/roster/apply"><input type="hidden" name="token" value="' + token + '">'
                "<button>\u2705 이대로 명단 올리기</button></form>"
                '<p class="muted">10분 안에 눌러 주세요. 파일은 서버에 저장하지 않아요.</p></div>')
```

- 파일을 고르면 먼저 **미리보기**(학생·교사·관리자 수, 학급별 인원, 고칠 곳)를 보여 줍니다. 고칠 곳이 하나라도 있으면 올리기 버튼이 나오지 않습니다.
- 검증된 명단은 서버 메모리에 **10분**(`PENDING_TTL = 600`) 동안만, 올린 관리자 id 와 함께 둡니다. 다른 관리자의 토큰이나 시간이 지난 토큰으로는 올릴 수 없습니다.
- 관리자 본인 이메일이 명단에 교사로 적혀 있어도 **관리자로 유지**합니다. 본인 계정이 잠기는 사고를 막습니다.
- 올리면 `allowed_users` 에 이메일 기준으로 덮어쓰고(`on_conflict=email`, `merge-duplicates`), `sync_roster` 로 이미 가입한 사람의 역할·학급을 명단대로 맞춥니다.
- 명단에 오르기 **전에** 로그인한 학생은 "허용 명단에 없는 계정" 으로 거절됩니다(11-2 의 `not_allowed`). 명단을 올린 뒤 다시 로그인하면 됩니다.

새 학교에서 쓰기 전에 학교의 **이용 승인**과 학생·보호자의 **개인정보 수집·이용 동의**(국외 서버 이용, 보유 기간 포함)를 받아 둡니다.


## 7. 테스트로 확인하기

```powershell
cd D:\math20261127
python -m unittest tests.test_admin_year tests.test_roster
```

```text
..............................
----------------------------------------------------------------------
Ran 30 tests in 0.126s

OK
```

가짜 저장소(11-3 의 `FakeStore` 방식)를 쓰므로 실제 DB 는 지우지 않습니다. 파기 관련 테스트 네 개가 2-1 의 확인을 하나씩 시험합니다.

```python
    def test_requires_export_and_archive_first(self):
        self.assertEqual(self.purge()["loc"], "/admin/year?msg=purge_order")
        self.post("/admin/year/export")
        self.assertEqual(self.purge()["loc"], "/admin/year?msg=purge_order")
        self.assertFalse(any(c[0] == "purge" for c in self.store.calls))

    def test_wrong_confirm(self):
        self.post("/admin/year/export")
        self.post("/admin/year/archive")
        for bad in ("", "가나고", "가나고등학교 "[:-2]):
            self.assertEqual(self.purge(bad)["loc"], "/admin/year?msg=purge_confirm", bad)
        self.assertFalse(any(c[0] == "purge" for c in self.store.calls))
```

| 테스트 | 확인하는 것 |
|---|---|
| `test_requires_export_and_archive_first` | ① 만 하고 ② 를 안 했으면 거절하고, DB 함수를 부르지도 않음 |
| `test_wrong_confirm` | 빈 칸, 일부만, 끝 글자가 빠진 이름(`"가나고등학교 "[:-2]` → "가나고등학") 거절 |
| `test_purge_runs` | 앞뒤 공백은 허용(`.strip()`), 감사 기록에 `purge` |
| `test_purge_failure` | DB 가 실패하면 "아무것도 지워지지 않았어요", 감사 기록도 남기지 않음 |

테스트의 학교 이름 "가나고등학교" 는 지어낸 이름입니다.

### 7-1. 실제 전환 전에 한 번 더

테스트는 앱 코드만 확인합니다. SQL 함수가 실제 DB 에서 맞게 지우는지는 확인하지 않습니다. ③ 은 그 학년도의 **모든** 학생을 지우므로 학기 중에 시험할 수 없습니다. 학기 중에 할 수 있는 확인은 ③ 의 **🔍 지울 내용 미리보기**(지우지 않고 건수만 셈)이고, 실제 전환 날에는 Supabase 백업을 받은 뒤에 진행합니다.


## 핵심 설명

- **문항은 잇고 개인정보는 끊는다.** 문항·해설·숨김 목록·익명 통계는 남기고, 학생·교사 계정과 그 기록은 인계 뒤 파기합니다.
- **순서: ① → ② → ③ → ④.** 앱은 감사 기록으로 ①·② 를 확인하고, DB 함수는 학교 이름·학년도를 다시 확인합니다.
- **되돌릴 수 없는 작업의 안전장치:** 미리보기, 이름 직접 입력, 한 트랜잭션, 관리자·같은 사이트만, `service_role` 만 실행, 건수만 남는 감사 기록.
- **파기 직후 비밀 값 교체.** 학교가 바뀌면 `NEIS_SCHOOL`·`ALLOWED_NETWORKS` 도 바꿉니다.
- **명단은 미리보기 → 10분 안에 올리기.** 학생은 gmail 만, 관리자 본인은 관리자로 유지.

## 직접 해 보기

1. `python -m unittest -v tests.test_admin_year` 를 실행해 테스트 이름과 결과를 읽어 봅니다.
2. `rollover_purge` 에서 `delete from counseling_notes` 와 `delete from auth.users` 의 순서를 바꾸면 무엇이 달라질지 2-2 를 보고 설명해 봅니다.
3. 운영 중인 앱에서 `/admin/year` 의 ③ 🔍 지울 내용 미리보기만 눌러, 지금 파기한다면 몇 건이 지워지는지 확인합니다. (파기 버튼은 누르지 않습니다.)

## 2권에서 더 보기

- 2권 09-3 "학년도 전환": `/admin/year` 화면을 ①~④ 순서로 눌러 보는 실습.
