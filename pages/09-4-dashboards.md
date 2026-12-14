풀이 화면(`/app`)이 "지금 이 문제" 를 다룬다면, 대시보드는 "그동안의 기록" 을 보여 줍니다. 학생은 자기 달력과 띠를, 담임은 우리 반 현황을, 관리자는 학교 전체를 봅니다. 이 화면들은 Gradio 가 아니라 서버가 HTML 을 직접 만들어 돌려줍니다(09장 첫 쪽).

## 이 장에서 배울 것

- 학생 `/me`: 달력·연속 목표·반복 오답 다시 풀기
- 교사 `/teacher`: 학급 현황·상담 메모·멘토 연결
- 관리자 `/admin`: 전체 통계·명단 관리
- 태권도 띠(오늘의 띠·단원 띠) 계산

## 1. 구조: 라우트 + 순수 함수

```python
"""학생·교사·관리자 대시보드 (서버가 만드는 가벼운 HTML 쪽지 화면 — 휴대폰·패드에서도 잘 보임).

  /me                학생(누구나 자기 것): 이번 달 달력, 오늘 목표(3문제), 연속일
  /teacher           교사: 담임 학급 현황(오늘 달성, 며칠째 미접속, 반복 오답) / 관리자는 모든 학급
  /teacher/student   한 학생의 달력·반복 오답·상담 메모(쓰기)
  /admin             관리자: 전체 통계, 명단 보기, 활성/비활성, 역할 변경

규칙: 교사는 자기 담임 학급 학생만, 관리자는 전체. 모든 쓰기(POST)는 같은 사이트에서 보낸 요청만 받습니다.
"""
```

세 파일이 일을 나눕니다.

| 파일 | 하는 일 | DB 를 쓰는가 |
|---|---|---|
| `app/dashboards.py` | 주소마다 로그인·역할 확인 → DB 에서 기록 읽기 → HTML 만들기 | 읽기·쓰기 |
| `app/store.py` 아래쪽 함수 | 기록 목록 → 날짜별 수, 연속일, 달력 칸, 반복 오답 | **안 씀**(순수 함수) |
| `app/belts.py` | 기록 목록 → 오늘의 띠, 단원 띠, 멘토 | **안 씀**(순수 함수) |

**계산은 순수 함수로** 뺐습니다. "기록 목록을 받아 숫자를 돌려주는" 함수는 DB 없이 테스트할 수 있습니다. 연속일이나 띠 기준처럼 학생이 "왜 끊겼어요?" 라고 물을 규칙일수록, 테스트로 고정해 두는 것이 중요합니다.

### 라우트 목록

`routes()` 가 돌려주는 주소입니다(일부).

```python
    return [("/me", me, ["GET"]), ("/me/stuck", stuck_list, ["GET"]),
            ("/me/stuck/question", stuck_question, ["GET"]), ("/me/stuck/retry", stuck_retry, ["POST"]),
            ...
            ("/me/mentor", me_mentor, ["POST"]), ("/teacher", teacher, ["GET"]),
            ("/teacher/student", teacher_student, ["GET"]), ("/teacher/note", teacher_note, ["POST"]),
            ("/teacher/mentoring", teacher_mentoring, ["POST"]), ("/admin", admin, ["GET"]), ("/admin/user", admin_user, ["POST"]),
            ("/admin/stats", admin_stats, ["GET"]), ("/admin/stats.csv", admin_stats_csv, ["GET"])] + admin_year.routes(cfg, store) + \
            school_calendar.routes(cfg, store) + admin_network.routes(cfg, store)
```

학년도 전환(`/admin/year`), 학사 일정(`/admin/calendar`), 접속 제한(`/admin/network`)은 각자 파일에서 라우트를 만들어 여기에 붙입니다(13장).

### 메뉴는 역할마다

