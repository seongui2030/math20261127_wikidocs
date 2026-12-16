15-7 의 점심 카드는 **나이스 급식 API** 하나를 불러 카드 한 장을 그렸습니다. 같은 날 오후에는 같은 포털의 **학사일정(SchoolSchedule) API** 로, 관리자가 CSV 로 올리던 학교 연간 일정을 **학교 코드만으로 불러오는** 기능을 만들었습니다.

점심 카드와 크게 다른 점이 두 가지 있습니다.

1. **사람이 정해야 할 규칙이 많습니다.** "체육대회 날은 앱을 쓰는 날인가?", "1·2학년만 보는 기말고사는 시험 기간인가?" 같은 질문은 코드가 아니라 **학교 운영 방침**입니다. 도우미는 선택지를 정리하고, 사람이 정했습니다.
2. **데이터를 바꿉니다.** 점심 카드는 보여 주기만 했지만, 학사 일정은 학생의 목표 달성률·연속일 계산에 들어갑니다. 그래서 **미리보기 → 사람이 확인 → 저장** 순서를 지키고, 저장하기 전에 무엇이 바뀌는지(새로 생김·바뀜·없어짐)를 보여 줍니다.

- 학생 평가 과제(같은 규칙을 학생이 직접 TDD 로 만드는 과제)는 2권 10-9 에 있습니다.
- 학교 이름과 학교 코드는 `〈학교 이름〉`, `X00:0000000` 처럼 가렸습니다.

![관리자 '학사 일정' 화면의 나이스 미리보기(시험용 가짜 응답)](../assets/15-8-neis-preview.png)

## 이 쪽에서 배울 것

- 외부 데이터를 **우리 앱의 규칙으로 바꾸는 함수(분류기)** 를 표 하나로 정리하고, 표의 칸마다 테스트를 쓰는 방법
- 규칙이 서로 부딪힐 때 **순서**로 푸는 방법(일부 학년만 → 공휴일 → 휴업일 → 방학 → 시험 → 그 밖)
- 쪽(page)으로 나뉘어 오는 API 응답을 끝까지 받는 방법과, 실패 메시지에 **인증키가 새지 않게** 하는 방법
- 데이터를 바꾸는 기능의 안전장치: 미리보기, 비교(diff), 기간만 바꾸기, 관리자만·같은 사이트에서만
- DB 의 허용 값(CHECK 제약)을 늘릴 때의 순서: **SQL 먼저 → 코드 배포**

## 다룰 소스코드

앱 저장소(`math20261127`) 기준 경로입니다.

| 파일 | 새/수정 | 하는 일 |
|---|---|---|
| `app/neis_schedule.py` | U (약 160줄) | 나이스 주소 만들기, 쪽 넘겨 받기, 분류, 하루 한 줄로 합치기, 저장분과 비교 |
| `app/school_calendar.py` | M | '표시만'(info) 구분, [나이스에서 불러오기] 카드, 미리보기 화면, 기간만 바꾸어 저장 |
| `app/store.py` | M | `save_calendar(…, span=)` 기간 삭제, `exceptions()` 에서 표시만 빼기 |
| `app/dashboards.py` | M | 학생·담임 달력 칸에 일정 이름(6글자) |
| `app/meal.py` | M | 학교 코드를 `NEIS_SCHOOL` 에서 먼저 읽기 |
| `db/011_calendar_info.sql` | U | `kind` 허용 값에 `info` 추가 |
| `scripts/neis_schedule_preview.py` | U | 명령창 미리보기(DB 에 쓰지 않음) |
| `tests/test_neis_schedule.py` | U | 27개 (처음 26 + 장면 10 의 1) |
| `tests/test_dashboards.py` | M | `TestCalendarTitles` 3개 |


## 🎬 장면 1. 요구사항 (사람)

> (학교 일정 웹페이지 주소를 붙이며) 위의 주소는 〈학교 이름〉 연중 일정표임.
> CSV 로 올리지 말고 **학교 코드로 API 를 불러서** 달력에 보이게 할 수 있니? 가능하겠니?

