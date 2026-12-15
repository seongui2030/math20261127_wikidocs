코드를 고친 뒤 "다른 곳이 망가지지 않았나" 를 사람이 화면을 눌러 가며 확인하면 시간이 오래 걸리고 빠뜨리기 쉽습니다. 이 앱은 그 확인을 **자체 테스트** 482개에 맡깁니다. 명령 한 줄, 약 17초면 채점·출제·로그인·대시보드·그림·학사 일정·와이파이 제한까지 모두 다시 확인합니다. 인터넷도, Supabase 키도 필요 없습니다.

## 이 장에서 배울 것

- `python -m unittest discover -s tests` 와 결과 읽기
- 파일 하나·테스트 하나만 골라 돌리기
- 실패했을 때 출력에서 원인 찾기
- 가짜 저장소(`FakeStore`)와 가짜 네트워크(`mock`)로 DB·인터넷 없이 시험하는 방법
- 테스트 파일 구성과, 테스트를 먼저 쓰는 작업 순서

## 다룰 소스코드

앱 저장소(`math20261127`) 기준 경로입니다.

- `tests/test_engine.py` — 채점·출제 엔진 단위 시험
- `tests/test_dashboards.py` — 대시보드와 권한 시험(`FakeStore`, `call`)
- `tests/test_images.py` — 그림 불러오기 시험(`mock` 으로 가짜 인터넷)


## 1. 전체 테스트 돌리기

앱 저장소 폴더에서 가상환경을 켜고 실행합니다.

```powershell
cd D:\math20261127
.\.venv\Scripts\Activate.ps1
python -m unittest discover -s tests
```

집필 때(12-11) 실행한 결과의 마지막 줄들입니다.

```text
----------------------------------------------------------------------
Ran 482 tests in 17.579s

OK
```

- `discover -s tests`: `tests` 폴더에서 `test_` 로 시작하는 파일을 모두 찾아(**discover**) 그 안의 `test_` 로 시작하는 함수를 모두 실행합니다.
- `Ran 482 tests`: 실행한 테스트 수. 기능을 더할 때마다 늘어납니다(이 글을 쓸 때 학교 저장소는 482개, 2권 실습 압축파일 12-15 판은 491개, 1권 실습 압축파일 12-15 판은 536개).
- **`OK`** 이면 모두 통과. 하나라도 틀리면 `FAILED (failures=1)` 처럼 나옵니다(3절).

### 1-1. 중간에 보이는 `[조회 실패]` 줄은 오류가 아닙니다

실행하는 동안 이런 줄이 섞여 나옵니다.

```text
[조회 실패] 표=mentoring_log 상태=500 코드=None 내용=None
[기록 실패] answer_log 저장에 실패했어요. db/004_records.sql 을 실행했는지 확인하세요.
[로그인 거절] 사유=pkce_cookie_missing 접속주소=None
[그림 실패] aihub/b/a.png: OSError 일시적인 네트워크 오류 | 주소 https://example.test/storage/figures/aihub/b/a.png
```

테스트가 **일부러 실패 상황을 만들어** "DB 가 500 을 돌려주면 친절한 안내가 나오는가", "그림 받기가 한 번 실패해도 다음에 다시 시도하는가" 를 확인할 때, 앱이 찍는 진단 줄입니다. 운영에서 같은 상황이 생기면 Space 의 Logs 에 똑같은 줄이 남습니다(12-5). 판정은 **마지막 줄(`OK` / `FAILED`)** 로만 합니다.


## 2. 골라서 돌리기

전체가 17초라 자주 돌려도 되지만, 한 파일을 고치는 동안에는 그 파일의 테스트만 돌리면 더 빠릅니다.

| 하고 싶은 것 | 명령 |
|---|---|
| 파일 하나 | `python -m unittest tests.test_engine` |
| 파일 하나, 테스트 이름까지 보기 | `python -m unittest tests.test_images -v` |
| 이름에 낱말이 든 테스트만 | `python -m unittest discover -s tests -k student_cannot -v` |
| 처음 실패에서 멈추기 | `python -m unittest discover -s tests -f` |

```text
PS> python -m unittest tests.test_engine
...............................
----------------------------------------------------------------------
Ran 31 tests in 0.392s

OK
```

점 하나(`.`)가 통과한 테스트 하나입니다. `-v`(verbose)를 주면 이름과 결과가 한 줄씩 나옵니다.