```python
def layout(title: str, user: dict, body: str, status: int = 200, math: bool = False) -> HTMLResponse:
    nav = ['<a href="/app">\u270f\ufe0f 문제 풀기</a>', '<a href="/me">\U0001F4C5 내 기록</a>']
    if user["role"] == "student":
        nav.append('<a href="/me/stuck">\U0001F501 반복 오답</a>')
    if user["role"] in ("teacher", "admin"):
        nav.append('<a href="/teacher">\U0001F469\u200d\U0001F3EB 교사</a>')
    if user["role"] == "admin":
        nav.append('<a href="/admin">\U0001F6E0\ufe0f 관리자</a>')
        nav.append('<a href="/admin/stats">\U0001F4CA 통계</a>')
        nav.append('<a href="/admin/reports">\U0001F6A9 오류 신고</a>')
        nav.append('<a href="/admin/calendar">\U0001F4C5 학사 일정</a>')
        nav.append('<a href="/admin/network">\U0001F3EB 접속 제한</a>')
        nav.append('<a href="/admin/year">\U0001F4E6 학년도 전환</a>')
```

**메뉴를 숨기는 것은 보안이 아닙니다.** 학생이 주소창에 `/admin` 을 직접 쳐도 막혀야 합니다. 그래서 화면 함수마다 맨 앞에서 역할을 다시 확인합니다.

```python
    def admin(request: Request):
        user = user_of(request)
        if not user:
            return need_login()
        if user["role"] != "admin":
            return forbidden(user)
```

### 다른 사이트에서 보낸 쓰기 막기

```python
def same_site(request: Request) -> bool:
    """다른 사이트에서 몰래 보낸 쓰기 요청을 막는다. (Origin 이 있으면 우리 주소와 같아야 함)"""
    origin = request.headers.get("origin")
    if not origin:
        return True
    host = request.headers.get("x-forwarded-host") or request.headers.get("host", "")
    return urllib.parse.urlparse(origin).netloc == host.split(",")[0].strip()
```

로그인한 교사가 다른 웹사이트를 열었을 때, 그 사이트가 몰래 `/teacher/note` 로 글쓰기 요청을 보낼 수 있습니다(교사의 로그인 쿠키가 함께 가므로). 브라우저는 이런 요청에 출발지(`Origin`)를 붙이므로, 출발지가 우리 주소가 아니면 받지 않습니다. 상담 메모·멘토 설정·명단 변경 같은 쓰기(POST)는 모두 이 검사를 거칩니다.

## 2. 학생 /me: 달력과 연속 목표

```python
GOAL = 3                                        # 하루 최소 문제 수 (engine.Rules.min_problems 와 같게)


def daily_counts(rows: list[dict]) -> dict[str, dict]:
    """{'2026-11-29': {'answered': 풀이 문제 수(사다리), 'correct': 맞힌 수, 'retry': 다시 풀기 횟수}}"""
    ...


def streak(daily: dict, today: date, exceptions: set[str], goal: int = GOAL) -> int:
    """오늘까지 이어진 '하루 목표 달성' 연속 일수. 주말·행사일은 건너뛰고, 오늘 아직 못 채웠으면 어제부터 센다."""
    n, d = 0, today
    for _ in range(400):
        met = daily.get(d.isoformat(), {}).get("answered", 0) >= goal
        if met:
            n += 1                                   # 주말·행사일에 풀었어도 연속에 세어 준다
        elif is_school_day(d, exceptions) and d != today:
            break                                    # 지난 평일에 못 풀었으면 끊김 (쉬는 날·오늘은 건너뜀)
        d -= timedelta(days=1)
    return n
```

- **하루 목표는 새 문제 3개**입니다. 다시 풀기(`retry`)는 `answered` 에 세지 않습니다. 틀린 문제를 여러 번 다시 푸는 것으로 목표를 채우지 못하게 하기 위함입니다.
- **주말과 행사일은 연속을 끊지 않습니다.** 행사일은 관리자가 학사 일정에 넣은 날(13-4)입니다. 그날 풀었으면 연속에 더해 줍니다.
- **오늘 아직 못 채웠으면 어제부터** 셉니다. 아침에 화면을 열자마자 "연속 0일" 이 되지 않게 하기 위함입니다.