요구사항은 한 줄이지만, 안에 질문이 숨어 있습니다. 앱의 학사 일정은 원래 **"학생이 앱을 쓰지 않는 날"**(휴일·방학·시험)을 목표 계산에서 빼려고 만든 기능입니다(13-4). 그런데 학교 일정표에는 그런 날만 있지 않습니다. 입학식, 체육대회, 학부모 공개수업처럼 **수업하는 날의 행사**가 훨씬 많습니다.

## 🎬 장면 2. 확인과 제안 (도우미)

도우미는 코드를 쓰기 전에 두 가지를 확인했습니다.

**① 진짜 API 가 무엇을 주는지.** 인증키 없이 불러 보니 쪽 크기를 1000 으로 주어도 **5건만** 왔습니다. 2026학년도 이 학교의 일정은 170건입니다. 그래서 "**키가 없으면 불러오기를 하지 않는다**"를 규칙으로 정했습니다(5건만 저장하면 나머지 165일이 지워진 것처럼 보이기 때문).

응답 한 행은 이렇게 생겼습니다(학교 코드는 가림).

```json
{"ATPT_OFCDC_SC_CODE": "X00", "SD_SCHUL_CODE": "0000000", "AA_YMD": "20261005",
 "EVENT_NM": "체육대회", "SBTR_DD_SC_NM": "해당없음",
 "ONE_GRADE_EVENT_YN": "Y", "TW_GRADE_EVENT_YN": "Y", "THREE_GRADE_EVENT_YN": "Y",
 "SCHUL_CRSE_SC_NM": "고등학교"}
```

- `SBTR_DD_SC_NM`(수업공제일명): `공휴일`, `휴업일`, `해당없음` 중 하나
- `…_GRADE_EVENT_YN`: 그 학년이 해당하면 `Y`

**② 사람이 정해야 할 것.** 도우미는 질문 셋과 추천안을 보냈습니다.

| 질문 | 추천 | 까닭 |
|---|---|---|
| 1. 수업하는 날의 행사(체육대회 등)는? | **표시만**: 달력에 이름만, 목표 계산엔 그대로 | 그날도 학생은 앱을 쓸 수 있음 |
| 2. 일부 학년만의 일정(1·2학년 진단검사 등)은? | **표시만** | 지금 앱의 목표 계산은 학교 전체 기준 |
| 3. 언제 불러오나? | **관리자 버튼 + 미리보기**, 자동 동기화 없음 | 학교가 일정을 고치면 사람이 보고 반영 |

## 🎬 장면 3. 결정과 승인 (사람)

> 1,2,3 모두 추천하는 것으로 진행해줘.
> 허깅페이스에 나이스 키를 환경변수 값으로 저장하고 허깅페이스 restart 한 상태임.

사람은 키를 **Space 의 Secret** 에 직접 넣었고, 대화창에는 붙여 넣지 않았습니다. 도우미가 만드는 코드도 키를 화면·로그·오류 메시지에 남기지 않아야 합니다(장면 5의 마지막 테스트).

## 🎬 장면 4. 규칙을 표 하나로 (도우미)

결정을 코드로 옮기기 전에 **분류 규칙표**를 만들었습니다. 이 표가 곧 테스트 목록입니다.

| 순서 | 나이스 행 | 구분 | 앱에서 |
|---|---|---|---|
| 1 | 이름 없음, `토요휴업일` | 넣지 않음 | 토요일은 원래 빠짐 |
| 2 | 일부 학년만 `Y` | 이름에 고사·시험·평가 → `exam`, 그 밖 → `info` | 결정 2, 시험은 장면 10 결정 |
| 3 | `공휴일` | `holiday` 휴일 | 앱을 쓰지 않는 날 |
| 4 | `휴업일` + 이름에 방학(방학식 아님) | `vacation` 방학 | 〃 |
| 5 | `휴업일` 그 밖(재량휴업·수능일) | `holiday` 휴일 | 〃 |
| 6 | `해당없음` + 방학(방학식 아님) | `vacation` | 휴업일로 안 적는 학교도 있음 |
| 7 | `해당없음` + 고사·시험·평가 | `exam` 시험 | 12-10 결정: 시험 기간은 앱을 쓰지 않는 날 |
| 8 | 그 밖 | `info` 표시만 | 결정 1 |