```text
PS> python -m unittest tests.test_images -v
test_bad_path_returns_none_without_request (tests.test_images.ImagesTest.test_bad_path_returns_none_without_request) ... ok
test_base_url_whitespace_is_stripped (tests.test_images.ImagesTest.test_base_url_whitespace_is_stripped)
Space 변수에 붙여 넣을 때 섞인 공백·줄바꿈 때문에 Storage 가 400 을 돌려주던 문제 (12-08 로그) ... ok
test_failure_is_not_cached (tests.test_images.ImagesTest.test_failure_is_not_cached) ... ok
test_http_error_logs_reason_from_body (tests.test_images.ImagesTest.test_http_error_logs_reason_from_body) ... ok
test_success_is_cached_and_sends_user_agent (tests.test_images.ImagesTest.test_success_is_cached_and_sends_user_agent) ... ok

----------------------------------------------------------------------
Ran 5 tests in 0.025s

OK
```

두 번째 테스트처럼 함수 첫 줄에 설명 문자열(docstring)을 적어 두면 `-v` 출력에 함께 나옵니다. **왜 이 테스트가 생겼는지**(12-08 의 실제 신고)를 적어 두면, 나중에 이 테스트가 실패했을 때 무엇을 지키던 테스트인지 바로 압니다.


## 3. 실패했을 때 출력 읽기

실패한 모습을 보려고, 앱 코드는 그대로 두고 **기대가 틀린** 테스트를 저장소 밖에 하나 만들어 돌렸습니다. "`1/3` 도 `1/2` 의 정답이어야 한다" 는 틀린 기대입니다.

```python
class GradeTests(unittest.TestCase):
    def test_short_answer_equivalences(self):
        q = {"qtype": "short_answer", "answer": "\\frac{1}{2}", "accepted_answers": []}
        self.assertTrue(grade(q, "0.5"))
        self.assertTrue(grade(q, "1/3"))      # 일부러 틀린 기대: 1/3 도 정답이어야 한다?
```

```text
F
======================================================================
FAIL: test_short_answer_equivalences (test_fail_demo.GradeTests.test_short_answer_equivalences)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "…\test_fail_demo.py", line 9, in test_short_answer_equivalences
    self.assertTrue(grade(q, "1/3"))      # 일부러 틀린 기대: 1/3 도 정답이어야 한다?
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError: False is not true

----------------------------------------------------------------------
Ran 1 test in 0.261s

FAILED (failures=1)
```

위에서 아래로 이렇게 읽습니다.

1. **`FAIL: 테스트이름 (파일.클래스.테스트이름)`** — 어느 테스트인가.
2. **`File …, line 9`** 과 그 줄 — 어느 줄의 기대가 틀렸나. `0.5` 줄(8번)은 통과하고 `1/3` 줄(9번)에서 멈췄습니다.
3. **`AssertionError: False is not true`** — 무엇을 기대했고 실제로 무엇이 나왔나. `assertTrue` 는 참을 기대했는데 `grade` 가 `False` 를 돌려줬습니다.
4. 마지막 **`FAILED (failures=1)`**. `failures` 는 기대가 틀린 것, `errors` 는 테스트 도중 예외가 난 것(예: 함수가 아직 없어 `ImportError`)입니다.

그다음 판단은 사람이 합니다. **코드가 틀렸나, 기대(테스트)가 틀렸나?** 여기서는 `1/3` 이 `1/2` 의 정답이 아니므로 테스트가 틀렸습니다. 실제 작업에서 테스트를 고쳐 통과시키는 일은 "규칙을 바꾸기로 결정했을 때" 만 합니다(15-8 장면 10).

> **덤: 백슬래시 조심.** 이 테스트를 처음 만들 때 셸의 here-document 로 파일을 썼더니 `"\\frac{1}{2}"` 의 백슬래시가 하나로 줄어 `"\frac{1}{2}"` 가 저장됐습니다. 파이썬 문자열에서 `\f` 는 **폼 피드**라는 제어 문자라서, 정답이 `"␌rac{1}{2}"` 가 되어 `0.5` 줄부터 실패했습니다. LaTeX 가 든 테스트는 `"\\frac"` 처럼 백슬래시를 두 번 쓰거나 `r"\frac"`(raw 문자열)로 씁니다. 그리고 셸 명령이 아니라 편집기로 파일을 저장합니다.