예시 기록으로 돌려 본 결과입니다(12-10 목요일 기준. 12-07 월 3문제, 12-08 화 3문제, 12-09 수 0문제, 12-10 목 1문제).

```
daily {'2026-12-07': {'answered': 3, 'correct': 3, 'retry': 0}, '2026-12-08': {'answered': 3, 'correct': 2, 'retry': 0}, '2026-12-10': {'answered': 1, 'correct': 1, 'retry': 0}}
streak(12-09 평일 안 풂) 0
streak(12-09 행사일) 2
```

수요일을 건너뛰어 연속이 끊겼지만, 수요일이 행사일로 등록되어 있으면 월·화 이틀이 이어집니다. 학사 일정을 넣어야 하는 이유가 이것입니다. 시험 기간에 연속이 모두 끊기면 학생이 실망합니다.

`month_cells` 는 한 달을 일요일 시작 주 단위로 나눠 칸마다 상태(`done` 목표 달성, `some` 조금 풂, `miss` 지난 평일에 안 풂, `off` 주말·행사, `today`, `future`)를 붙입니다. `calendar_html` 이 그 상태를 색으로 그립니다.

## 3. 태권도 띠

학생에게 점수 대신 **띠**를 보여 줍니다. 기준은 `app/belts.py` 맨 위에 모여 있습니다.

```python
"""태권도 띠로 보는 학습 단계 (네트워크 없이 시험할 수 있는 순수 함수만).

두 가지 띠
  오늘의 띠 (달력 칸 색)   그날 어느 난이도까지 풀어 냈는지
      노란띠 = 하루 목표(3문제) 달성
      파란띠 = 목표 달성 + '중' 문제를 DAY_OK(2)개 이상 맞힘
      검은띠 = 목표 달성 + '상' 문제를 DAY_OK(2)개 이상 맞힘
  단원 띠 (쌓이는 실력)    그 단원 누적 기록(새 문제 풀이만, 다시 풀기 제외)
      노란띠 = '하' 문제 UNIT_MIN(5)개 이상, 정답률 UNIT_RATE(70%) 이상
      파란띠 = '중' 문제 같은 기준
      검은띠 = '상' 문제 같은 기준 + 그 단원에 반복 오답 없음
  단 (멘토 활동)           검은띠는 1단부터. 친구에게 가르친 횟수가 DAN_STEPS 를 넘을 때마다 한 단씩 오른다.
기준 숫자는 이 파일 위쪽 상수만 바꾸면 모든 화면에 반영된다.
"""
DAY_OK = 2                     # 오늘의 띠: 그 난이도에서 맞혀야 하는 문제 수
UNIT_MIN = 5                   # 단원 띠: 그 난이도에서 풀어야 하는 문제 수
UNIT_RATE = 0.7                # 단원 띠: 정답률
DAN_STEPS = (3, 10, 20)        # 가르친 횟수 3·10·20 회 -> 2·3·4단
```

```python
def unit_belts(rows: list[dict], stuck_units: set[str] | None = None) -> dict[str, dict]:
    stuck_units = stuck_units or set()
    out = {}
    for uid, c in _unit_counts(rows).items():
        belt = None
        for b in BELTS:
            lv = BELT_LEVEL[b]
            if _passed(c[lv]) and (b != "black" or uid not in stuck_units):
                belt = b
        out[uid] = {"belt": belt, "counts": c, "next": next_step(belt, c, uid in stuck_units)}
    return out
```

예시 기록으로 돌려 본 결과입니다.