한 날짜에 행이 여러 개면(체육대회 + 학부모 공개수업) **강한 구분 하나**(방학 > 휴일 > 시험 > 행사 > 표시만)와 **이름 모음**으로 한 줄을 만듭니다. 앱의 표 `calendar_exceptions` 는 날짜가 기본 키라 하루 한 줄만 들어가기 때문입니다.

> **순서가 중요한 까닭**: "3학년 현장체험학습"(3학년만, 휴업일)은 5번(휴업일 → 휴일)에도, 2번(일부 학년)에도 맞습니다. 표의 위쪽이 먼저이므로 **표시만**이 됩니다. 처음에는 "2학기 기말고사(1,2)"도 같은 까닭으로 표시만이었는데, 도우미가 이 결과를 사람에게 다시 물었고 사람이 **"시험으로 해 줘"** 라고 정해 2번 안에서 시험 이름을 먼저 보게 바꿨습니다(장면 10).

## 🎬 장면 5. 테스트 먼저 (도우미)

`tests/test_neis_schedule.py` 의 일부입니다. 가짜 행을 만드는 도우미 함수 `row()` 를 두고, 규칙표의 칸마다 한 줄씩 씁니다.

```python
class ClassifyTest(unittest.TestCase):
    """추천안(12-11 사용자 승인): 수업일 행사·일부 학년 일정은 '표시만', 공휴일·휴업일·시험은 앱을 쓰지 않는 날.
    12-11 사용자 결정: 일부 학년만의 시험(예 '2학기 기말고사(1,2)')도 시험."""

    def k(self, *a, **kw):
        return NS.classify(row("20261005", *a, **kw))

    def test_table(self):
        self.assertEqual(self.k("개천절", "공휴일"), "holiday")
        self.assertEqual(self.k("대체공휴일", "공휴일"), "holiday")
        self.assertEqual(self.k("재량휴업일", "휴업일"), "holiday")
        self.assertEqual(self.k("여름방학", "휴업일"), "vacation")
        self.assertEqual(self.k("겨울방학", "해당없음"), "vacation")            # 휴업일로 안 적은 학교도 있음
        self.assertEqual(self.k("2학기 중간고사"), "exam")
        self.assertEqual(self.k("전국연합학력평가"), "exam")
        self.assertEqual(self.k("입학식(1), 개학식(2,3)"), "info")             # 수업하는 날의 행사
        self.assertEqual(self.k("여름방학식"), "info")                          # 방학식은 수업하는 날
        self.assertEqual(self.k("체육대회"), "info")

    def test_some_grades_only_is_info(self):
        self.assertEqual(self.k("기초학력진단검사(1,2학년)", grades="12"), "info")
        self.assertEqual(self.k("개교기념일", "휴업일", grades="12"), "info")
        self.assertEqual(self.k("3학년 겨울방학", "휴업일", grades="3"), "info")

    def test_some_grades_exam_is_exam(self):                  # 장면 10 에서 더한 테스트
        self.assertEqual(self.k("2학기 기말고사(1,2)", grades="12"), "exam")
        self.assertEqual(self.k("3학년 모의고사", grades="3"), "exam")
        self.assertEqual(self.k("전국연합학력평가", grades="12"), "exam")
```