## 4. DB 없이 시험하는 방법 ①: 가짜 저장소 `FakeStore`

대시보드(`/me`, `/teacher`, `/admin`)는 Supabase 에서 명단과 풀이 기록을 읽어 화면을 만듭니다. 테스트마다 진짜 DB 에 접속하면 느리고, 키가 필요하고, 데이터가 바뀌면 결과도 바뀝니다. 그래서 **같은 이름의 메서드를 가진 가짜 저장소**를 만들어 끼웁니다.

`tests/test_dashboards.py` 에서 줄여 옮깁니다(관리자 이메일은 가렸습니다).

```python
CFG = auth.Config(supabase_url="https://x.supabase.co", auth_key="k", service_key="sb_secret_k",
                  secret="s" * 32, base_url="http://localhost:7860")
TODAY = today_kst().isoformat()


class FakeStore(Store):
    def __init__(self):
        super().__init__(CFG)
        self.notes_added, self.active_set, self.role_set = [], [], []
        self.classes = [{"id": "c1", "school_year": 2026, "grade": 1, "class_no": 3}]
        self.students = [{"id": "s1", "name": "김하나", "email": "a@x", "class_id": "c1", "student_no": 1},
                         {"id": "s2", "name": "이둘", "email": "b@x", "class_id": "c1", "student_no": 2}]
        self.rows = [{"student_id": "s1", "day": TODAY, "unit_id": "U1", "qid": f"Q{i}", "phase": "ladder",
                      "correct": True, "level": "low", "answered_at": TODAY + "T12:00"} for i in range(3)]
        ...

    def classes_for(self, user): return self.classes if user["role"] == "admin" or user["uid"] == "t1" else []
    def students_of(self, ids): return [s for s in self.students if s["class_id"] in ids]
    def answers_of(self, uid, since): return [r for r in self.rows if r["student_id"] == uid]
    def add_note(self, sid, tid, reason, note, fu): self.notes_added.append((sid, tid, reason, note, fu)); return True
    ...
    def reports_ready(self): return False                     # 오류 신고 표(db/008) 없음 (실제 네트워크 호출 방지)
```

- **`class FakeStore(Store)`**: 진짜 `Store` 를 물려받고, 테스트에 필요한 메서드만 **같은 이름으로 다시 정의**(오버라이드)합니다. 대시보드 코드는 진짜인지 가짜인지 모른 채 `store.students_of(...)` 를 부릅니다.
- 데이터는 **파이썬 목록**입니다. 1학년 3반(`c1`), 학생 둘(김하나·이둘), 김하나가 오늘 맞힌 문제 셋. 테스트를 읽는 사람이 "이 상황에서는 이렇게 보여야 한다" 를 머릿속으로 계산할 수 있을 만큼 작게 둡니다.
- **`add_note` 는 저장하는 대신 기록만** 합니다(`notes_added`). 테스트는 "상담 메모 저장이 **불렸는가**, 무슨 값으로" 를 이 목록으로 확인합니다.
- 키는 `"sb_secret_k"`, 주소는 `x.supabase.co` 같은 **가짜 값**입니다. 테스트 파일은 GitHub 에 올라가므로 진짜 키를 넣지 않습니다.

### 4-1. 브라우저 없이 화면 요청하기

서버도 켜지 않습니다. 앱(ASGI 함수)을 직접 불러 응답을 받는 도우미 `call` 과, 로그인 쿠키를 만들어 주는 `cookie_for` 를 둡니다.

```python
def cookie_for(uid, role, email="x@x"):
    tok = auth.sign({"uid": uid, "email": email, "name": "테스트", "role": role}, CFG.secret, 600)
    return {auth.SESSION_COOKIE: tok}


def make_app(store, on_mentor_change=None, question_pool=None):
    app = Starlette(routes=[Route(p, fn, methods=m) for p, fn, m in
                            dashboards.routes(CFG, store, on_mentor_change, question_pool)])
    return Guard(app, secret=CFG.secret)
```

- `cookie_for("s1", "student")`: 구글 로그인을 거치지 않고, 10-1 의 **서명 쿠키**를 테스트용 비밀값으로 직접 만듭니다. 역할만 바꾸면 학생·교사·관리자를 모두 흉내 낼 수 있습니다.
- `make_app`: 운영과 **같은** 대시보드 경로와 **같은** 문지기 `Guard`(10-2)를 조립합니다. 그래서 테스트가 확인한 권한 규칙이 운영에서도 그대로입니다.