```
day_belts {'2026-12-07': 'blue', '2026-12-08': 'black'}
U06 blue {'low': [5, 4], 'mid': [5, 4], 'high': [5, 3]} ■ 검은띠까지: '상' 문제 2개 더 맞히기
상 2개 더 맞힘 -> U06 black {'low': [5, 4], 'mid': [5, 4], 'high': [7, 5]} 검은띠! 친구에게 가르치면 단이 올라가요
stuck_items {('me', 'h3'): 2}
반복 오답 남음 -> U06 blue ■ 검은띠까지: 반복 오답 해결하기
dan [(0, 1), (3, 2), (9, 2), (10, 3), (20, 4)]
```

| 줄 | 읽는 법 |
|---|---|
| `day_belts` | 12-07 은 '중' 2개를 맞혀 파란띠, 12-08 은 '상' 2개를 맞혀 검은띠 |
| U06 blue | '상' 5개 중 3개(60%)라 검은띠 기준(70%) 미달. "2개 더 맞히기" 는 앞으로 모두 맞힌다고 할 때 필요한 수 |
| 상 2개 더 | 7개 중 5개(71%) → 검은띠 |
| 반복 오답 남음 | 틀린 '상' 문제를 다시 풀기에서도 틀려 반복 오답이 남음 → 정답률이 넘어도 검은띠 아님 |
| dan | 가르친 횟수 0·3·10·20 → 1·2·3·4단 |

- **띠는 다음 할 일을 알려 줍니다.** `next_step` 이 "'상' 문제 2개 더 맞히기" 처럼 한 줄 안내를 만듭니다. 점수보다 행동을 보여 주려는 것입니다.
- **검은띠에는 반복 오답이 없어야 합니다.** 검은띠 학생은 멘토 후보가 되므로(2권 03장), 그 단원에서 해결하지 못한 문제가 남아 있으면 안 됩니다.
- 띠 기준을 바꾸고 싶으면 상수 네 개만 고치면 됩니다. 학생 화면·교사 화면·멘토 목록이 모두 같은 함수를 씁니다.

## 4. 반복 오답 다시 풀기: /me/stuck

학생 메뉴의 '🔁 반복 오답' 은 08-4 에서 본 `stuck_items` 로 목록을 만듭니다.

```python
    def stuck_rows(user: dict):
        since = today_kst() - timedelta(days=HISTORY_DAYS)
        rows = store.answers_of(user["uid"], since)
        stuck = stuck_items([dict(r, student_id=user["uid"]) for r in rows], active=active_now())
        return rows, stuck
```

- `active=active_now()` 는 **지금 출제 중인 문항**만 남깁니다. 퇴역했거나 오류 신고로 숨긴 문항은 다시 풀 수 없으므로 목록에서 뺍니다. `active_now()` 는 요청마다 학생용 Pool(08-3)의 `active_ids()` 를 읽으므로, 신고로 숨긴 문항이 바로 빠집니다.
- 목록에서 문제를 골라 다시 풀어 맞히면 목록에서 사라집니다(마지막 제출이 정답이므로).

## 5. 교사 /teacher: 우리 반 오늘

```python
def class_today(students: list[dict], rows: list[dict], today: date, exceptions: set[str], goal: int = GOAL,
                idle_school_days: int = 3, active: set | None = None) -> list[dict]:
    """학생마다 오늘 푼 수·맞힌 수·목표 달성 여부·최근 연속 미접속(평일) 일수·반복 오답 문항 수를 계산한다.
    active: stuck_items 와 같음(출제에서 빠진 문항의 반복 오답은 세지 않음)."""
```

담임 화면의 표는 학생마다 이 값을 보여 줍니다(표 머리글: 번호·이름·오늘·푼 문제·미접속(평일)·반복 오답·최근 14일 달성·단원 띠).

| 열 | 뜻 |
|---|---|
| 오늘 | 로그인 전 / ✅ 달성 / 진행 중 등 |
| 푼 문제 | 오늘 푼 새 문제 수와 맞힌 수 |
| 미접속(평일) | 오늘 안 풀었으면, 직전 **평일** 중 연속으로 안 푼 날 수(주말·행사일 제외). 3평일 이상이면 알림으로 표 맨 위로 |
| 반복 오답 | 해결하지 못한 문항 수 |
| 최근 14일 달성 | 최근 14일 중 하루 목표를 채운 날 수 |
| 단원 띠 | 학생별 띠 분포 |