**읽는 법.** `test_table` 한 개 안에 규칙표의 줄이 그대로 들어 있습니다. 표를 고치면 이 테스트가 먼저 빨강이 되므로, "규칙을 바꿨는데 코드를 안 고친" 실수를 막습니다. `"여름방학식" → info` 는 이름에 '방학'이 들어 있어도 방학이 아니라는, 사람이 쉽게 놓치는 경우를 일부러 넣은 것입니다.

API 를 부르는 쪽은 **진짜 인터넷 대신 가짜 함수**(`fetch=`)를 넣어 시험합니다. 점심 카드(15-7)와 같은 방법입니다. 그중 보안 테스트 하나:

```python
    def test_key_is_not_in_error_message(self):
        try:
            NS.fetch_all(SCHOOL, date(2026, 3, 1), date(2027, 2, 28), "SECRETKEY123", lambda u: (_ for _ in ()).throw(OSError(u)))
        except NS.NeisError as e:
            self.assertNotIn("SECRETKEY123", str(e))
```

가짜 함수는 **주소 전체(키 포함)를 담은 오류**를 일부러 던집니다. 그 오류를 그대로 화면에 보여 주면 관리자 화면에 키가 찍힙니다. 테스트는 "우리가 보여 주는 메시지에는 키가 없다"를 확인합니다.

화면 쪽 테스트는 "미리보기에 비교가 보이고, 저장하면 CSV 로 보충한 날은 남는다", "이 학년도만 지우고 지난 학년도는 남는다", "학년도는 올해·내년만", "관리자만, 같은 사이트에서만" 같은 것을 확인합니다.

```python
    def test_replace_year_removes_only_that_school_year(self):
        self.login("ad%40d.invalid")
        r, _ = self.neis()
        self.c.post("/admin/calendar/apply", data={"token": self.token_of(r.text), "replace": "on"}, follow_redirects=False)
        d = self.days()
        self.assertNotIn("2026-05-04", d)                                            # 이 학년도의 옛 일정은 지움
        self.assertIn("2025-12-25", d)                                               # 지난 학년도는 그대로
        self.assertIn("2026-10-09", d)
```

## 🎬 장면 6. 🔴 빨강 확인 (도우미)

```text
PS> python -m unittest tests.test_neis_schedule        (줄여 옮김)
E
ERROR: test_neis_schedule (unittest.loader._FailedTest.test_neis_schedule)
ImportError: Failed to import test module: test_neis_schedule
ModuleNotFoundError: No module named 'app.neis_schedule'
Ran 1 test in 0.000s
FAILED (errors=1)
```

모듈이 아직 없으니 모듈 불러오기부터 실패합니다. **실패해야 정상**입니다. 실패를 보지 않고 넘어가면, 나중에 통과하더라도 "테스트가 정말 그 코드를 시험하는지" 알 수 없습니다.

## 🎬 장면 7. 🟢 초록: 구현 (도우미)

### 7-1. 분류: 규칙표를 위에서 아래로

```python
def classify(r: dict) -> str | None:
    name = " ".join(str(r.get("EVENT_NM") or "").split())
    sb = str(r.get("SBTR_DD_SC_NM") or "")
    if not name or "토요휴업" in name:
        return None
    if not all_grades(r):                                # 일부 학년: 시험만 시험, 나머지는 표시만
        return "exam" if any(w in name for w in EXAM_WORDS) else "info"
    vacation = "방학" in name and "방학식" not in name.replace(" ", "")
    if sb == "공휴일":
        return "holiday"
    if sb == "휴업일":
        return "vacation" if vacation else "holiday"
    if vacation:
        return "vacation"
    if any(w in name for w in EXAM_WORDS):
        return "exam"
    return "info"
```

- `" ".join(….split())`: 이름 앞뒤·가운데의 겹친 공백을 하나로. 학교가 입력할 때 생긴 공백 차이로 같은 일정이 둘로 보이지 않게 합니다.
- `"방학식" not in name.replace(" ", "")`: "겨울 방학식"처럼 띄어 쓴 것도 방학식으로 봅니다.
- `if` 의 순서가 규칙표의 순서와 **한 줄씩 같습니다.** 표와 코드를 나란히 놓고 검토할 수 있게 일부러 그렇게 썼습니다.