### 4-2. 권한 테스트 읽기

```python
class TestDashboards(unittest.TestCase):
    def setUp(self):
        self.store = FakeStore()
        self.app = make_app(self.store)
        self.stu = cookie_for("s1", "student")
        self.tea = cookie_for("t1", "teacher")
        self.adm = cookie_for("a1", "admin", "〈관리자 이메일〉")

    def test_login_required(self):
        for p in ("/me", "/me/stuck", "/me/stuck/question", "/teacher", "/admin", "/teacher/student"):
            r = run(call(self.app, p))
            self.assertEqual((r["status"], r["loc"]), (303, "/login"), p)

    def test_student_cannot_open_teacher_or_admin(self):
        for p in ("/teacher", "/admin"):
            self.assertEqual(run(call(self.app, p, cookies=self.stu))["status"], 403)

    def test_teacher_cannot_open_other_class_student(self):
        r = run(call(self.app, "/teacher/student", cookies=self.tea, query="id=zzz"))
        self.assertEqual(r["status"], 403)

    def test_html_escaped(self):
        self.store.students[0]["name"] = "<script>alert(1)</script>"
        r = run(call(self.app, "/teacher", cookies=self.tea))
        self.assertNotIn("<script>alert(1)", r["text"])
        self.assertIn("&lt;script&gt;", r["text"])

    def test_db_failure_shows_friendly_error(self):
        from app.store import StoreError

        def boom(*a, **k):
            raise StoreError("x")
        self.store.answers_of = boom
        r = run(call(self.app, "/me", cookies=self.stu))
        self.assertEqual(r["status"], 503)
        self.assertIn("불러오지 못했어요", r["text"])
```

| 테스트 | 지키는 것 |
|---|---|
| `test_login_required` | 로그인 안 한 사람은 어느 화면이든 `/login` 으로 (11-2 4절의 `curl.exe` 확인과 같은 내용을 자동으로) |
| `test_student_cannot_open_teacher_or_admin` | 학생 쿠키로 교사·관리자 화면은 403 |
| `test_teacher_cannot_open_other_class_student` | 담임은 **자기 반** 학생만 (없는 학생 `zzz` → 403) |
| `test_html_escaped` | 학생 이름에 HTML 이 들어 있어도 화면에서 **실행되지 않고 글자로** 보임 |
| `test_db_failure_shows_friendly_error` | DB 가 실패하면 오류 화면 대신 "불러오지 못했어요"(503) |

마지막 테스트는 `self.store.answers_of = boom` 한 줄로 **DB 고장을 흉내** 냅니다. 진짜 Supabase 로는 일부러 고장 내기 어려운 상황을, 가짜 저장소로는 한 줄로 만들 수 있습니다. 1-1 의 `[조회 실패]` 줄들이 이런 테스트에서 나옵니다.

`setUp` 은 **테스트 하나마다 새로** 실행됩니다. 그래서 한 테스트가 학생 이름을 `<script>` 로 바꿔도 다음 테스트는 원래의 김하나로 시작합니다. 테스트끼리 서로 영향을 주지 않아야, 어떤 순서로 돌려도 같은 결과가 나옵니다.


## 5. 인터넷 없이 시험하는 방법 ②: `mock` 으로 가짜 응답

그림은 Storage 에서 인터넷으로 받습니다(15-9 의 5절). 테스트에서는 `unittest.mock` 으로 **인터넷 함수 자체를 바꿔치기** 합니다. `tests/test_images.py` 입니다.

```python
class ImagesTest(unittest.TestCase):
    def setUp(self):
        images._fetch.cache_clear()
        self.env = mock.patch.dict(os.environ, {"FIGURE_BASE_URL": "https://example.test/storage/figures/"})
        self.env.start()

    def tearDown(self):
        self.env.stop()
        images._fetch.cache_clear()

    def test_failure_is_not_cached(self):
        calls = []

        def urlopen(req, timeout=None):
            calls.append(req)
            if len(calls) == 1:
                raise OSError("일시적인 네트워크 오류")
            return FakeResp(png_bytes())
        with mock.patch.object(images.urllib.request, "urlopen", urlopen):
            self.assertIsNone(images.load_stack(["aihub/b/a.png"]))
            im = images.load_stack(["aihub/b/a.png"])
        self.assertIsNotNone(im)
        self.assertEqual(im.size, (4, 3))
        self.assertEqual(len(calls), 2)
```