- **교사는 자기 담임 학급만** 봅니다(`store.classes_for(user)`). 관리자는 모든 학급을 탭으로 오갑니다.
- 아직 한 번도 로그인하지 않은 학생(`pending`)은 미접속 알림을 띄우지 않습니다. 명단만 올리고 아직 안내하지 않은 학생에게 알림이 쏟아지지 않게 하기 위함입니다.
- 학생 이름을 누르면 `/teacher/student` 에서 그 학생의 달력·반복 오답·상담 메모를 봅니다. 상담 메모에는 "다음에 확인할 날" 을 적을 수 있고, 그날이 되면 담임 화면 위쪽에 알림이 뜹니다(`followups_due`).

## 6. 관리자 /admin

관리자 첫 화면은 학교 전체를 한눈에 봅니다.

- 역할별 활성 사용자 수(학생·교사·관리자), 오늘 푼 학생 수·목표 달성 학생 수, 최근 7일 활동 학생 수
- **학급별 참여** 표
- 명단 보기와 사용자 활성/비활성·역할 변경

자세한 통계(참여율·달성률·정답률과 그래프, CSV 내려받기)는 `/admin/stats` 에 따로 있습니다(2권 05장). 오류 신고(09-5, 13-1), 학사 일정·접속 제한(13-4), 학년도 전환(13-2)도 관리자 메뉴에서 들어갑니다.

## 7. 테스트

`tests/test_store.py`, `tests/test_belts.py`, `tests/test_dashboards.py` 는 순수 함수와 라우트를 확인합니다. 라우트 테스트는 가짜 저장소(`Store` 를 흉내 낸 객체)를 넘겨 DB 없이 돌아갑니다.

```powershell
python -m unittest tests.test_store tests.test_belts tests.test_dashboards
```

```
Ran 95 tests in 0.487s

OK
```

중간에 `[조회 실패] …`, `[기록 실패] …` 줄이 찍히는 것은 테스트가 DB 오류 상황을 일부러 만들어 화면이 멈추지 않는지 확인하기 때문입니다. 마지막 `OK` 만 보면 됩니다.

## 핵심 설명

- **계산은 순수 함수, 화면은 라우트.** 연속일·띠·반복 오답처럼 학생과 교사가 "왜?" 라고 물을 규칙은 DB 없이 테스트하는 순수 함수에 두었습니다.
- **역할 확인은 화면마다.** 메뉴를 숨기는 것과 별개로, 모든 화면 함수가 맨 앞에서 로그인과 역할을 확인합니다. 쓰기 요청은 출발지(`Origin`)도 확인합니다.
- **학교의 하루에 맞춘 규칙.** 주말·행사일은 연속을 끊지 않고, 미접속은 평일만 세며, 아직 로그인 전인 학생에게는 알림을 띄우지 않습니다.

## 직접 해 보기

1. 체험 모드(2권 02-1)로 학생 화면 `/me` 를 열어 달력 칸의 색과 아래 범례를 맞춰 보세요.
2. `belts.py` 의 `UNIT_RATE` 를 0.6 으로 바꾸면, 위 예시의 "U06 blue" 가 어떻게 바뀔지 예측해 보세요. (실제로 바꾸지 말고 예측만. 바꾼다면 `tests/test_belts.py` 의 어느 테스트가 실패할지도 찾아보세요.)
3. 12월 학사 일정에 기말고사 날을 행사일로 넣지 않으면, 시험 다음 날 학생들의 연속일이 어떻게 될지 `streak` 코드로 설명해 보세요.

## 2권에서 더 보기

- 2권 03-2 태권도 띠
- 2권 04장 담임 화면(04-1 오늘, 04-2 반복 오답, 04-3 상담 메모)
- 2권 05장 관리자 통계