학년 표시는 이렇게 봅니다.

```python
def all_grades(r: dict) -> bool:
    flags = [str(r.get(f) or "").upper() for f in GRADE_FLAGS[:_grades(r)]]
    if not any(v == "Y" for v in flags):                 # 학년 표시를 안 한 학교 -> 전체로 봄
        return True
    return all(v == "Y" for v in flags)
```

`_grades(r)` 는 초등학교면 6, 아니면 3 을 돌려줍니다. 고등학교 응답에도 4~6학년 칸이 `N` 으로 들어오므로, 앞의 3칸만 봐야 "전 학년"을 바르게 판단합니다.

### 7-2. 하루 한 줄로 합치기

```python
def merge(rows: list[dict]) -> list[dict]:
    """나이스 행 -> [{exception_date, kind, title}] 날짜순, 하루 한 줄."""
    by: dict[str, dict] = {}
    for r in rows:
        k, d = classify(r), _ymd(r.get("AA_YMD"))
        if k is None or d is None:
            continue
        name = " ".join(str(r.get("EVENT_NM")).split())
        cur = by.setdefault(d, {"kind": k, "names": []})
        if RANK[k] > RANK[cur["kind"]]:
            cur["kind"] = k
        if name not in cur["names"]:
            cur["names"].append(name)
    return [{"exception_date": d, "kind": v["kind"], "title": " · ".join(v["names"])[:60]} for d, v in sorted(by.items())]
```

- `_ymd()` 는 `20261005` → `2026-10-05`. 8자리 숫자가 아니거나 `20270230` 처럼 없는 날짜면 `None` 이라 건너뜁니다. **한 행이 이상해도 나머지는 불러옵니다.**
- `RANK` 비교로 강한 구분만 남기고, 이름은 겹치지 않게 모읍니다. 60자에서 자르는 까닭은 달력 칸과 표가 넘치지 않게 하려는 것입니다.

### 7-3. 쪽 넘겨 받기와 안전한 실패

```python
def fetch_all(school, start: date, end: date, key: str, fetch=None) -> list[dict]:
    """모든 쪽을 받아 행 목록으로. 일정이 없으면 []. 실패는 NeisError."""
    if not key:
        raise NeisError("나이스 인증키(NEIS_KEY)가 없어요. 키가 없으면 5건만 받아져서 불러올 수 없어요.")
    fetch = fetch or fetch_json
    rows: list[dict] = []
    for page in range(1, MAX_PAGES + 1):
        try:
            data = fetch(api_url(school, start, end, key, page))
        except Exception as e:                            # 주소(키 포함)는 메시지에 넣지 않는다
            raise NeisError(f"나이스에 연결하지 못했어요({type(e).__name__}). 잠시 뒤 다시 해 주세요.") from None
        ...
        if len(rows) >= total or not total:
            return rows
    return rows
```

- 오류 메시지에는 **오류의 종류 이름**(`TimeoutError` 등)만 넣습니다. `str(e)` 에는 주소가 들어 있을 수 있기 때문입니다. `from None` 은 원래 오류를 연결하지 않아, 로그에 찍히는 추적 정보에도 주소가 남지 않게 합니다.
- `INFO-200`(데이터 없음)은 오류가 아니라 빈 목록입니다. 다른 코드(인증키 오류 등)는 `NeisError` 로 바꿔 관리자 화면에 보여 줍니다.
- `MAX_PAGES = 5`: 한 쪽 1000건 × 5 = 5000건이면 한 학년도로 넉넉합니다. 응답이 이상해도 끝없이 부르지 않게 하는 안전장치입니다.

### 7-4. 관리자 화면: 미리보기 → 저장

관리자가 [나이스에서 불러오기]를 누르면 `/admin/calendar/neis` 가 불립니다. 이 함수는 **저장하지 않습니다.** 받아서 분류하고, 지금 저장된 일정과 비교해 보여 주고, 10분짜리 표(token)를 남길 뿐입니다.