- **`mock.patch.dict(os.environ, {...})`**: 테스트 동안에만 환경변수 `FIGURE_BASE_URL` 을 가짜 주소로 바꿉니다. `tearDown` 의 `stop()` 으로 원래대로 돌립니다. 내 PC 에 진짜 값이 있어도 테스트 결과가 같아집니다.
- **`mock.patch.object(images.urllib.request, "urlopen", urlopen)`**: `with` 블록 안에서는 진짜 인터넷 요청 대신 **우리가 만든 `urlopen`** 이 불립니다. 첫 요청은 네트워크 오류, 두 번째는 4×3 크기의 흰 PNG 를 돌려줍니다.
- 확인하는 것: 첫 번째는 실패(`None`), 두 번째는 **다시 요청해서** 성공, 요청은 모두 2번. 즉 "실패는 기억(캐시)하지 않는다" 입니다. 12-08 에 학생이 "그림이 안 나와요" 를 신고한 뒤, 일시적인 실패가 서버를 다시 켤 때까지 계속 남는 문제를 고치며 이 테스트를 먼저 썼습니다(09-3).
- `_fetch.cache_clear()`: 4절의 `setUp` 처럼, 앞 테스트가 받아 둔 그림 기억이 다음 테스트에 섞이지 않게 비웁니다.

같은 방법으로 나이스 급식·학사일정(15-7, 15-8)도 진짜 나이스에 접속하지 않습니다. 나이스를 부르는 함수(`fetch_json` 등)를 `mock` 으로 바꿔 **테스트 안에 적어 둔 가짜 응답 행**을 돌려주게 하고, 학교 코드도 가짜 값(`X00:0000000`)을 씁니다. 인터넷에 접속하려 하면 바로 실패하게 만든 테스트도 있습니다(`side_effect=AssertionError("인터넷에 접속하면 안 됨")`).


## 6. 테스트 파일 구성

`tests` 폴더의 파일과 테스트 수입니다(12-11, 모두 482개). 1권 실습 압축파일 12-15 판은 537개입니다. 표와 다른 점은 `test_demo` 가 30개이고, 표에 없는 `test_question_picture` (16), `test_ebsi_add_check` (25), `test_ops_state` (18), `test_survey_labels` (3) 이 더 있으며, `test_practice_zip` (9) 은 들어 있지 않다는 것입니다.

| 영역 | 파일 (테스트 수) | 지키는 것 |
|---|---|---|
| 채점·출제 | `test_engine` (31), `test_tutor` (10), `test_main_levels` (2) | 정답 동치(`1/2`=`0.5`)·학습 사다리, 풀이 흐름에서 정답이 새지 않음·기록 한 번만, 있는 난이도 카드만 보이기 |
| 풀이 화면 | `test_main_intent` (11), `test_main_preview` (6), `test_main_topbar` (8), `test_main_report` (13), `test_main_mentoring` (4) | 자연어로 시작하기 입력상자, 주관식 답 미리보기, 위쪽 사용자 줄·메뉴, 오류 신고 버튼, 멘토 안내 |
| 로그인·권한 | `test_auth` (18), `test_network` (25) | PKCE·서명 쿠키, 학교 와이파이 제한 |
| 대시보드 | `test_dashboards` (73), `test_admin_year` (24), `test_stats` (19) | 학생·담임·관리자 화면, 학년도 전환, 통계 |
| 멘토링 | `test_belts` (5), `test_mentor_class_scenario` (18) | 띠, 반별 멘토 연결 시나리오 |
| DB 연결 | `test_store` (23), `test_roster` (6) | PostgREST 주소·페이지 나누기, 명단 올리기 |
| 오류 신고 | `test_reports` (16), `test_report_lookup` (10) | 신고 저장·숨김, 신고 CSV → 로컬 원본 문항 찾기(13-1) |
| 그림 | `test_images` (5) | Storage 그림 받기 |
| 학사 일정·급식 | `test_school_calendar` (23), `test_neis_schedule` (27), `test_meal` (16) | CSV 학사 일정, 나이스 학사일정, 오늘 점심 카드 |
| 데이터 | `test_area_names` (5), `test_elementary` (38) | 영역 카드 이름(수학Ⅰ→대수 등), 초등 3~6학년 정규화·단원·퇴역 안전장치 |
| 체험·연수 | `test_demo` (28), `test_practice_data` (9), `test_practice_zip` (9) | 체험 모드·안전장치, 예시 데이터, 실습 압축파일 |