```python
        start, end = NS.year_range(year)
        try:
            raw = await run_in_threadpool(NS.fetch_all, school, start, end, os.environ.get("NEIS_KEY", "").strip(), NS.fetch_json)
            saved = store.calendar_rows()
        except NS.NeisError as e:
            return page(request, user, '<div class="card"><h2>나이스 불러오기</h2><p class="bad">' + esc(str(e)) + "</p></div>")
        ...
        rows = NS.merge(raw)
        span = (start.isoformat(), end.isoformat())
        ...
        PENDING[token] = (user["uid"], rows, now + PENDING_TTL, {"source": "neis", "span": span})
```

- `run_in_threadpool`: 나이스가 느려도(최대 10초) 다른 학생의 화면이 멈추지 않게 따로 돌립니다.
- 관리자가 [✅ 이대로 저장]을 누르면 CSV 업로드와 같은 `/admin/calendar/apply` 가 저장합니다. 감사 기록(audit)에는 `calendar_neis` 로 남아, CSV 로 올렸는지 나이스에서 불러왔는지 구분됩니다.
- "이 학년도 일정을 모두 지우고 바꾸기"를 체크하면 `span` 기간만 지웁니다.

```python
    def save_calendar(self, rows: list[dict], replace: bool = False, span: tuple | None = None) -> bool:
        """같은 날짜는 덮어쓴다. replace=True 면 기존 일정을 지운 뒤 넣는다: span=(시작, 끝)이면 그 기간만, 없으면 전부."""
        where = (f"exception_date=gte.{span[0]}&exception_date=lte.{span[1]}" if span else "exception_date=gte.1900-01-01")
        if replace and not self.send("DELETE", "calendar_exceptions?" + where, None):
            return False
```

지난 학년도의 일정까지 지우면 지난 기록의 달성률이 바뀝니다. 그래서 나이스 불러오기는 **고른 학년도(3월 1일 ~ 다음 해 2월 말일)만** 지웁니다.

### 7-5. '표시만'이 계산에서 빠지지 않게

학생 통계는 `exceptions()` 가 돌려준 날을 "앱을 쓰지 않는 날"로 봅니다. 표시만 일정은 여기서 빠져야 합니다.

```python
# app/store.py — exceptions()
"calendar_exceptions?select=exception_date&kind=neq.info&..."
```

`kind=neq.info` 는 PostgREST 의 "info 가 아닌 것" 조건입니다. 관리자 통계는 `SC.off_days(cal)` 로 같은 일을 합니다. 그리고 DB 는 처음에 `kind` 로 네 값만 받도록 되어 있었기 때문에 SQL 하나를 더했습니다.

```sql
alter table calendar_exceptions drop constraint if exists calendar_exceptions_kind_check;
alter table calendar_exceptions add constraint calendar_exceptions_kind_check
  check (kind in ('holiday', 'vacation', 'exam', 'event', 'info'));
```

`drop … if exists` 로 시작하므로 여러 번 실행해도 안전합니다.

### 7-6. 달력 칸에 일정 이름

![학생 '내 기록' 달력: 칸 아래에 일정 이름(6글자), 색은 구분(체험 모드)](../assets/15-8-me-calendar.png)

```python
            title = c.get("title") or ""
            if title:                                     # 학사 일정 이름: 칸에는 6글자, 전체는 손가락·마우스를 대면
                short = title if len(title) <= 6 else title[:6] + "…"
                extra += '<small class="ev k-' + esc(c.get("kind") or "info") + '">' + esc(short) + "</small>"
```

모든 값은 `esc()` 로 감쌉니다. 학교가 일정 이름에 `<` 같은 글자를 넣어도 화면이 깨지거나 스크립트가 실행되지 않습니다(테스트 `test_cell_shows_short_title_full_tooltip_and_escapes`).