파일 이름만 보아도 앱의 어느 부분을 지키는지 알 수 있게 `test_<지키는 것>.py` 로 짓습니다. 새 기능을 만들면 새 파일을, 기존 기능을 고치면 그 파일에 테스트를 더합니다.


## 7. 테스트를 먼저 쓰는 순서

11장 첫 쪽의 작업 순서(계획 → 승인 → **테스트 먼저** → 구현)에서 테스트가 하는 일은 이렇습니다.

1. **빨강**: 바라는 동작을 테스트로 먼저 씁니다. 아직 구현이 없으니 실패합니다. 실패하는 것을 **눈으로 확인**합니다. 처음부터 통과하는 테스트는 아무것도 확인하지 못하는 테스트일 수 있습니다.
2. **초록**: 그 테스트가 통과할 만큼만 구현합니다.
3. **회귀**: 전체 테스트(`discover -s tests`)를 돌려 다른 곳이 망가지지 않았는지 확인합니다. 482개가 모두 `OK` 여야 커밋·배포합니다.

이 순서를 실제 기능 하나로 처음부터 끝까지 따라간 기록이 15-7(오늘 점심 카드)과 15-8(나이스 학사일정)입니다. 신고로 찾은 결함도 같은 순서입니다. 먼저 **결함을 재현하는 테스트**를 써서 빨강을 보고, 고쳐서 초록으로 만듭니다. 그 테스트는 남아서, 같은 결함이 다시 생기면 바로 알려 줍니다(2절의 `test_base_url_whitespace_is_stripped`).


## 핵심 설명

- **판정은 마지막 줄.** `OK` 면 통과, `FAILED (failures=…, errors=…)` 면 실패입니다. 중간의 `[조회 실패]` 같은 줄은 테스트가 일부러 만든 실패 상황의 진단 기록입니다.
- **실패 출력은 위에서 아래로.** 어느 테스트(`FAIL:`) → 어느 줄(`line N`) → 무엇이 달랐나(`AssertionError`). 그다음 코드와 테스트 중 무엇이 틀렸는지는 사람이 판단합니다.
- **가짜로 바꿔 끼우기.** DB 는 `FakeStore`(같은 이름의 메서드), 인터넷은 `mock.patch`(함수 바꿔치기), 환경변수는 `mock.patch.dict`. 그래서 키·인터넷 없이 17초에 482개를 확인하고, 고장 상황도 한 줄로 만듭니다.
- **운영과 같은 조립.** `make_app` 은 운영과 같은 경로와 `Guard` 를 씁니다. 가짜는 저장소뿐이라, 테스트가 확인한 권한 규칙이 운영에서도 그대로 지켜집니다.
- **테스트마다 새로.** `setUp`·`tearDown` 으로 테스트끼리 영향을 주지 않게 합니다.

## 직접 해 보기

1. 전체 테스트를 돌려 `Ran 482 tests … OK` 를 확인합니다(2권 실습 압축파일 12-15 판이라면 491개, 1권 실습 압축파일 12-15 판이라면 537개).
2. `python -m unittest discover -s tests -k html_escaped -v` 로 테스트 하나만 돌려 봅니다.
3. `tests/test_engine.py` 의 `test_short_answer_equivalences` 에서 `"0.51"` 을 정답 목록 쪽 튜플로 옮겨 저장하고, 그 파일만 돌려 실패 출력을 3절처럼 읽어 봅니다. 끝나면 **반드시 되돌리고**(`git checkout -- tests/test_engine.py`) 다시 통과하는지 확인합니다.
4. `FakeStore` 의 학생 이름을 바꾸면 어떤 테스트가 실패할지 먼저 예상한 뒤, 실제로 돌려 맞는지 확인합니다(확인 뒤 되돌리기).

## 2권에서 더 보기

- 2권 01-3 "패키지 설치와 자체 테스트": 실습 압축파일에서 처음 돌리는 491개 테스트(12-15 판).
- 2권 10-8: 테스트를 먼저 쓰는 순서를 오늘 점심 카드로 직접 해 보는 실습(빨강 16 → 초록 16).
- 2권 10-9: 숨은 테스트로 학생 과제를 채점하는 방법.