## 🎬 장면 8. 전체 테스트(회귀)

```text
PS> python -m unittest
...
Ran 481 tests in 16.694s
OK
```

점심 카드 뒤 452개에 26개(나이스 학사일정) + 3개(달력 이름)가 더해져 481개입니다. 예전 기능이 하나도 깨지지 않았습니다.

명령창 미리보기도 만들었습니다. **DB 에 쓰지 않으므로** 배포 전에 실제 학교 데이터를 확인할 때 씁니다.

```powershell
$env:NEIS_KEY = "인증키"; $env:NEIS_SCHOOL = "X00:0000000"
python scripts/neis_schedule_preview.py                         # 이번 학년도
python scripts/neis_schedule_preview.py --csv "..\학사일정.csv"   # 올려 둔 CSV 와 비교
```

키는 그 창에서만 쓰이는 환경변수로 주고, 창을 닫으면 사라집니다.

## 🎬 장면 9. 반영: 순서가 중요합니다 (사람)

사람이 물었습니다.

> MEAL_SCHOOL 환경변수를 삭제하고 NEIS_SCHOOL = (학교 코드) 값으로 Variable 에 넣어도 되니?

도우미의 답: **넣어도 되지만 새 코드를 배포한 뒤에.** 지금 배포된 점심 카드 코드는 `MEAL_SCHOOL` 만 읽기 때문에, 먼저 지우면 점심 카드가 사라집니다.

```text
(1) Supabase SQL Editor 에서 db/011_calendar_info.sql 실행
    (먼저! 안 하면 '표시만' 저장이 실패)
(2) python -m unittest  → Ran 482 tests … OK   (장면 10 뒤)
(3) git add … ; git commit -m "나이스 학사일정 불러오기"
(4) .\scripts\deploy_hf.ps1
(5) Space Settings > Variables: NEIS_SCHOOL = X00:0000000 추가
(6) MEAL_SCHOOL 삭제 → Restart
(7) 관리자 > [달력] 학사 일정 > [나이스에서 불러오기] → 미리보기 확인 → 저장
(8) 학생 화면 달력에서 일정 이름 확인, 오늘 점심 카드도 그대로인지 확인
```

`school_code()` 는 `NEIS_SCHOOL` 을 먼저, 없으면 `MEAL_SCHOOL` 을 읽습니다. 그래서 ⑤와 ⑥ 사이에 둘이 함께 있어도 문제없습니다. **새 값을 먼저 넣고, 옛 값을 나중에 지우는** 순서는 설정을 바꿀 때 늘 안전한 방법입니다.

## 🎬 장면 10. 결정을 바꾸다: 일부 학년만의 시험도 시험 (사람 → 도우미)

구현을 마친 뒤 도우미는 보고에 한 가지를 따로 적었습니다.

> 결정 2 때문에 나이스에 '2학기 기말고사(1,2)'처럼 **1·2학년만** 표시된 시험은 '표시만'이 되어, 그 주가 1·2학년의 앱 사용일에 그대로 들어갑니다. 시험은 일부 학년이라도 시험으로 볼까요?

3학년이 수능을 마친 12월에는 기말고사를 1·2학년만 봅니다. 그 주에 1·2학년이 앱을 못 쓰는 것은 당연한데, 목표 달성률에서는 '쓰지 않은 날'로 셈해집니다. 사람의 답은 짧았습니다.

> 시험으로 해줘

규칙이 바뀌어도 순서는 같습니다. **테스트부터** 고칩니다.

```python
    def test_some_grades_exam_is_exam(self):
        self.assertEqual(self.k("2학기 기말고사(1,2)", grades="12"), "exam")
        self.assertEqual(self.k("3학년 모의고사", grades="3"), "exam")
        self.assertEqual(self.k("전국연합학력평가", grades="12"), "exam")
```

예전 테스트의 `"3학년 모의고사" → info` 줄은 지우고, 시험이 아닌 일부 학년 일정(`3학년 겨울방학`, 휴업일)이 여전히 `info` 인지 보는 줄을 더했습니다. 초등학교 6개 학년을 보는 테스트도 '중간평가'(이제는 일부 학년이어도 시험) 대신 '재량휴업일'로 바꿨습니다. 실행하면:

```text
PS> python -m unittest tests.test_neis_schedule        (줄여 옮김)
FAIL: test_some_grades_exam_is_exam (tests.test_neis_schedule.ClassifyTest.test_some_grades_exam_is_exam)
AssertionError: 'info' != 'exam'
Ran 27 tests in 0.083s
FAILED (failures=1)
```

이번 빨강은 `ERROR` 가 아니라 `FAIL` 입니다. 함수는 있는데 **기대와 다른 값**을 돌려주었기 때문입니다. 코드는 한 줄만 바뀝니다(7-1 의 코드는 바뀐 뒤의 모습입니다).

```python
    if not all_grades(r):                                # 일부 학년: 시험만 시험, 나머지는 표시만
        return "exam" if any(w in name for w in EXAM_WORDS) else "info"
```

```text
PS> python -m unittest
Ran 482 tests in 17.028s
OK
```

관리자 화면의 설명 문장("시험(일부 학년만의 시험 포함)은 앱을 쓰지 않는 날")과 SQL 011 의 주석, 2권 10-9 의 학생 과제 규칙표 R2, 교사용 풀이·숨은 테스트, 평가 문서까지 **같은 규칙으로 함께** 고쳤습니다. 규칙이 여러 곳에 적혀 있을 때 한 곳만 고치면, 학생은 책과 다른 채점을 받게 됩니다.

## 누가 무엇을 했나

| 사람 | 도우미 |
|---|---|
| 요구사항(학교 코드로 불러오기) | 진짜 API 확인: 키 없이 5건만 온다는 것 발견 |
| 질문 3개에 결정 | 선택지와 추천안, 까닭 정리 |
| 인증키를 Space Secret 에 직접 넣음 | 키가 화면·로그·메시지에 남지 않게 설계하고 테스트 |
| — | 규칙표 → 테스트 26+3개 → 빨강 → 구현 → 초록 → 회귀 481 |
| '일부 학년만의 시험도 시험' 결정 | 결정이 필요한 결과를 보고에 따로 알림, 테스트 먼저 고쳐 빨강 → 한 줄 → 482 |
| SQL 011 실행, 커밋, 배포, 변수 바꾸기 | 순서와 명령 준비, 바꾸는 순서가 틀리면 생길 일 설명 |

## 되돌아보기

1. 점심 카드는 "무엇을 보여 줄까"였고, 연간 일정은 "**어떤 날을 어떻게 셀까**"였습니다. 두 번째 질문은 학생의 기록에 영향을 주므로 사람이 결정했습니다.
2. 규칙표를 먼저 만들자 테스트와 코드가 저절로 정해졌습니다. 표의 한 줄 = 테스트 한 줄 = `if` 한 줄.
3. 데이터를 바꾸는 기능에는 **미리보기와 비교**를 붙였습니다. 사람이 저장 버튼을 누르기 전에 "새로 생김 6일 · 없어짐 2일"을 볼 수 있습니다.

## 직접 해 보기

1. `tests/test_neis_schedule.py` 의 `test_table` 에 "`해당없음` + `학년말 방학` → vacation" 한 줄을 더하고 실행해 보세요. 통과하나요? 왜 그런가요?
2. 장면 10 의 규칙에서 '1학년 수련회'(1학년만, 휴업일)와 '3학년 모의평가'(3학년만, 해당없음)는 각각 무엇이 되나요? 테스트로 확인해 보세요.
3. 2권 10-9 의 학생 과제(`5_schedule_task`)를 직접 풀어 보고, 이 쪽의 `classify` 와 무엇이 다른지 비교해 보세요(학생 과제는 `event` 구분을 쓰지 않습니다).
