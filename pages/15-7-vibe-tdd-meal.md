이 쪽은 기능 하나가 **요청 → 계획 → 승인 → 테스트 먼저 → 실패 확인 → 구현 → 통과 → 전체 테스트 → 기록 → 반영**을 거쳐 완성되는 과정을 기록합니다. 사람과 AI 코딩 도우미(Claude Code)가 주고받은 말, 도우미가 실행한 명령, 화면에 나온 출력을 **비디오를 한 장면씩 멈춰 보듯** 순서대로 담았습니다.

만든 기능은 작습니다. 학생·교사·관리자 화면 맨 위에 **오늘 점심 메뉴·열량·알레르기**를 카드로 보여 주는 것입니다. 기능이 작아서 오히려 바이브 코딩과 TDD 의 한 바퀴를 처음부터 끝까지 한눈에 보기 좋습니다.

- 따라 하는 실습(고등학생도 할 수 있게 단계별 폴더로 나눈 코드)은 2권 10-8 에 있습니다.
- 코드 묶음: `meal-card-tdd.zip` (2권 저장소의 `downloads` 폴더). 이 쪽의 코드와 같습니다.
- 학교 이름과 학교 코드는 `〈학교 이름〉`, `X00:0000000` 처럼 가렸습니다.

![학생 '내 기록' 화면 맨 위의 오늘 점심 카드(체험 모드, 예시 응답)](../assets/15-7-demo-me.png)

## 이 쪽에서 배울 것

- TDD(테스트 주도 개발)의 **빨강 → 초록 → 다듬기** 순환과 BDD(행동 주도 개발)의 **Given–When–Then**
- 바이브 코딩에서 그 순환이 실제로 어떻게 돌아가는지: 사람이 하는 일과 도우미가 하는 일
- 외부 API(나이스 급식)를 쓰는 코드를 **인터넷 없이** 테스트하는 방법: 가짜 응답(mock)
- "하루에 한 번만 부르기"(캐시)와 "실패해도 화면은 열리게"(안전한 실패) 설계

## 다룰 소스코드

앱 저장소(`math20261127`) 기준 경로입니다.

- `app/meal.py` — 급식 API 주소 만들기, 응답 정리, 하루 캐시, 카드 HTML (새 파일, 약 160줄)
- `app/dashboards.py` — `with_meal()`: 세 화면의 제목 아래에 카드 넣기 (수정, 약 15줄)
- `tests/test_meal.py` — 16개 (새 파일)
- `tests/test_dashboards.py` — `TestMealCard` 3개 (수정)


## 0. 먼저 알아 둘 말: TDD 와 BDD

### TDD: 테스트를 먼저 쓰는 개발

TDD(Test-Driven Development)는 **코드보다 테스트를 먼저** 씁니다. 수학 시험에 비유하면 이렇습니다. 답안을 쓰기 전에 **채점 기준표**를 먼저 만들고, 그 기준표로 채점해서 만점이 나올 때까지 답안을 고칩니다.

| 단계 | 이름 | 하는 일 | 화면에 보이는 것 |
|---|---|---|---|
| 1 | 🔴 빨강(Red) | 테스트를 먼저 쓰고 실행 | `FAILED` (아직 코드가 없으니 **실패해야 정상**) |
| 2 | 🟢 초록(Green) | 테스트를 통과할 만큼 코드를 씀 | `OK` |
| 3 | 🔵 다듬기(Refactor) | 동작은 그대로 두고 코드를 정리 | 다시 `OK` |

빨강을 꼭 먼저 보는 까닭이 있습니다. 코드를 쓰기도 전에 테스트가 통과한다면 **그 테스트는 아무것도 시험하지 않는 것**입니다. 실패를 한 번 봐야 "이 테스트가 정말 이 기능을 시험한다" 는 것을 믿을 수 있습니다.

### BDD: 사용자 눈높이의 문장으로 테스트를 쓰는 방식

BDD(Behavior-Driven Development)는 테스트를 **사용자가 겪는 장면**으로 씁니다. 형식은 세 마디입니다.

```
Given  (이런 상황에서)      급식이 없는 일요일에
When   (이렇게 하면)        학생이 '내 기록'을 열면
Then   (이렇게 되어야 한다)  점심 카드가 보이지 않고, 나머지 화면은 그대로 열린다
```

이 문장이 그대로 테스트 하나가 됩니다. 이 기능의 테스트를 BDD 문장으로 바꾼 표가 6장면에 있습니다.

### 바이브 코딩의 한 바퀴

바이브 코딩은 사람이 말로 요구하고, 도우미가 코드를 쓰고 실행하며, 사람이 확인하고 결정하는 방식입니다. 이 저장소에서는 `AGENTS.md` 에 순서를 적어 두어 도우미가 대화를 시작할 때마다 읽게 했습니다.

```
 사람                                  도우미(Claude Code)
 ────────────────────────────────────  ─────────────────────────────────────────
 ① 요구사항을 말한다            ───▶   ② 코드를 읽고 계획·질문을 낸다
 ③ 결정하고 승인한다            ───▶   ④ 테스트를 먼저 쓴다
                                       ⑤ 실행 → 빨강을 확인해 보여 준다
                                       ⑥ 코드를 쓴다 → 초록
                                       ⑦ 전체 테스트(회귀) → [초록]
                                       ⑧ 다듬기 → [초록] · 기록(PROJECT_STATUS) · 보고(U/M)
 ⑨ 확인하고 반영한다(커밋·배포) ◀───   명령만 준비 (push·배포는 하지 않음)
```

> **자주 하는 오해**: "테스트 → 통과 → 코드 수정" 순서가 아닙니다. **테스트 → 실패 확인 → 코드 작성 → 통과** 입니다. 통과는 코드를 쓴 **뒤에** 옵니다.


## 🎬 장면 1. 요구사항 (사람)

사람이 급식 정보 사이트의 주소와 화면 캡처를 붙여 보냈습니다.

```
〈급식 정보 사이트 주소〉
"〈학교 이름〉 급식 정보인데 **오늘 중식 메뉴만** 띄우고 싶은데 어디가 좋을까?
(+ 12월 달력 형태의 조식·중식·석식 캡처)
```

**해설**

- 요구는 짧지만 핵심 세 가지가 들어 있습니다. **무엇을**(급식), **얼마나**(오늘·중식만), **질문**(어디가 좋을까).
- "만들어 줘" 가 아니라 "어디가 좋을까?" 라고 물었습니다. 그래서 도우미는 코드를 쓰지 않고 **제안과 계획**으로 답합니다.

> 💡 **포인트**: 처음부터 완벽한 요구사항을 쓸 필요는 없습니다. 짧게 말하고, 도우미의 계획과 질문을 보며 함께 다듬습니다.

## 🎬 장면 2. 제안과 계획 (도우미)

도우미는 이 대화 앞부분에서 이미 화면 구조(`/me` 는 서버가 HTML 을 직접 만드는 화면, `/app` 은 Gradio 화면)를 읽어 두었기 때문에, 그 지식으로 바로 답했습니다. 답의 뼈대는 이렇습니다.

```
어디에:  학생 '내 기록'(/me) 맨 위 작은 카드 ← 추천
         (문제 풀기 /app 은 Gradio 화면이라 손볼 곳이 많고 풀이에 방해)
무엇으로: 그 사이트 화면을 긁지 말고 나이스(NEIS) 교육정보 개방포털 '급식식단정보' API
         - 사이트 구조가 바뀌면 깨짐 / 남의 사이트 자동 수집 문제 / 공식 API 는 무료·형식 고정
계획:    1) app/meal.py: 받아 오기, 알레르기 번호·<br/>·표시 m s 지우기, 하루 한 번 기억
         2) 주말·급식 없는 날·실패 → 카드 숨김
         3) 테스트 먼저 (인터넷 없이)
         4) 설정 MEAL_SCHOOL(학교 코드), NEIS_KEY(선택)
         5) 커밋·배포는 사람이
질문:    /me 만? 교사 화면에도?  칼로리(열량)도 넣을까?
```

**해설**

- **자료 출처를 고르는 판단**이 중요합니다. 화면 긁기(스크래핑)는 빨리 되지만, 사이트가 디자인을 바꾸는 날 앱이 깨집니다. 공식 API 는 약속된 형식으로 주기 때문에 오래 갑니다.
- 계획에 **실패했을 때**가 들어 있습니다(2번). 급식 API 가 느리거나 멈춰도 학생이 앱을 못 쓰면 안 됩니다.
- 마지막에 **사람만 정할 수 있는 것**을 물었습니다. 화면 위치와 열량 표시는 기술이 아니라 취향과 학교 사정의 문제입니다.

> 💡 **포인트**: 좋은 계획에는 "무엇을 만들지" 만이 아니라 **"안 될 때 어떻게 할지"** 와 **"사람에게 물을 것"** 이 들어 있습니다.

## 🎬 장면 3. 결정과 승인 (사람)

```
/me, 교사, 관리자에 넣고 칼로리도 넣어줘, 알레르기정보?
```

**해설**

- 두 질문에 모두 답했습니다. 화면은 **세 곳 모두**, 열량은 **넣기**.
- "알레르기정보?" 는 새 질문입니다. 도우미는 이렇게 해석하고 바로 알렸습니다.

```
알레르기 정보는 화면을 복잡하게 하지 않도록 **접힌 '알레르기 정보' 줄**로 넣을게요.
누르면 펼쳐지고, 메뉴마다 해당 알레르기 이름(예: 떡국 — 난류·대두·밀)이 나와요.
```

> 💡 **포인트**: 도우미가 애매한 말을 **어떻게 해석했는지 먼저 말하게** 하면, 다르게 이해했을 때 사람이 바로 바로잡을 수 있습니다.

## 🎬 장면 4. 규칙 확인과 코드 읽기 (도우미)

승인을 받은 뒤 도우미가 가장 먼저 한 일은 **작업 규칙 파일을 읽는 것**이었습니다.

```bash
sed -n '1,80p' AGENTS.md          # 작업 규칙
ls tests                          # 기존 테스트 파일 목록
```

`AGENTS.md` 의 핵심 줄입니다.

```
3. 사용자가 승인하기 전에는 기능 코드나 테스트 코드를 작성하지 않습니다.
4. 승인 후에는 테스트를 먼저 작성하고 실행합니다. 자체 테스트가 실패하면 구현을 고쳐 통과시킵니다.
7. 코드 작업이 끝나면 파일별 변경 내용을 설명하고, … 새 파일은 U, 수정 파일은 M이라고 표기합니다.
```

이어서 카드를 넣을 세 화면 함수가 어디 있는지 찾았습니다.

```bash
grep -n "def today_kst\|def layout\|def me(\|def teacher(\|def admin(" app/dashboards.py
```

```
(필요한 줄만 옮김)
191:def layout(title: str, user: dict, body: str, status: int = 200, math: bool = False) -> HTMLResponse:
870:    def me(request: Request):
955:    def teacher(request: Request):
1168:    def admin(request: Request):
```

세 함수를 열어 보니 모두 **`body` 라는 HTML 문자열을 만들고 → `flash` 메시지를 앞에 붙이고 → `layout()` 으로 감싸는** 같은 모양이었습니다. 그리고 세 화면 모두 `<h1>` 제목으로 시작했습니다. 그래서 "`body` 를 다 만든 다음, 첫 `</h1>` 바로 뒤에 카드를 끼운다" 는 방법 하나로 세 화면을 모두 처리하기로 했습니다.

> 💡 **포인트**: 고치기 전에 **비슷한 곳들의 공통 모양**을 찾으면, 작은 함수 하나로 여러 곳을 같은 방법으로 고칠 수 있습니다.

## 🎬 장면 5. 테스트 먼저 쓰기 (도우미)

### 5-1. 기능 테스트: `tests/test_meal.py` (16개)

먼저 **나이스 API 가 실제로 돌려주는 모양과 똑같은 가짜 응답**을 테스트 안에 만들었습니다. 그래서 테스트는 인터넷에 접속하지 않습니다.

```python
ROW = {"ATPT_OFCDC_SC_CODE": "X00", "SD_SCHUL_CODE": "0000000", "MMEAL_SC_CODE": "2", "MMEAL_SC_NM": "중식",
       "MLSV_YMD": "20261211",
       "DDISH_NM": "쌀밥(자율:잡곡밥)m <br/>떡국m (1.5.6.13.16)<br/>감자채볶음m (5)<br/>방울핫도그m (1.2.5.6.10.12.13)"
                   "<br/>배추김치(완) (9.13)<br/>열대과일샐러드m ()<br/>참나물무침s",
       "CAL_INFO": "813.4 Kcal"}
OK = {"mealServiceDietInfo": [{"head": [...]}, {"row": [ROW]}]}
NO_DATA = {"RESULT": {"CODE": "INFO-200", "MESSAGE": "해당하는 데이터가 없습니다."}}
BAD_KEY = {"RESULT": {"CODE": "ERROR-290", "MESSAGE": "인증키가 유효하지 않습니다."}}
```

- 메뉴 이름은 `<br/>` 로 나뉘고, 끝에 학교가 붙인 표시(`m`, `s`)와 알레르기 번호 `(1.5.6.13.16)` 가 붙어 옵니다.
- **급식이 없는 날**(`INFO-200`)과 **인증키 오류**(`ERROR-290`)도 미리 만들어 두었습니다. 잘 될 때만이 아니라 안 될 때도 시험해야 하니까요.

메뉴 하나를 정리하는 테스트입니다. 이 표가 곧 **"메뉴 정리 기능의 채점 기준표"** 입니다.

```python
def test_dish_markers_and_allergy_numbers(self):
    self.assertEqual(M.parse_dish("떡국m (1.5.6.13.16)"), {"name": "떡국", "allergens": [1, 5, 6, 13, 16]})
    self.assertEqual(M.parse_dish("쌀밥(자율:잡곡밥)m "), {"name": "쌀밥(자율:잡곡밥)", "allergens": []})
    self.assertEqual(M.parse_dish("배추김치(완) (9.13)"), {"name": "배추김치(완)", "allergens": [9, 13]})
    self.assertEqual(M.parse_dish("열대과일샐러드m ()"), {"name": "열대과일샐러드", "allergens": []})
    self.assertEqual(M.parse_dish("참나물무침s"), {"name": "참나물무침", "allergens": []})
    self.assertEqual(M.parse_dish("돈까스*5.6.10."), {"name": "돈까스", "allergens": [5, 6, 10]})   # 옛 형식(괄호 없음)
    self.assertEqual(M.parse_dish("명태까스&amp;소스"), {"name": "명태까스&소스", "allergens": []})
    self.assertEqual(M.parse_dish("우유 (2.99)")["allergens"], [2])        # 1~19 밖 번호는 버림
```

- `배추김치(완)` 의 `(완)` 은 **메뉴 이름의 일부**(완제품)라서 남기고, `(9.13)` 처럼 숫자만 든 괄호만 알레르기로 봅니다. 이런 **헷갈리기 쉬운 경우**를 테스트에 넣어 두는 것이 중요합니다.

"하루에 한 번만 부른다" 는 약속도 테스트로 씁니다. `fetch` 자리에 **호출 횟수를 세는 가짜 함수**를 넣고, 다섯 번 불러도 실제 호출은 1번인지 봅니다.

```python
def test_one_call_per_day(self):
    for _ in range(5):
        self.assertEqual(self.get(self.fetch_ok)["kcal"], "813.4 Kcal")
    self.assertEqual(self.calls, 1)
    self.get(self.fetch_ok, date(2026, 12, 14))            # 날이 바뀌면 다시 받음
    self.assertEqual(self.calls, 2)

def test_failure_retried_after_wait(self):
    self.assertIsNone(self.get(self.fetch_fail))
    self.assertIsNone(self.get(self.fetch_fail))            # 바로 다시 부르지 않음
    self.assertEqual(self.calls, 1)
    self.t += M.RETRY_SECONDS + 1
    self.assertEqual(self.get(self.fetch_ok)["kcal"], "813.4 Kcal")
    self.assertEqual(self.calls, 2)
```

- 실패 뒤 10분 기다리는 것을 진짜로 10분 기다려 시험할 수는 없습니다. 그래서 **시계(`now`)도 바깥에서 넣을 수 있게** 설계하고, 테스트에서는 `self.t` 를 600초 넘게 더해 "10분이 지났다" 고 칩니다.

마지막으로 안전장치 테스트입니다. 설정이 없으면 **인터넷에 접속조차 하지 않는지**, 오류가 나도 **예외를 밖으로 던지지 않는지** 봅니다.

```python
def test_today_card_off_without_setting(self):
    fetch = mock.Mock(side_effect=AssertionError("인터넷에 접속하면 안 됨"))
    with mock.patch.dict("os.environ", {"MEAL_SCHOOL": "", "NEIS_SCHOOL": ""}):
        self.assertEqual(M.today_card(DAY, fetch=fetch, cache=M.MealCache()), "")

def test_today_card_never_raises(self):
    with mock.patch.dict("os.environ", {"MEAL_SCHOOL": "X00:0000000"}):
        self.assertEqual(M.today_card(DAY, fetch=lambda u: BAD_KEY, cache=M.MealCache()), "")
        self.assertEqual(M.today_card(DAY, fetch=lambda u: 1 / 0, cache=M.MealCache()), "")
```

- `1 / 0` 은 일부러 오류(ZeroDivisionError)를 일으키는 가짜 함수입니다. "어떤 오류가 나도 빈 카드" 를 시험합니다.

### 5-2. 화면 테스트: `tests/test_dashboards.py` 의 `TestMealCard` (3개)

화면 테스트에서는 급식 기능을 **대역(mock)으로 바꿔 끼웁니다**. 카드 HTML 을 정해진 문자열로 돌려주게 하고, 그 문자열이 화면의 제목 아래에 들어갔는지만 봅니다.

```python
class TestMealCard(unittest.TestCase):
    CARD = '<div class="card meal">\U0001F371 오늘 점심 테스트</div>'

    def page(self, path, cookies, card):
        from unittest import mock
        with mock.patch.object(dashboards.MEAL, "today_card", return_value=card) as m:
            r = run(call(self.app, path, cookies=cookies))
        return r, m

    def test_card_on_three_pages(self):
        for path, ck in (("/me", 학생 쿠키), ("/teacher", 교사 쿠키), ("/admin", 관리자 쿠키)):
            r, m = self.page(path, ck, self.CARD)
            self.assertEqual(r["status"], 200, path)
            self.assertIn(self.CARD, r["text"], path)
            self.assertLess(r["text"].index("</h1>"), r["text"].index(self.CARD), path)   # 제목 바로 아래
            m.assert_called_once()
```

(쿠키 부분은 읽기 쉽게 줄였습니다. 실제 코드는 `cookie_for("s1", "student")` 처럼 테스트용 로그인 쿠키를 만듭니다.)

### 5-3. 테스트를 BDD 문장으로 읽기

| Given (상황) | When (행동) | Then (결과) | 테스트 |
|---|---|---|---|
| 급식이 있는 날 | 학생·교사·관리자가 자기 화면을 열면 | 제목 바로 아래에 점심 카드 | `test_card_on_three_pages` |
| 급식이 없는 날(빈 카드) | 학생이 `/me` 를 열면 | 카드 없이 화면은 정상 | `test_no_card_when_empty` |
| 카드가 있어도 | 반복 오답 화면 `/me/stuck` 을 열면 | 카드가 붙지 않음 | `test_not_on_other_pages` |
| 학생 수백 명이 | 같은 날 여러 번 열어도 | API 는 하루 한 번만 | `test_one_call_per_day` |
| API 가 실패하면 | 바로 다시 열어도 | 다시 부르지 않고, 10분 뒤 재시도 | `test_failure_retried_after_wait` |
| 학교 코드 설정이 없으면 | 화면을 열 때 | 인터넷에 접속하지 않고 카드 없음 | `test_today_card_off_without_setting` |
| 메뉴 이름에 `<script>` 가 들어오면 | 카드를 만들 때 | 글자로만 보이고 실행되지 않음 | `test_card_escapes_html` |

마지막 줄은 보안 테스트입니다. 바깥에서 받은 글자를 HTML 에 그대로 넣으면, 누군가 메뉴 이름에 스크립트를 숨겨 다른 사람의 브라우저에서 실행시킬 수 있습니다(XSS). 그래서 `html.escape` 로 `<` 를 `&lt;` 로 바꿉니다.

> 💡 **포인트**: 테스트 이름과 BDD 문장을 나란히 두면, 코드를 모르는 사람(선생님·사용자)도 **"이 앱이 무엇을 약속하는지"** 를 읽을 수 있습니다.

## 🎬 장면 6. 🔴 빨강 확인 (도우미)

`app/meal.py` 가 아직 없는 상태에서 새 테스트 두 파일을 실행했습니다.

```bash
python -m unittest tests.test_meal tests.test_dashboards 2>&1 | tail -5
```

```
----------------------------------------------------------------------
Ran 71 tests in 0.767s

FAILED (errors=4)
```

**해설: 왜 4개일까?**

- `test_meal.py` 는 첫 줄의 `from app import meal` 에서 바로 멈춥니다(`ModuleNotFoundError`). 파일 전체가 **오류 1개**로 셉니다.
- `test_dashboards.py` 의 기존 테스트 67개는 그대로 통과하고, 새 `TestMealCard` **3개**가 `dashboards.MEAL` 이 없어서 오류입니다.
- 1 + 3 = 4. (전체 71 = `test_meal` 오류 1 + 대시보드 70) **새로 쓴 것만 실패하고 예전 것은 통과** — 예상과 정확히 같습니다.

> 💡 **포인트**: 빨강의 **개수와 까닭이 예상과 같은지**까지 확인합니다. 예상하지 않은 테스트가 실패했다면, 테스트를 잘못 썼거나 다른 곳을 건드린 것입니다.

## 🎬 장면 7. 🟢 초록: 구현 (도우미)

### 7-1. `app/meal.py` — 메뉴 하나 정리

```python
_PAREN_NUMS = re.compile(r"\s*\(([\d.\s]*)\)\s*$")                 # 떡국 (1.5.6) · 샐러드 ()
_BARE_NUMS = re.compile(r"(?<=[가-힣)a-zA-Z*#])((?:\d{1,2}\.)+\d{0,2})$")  # 옛 형식: 돈까스*5.6.10.
_MARK = re.compile(r"(?:(?<=[가-힣)])[a-z]|[*#★☆]+)$")           # 학교가 붙인 표시: 쌀밥m · 무침s · 국*

def parse_dish(raw: str) -> dict:
    """'떡국m (1.5.6.13.16)' -> {'name': '떡국', 'allergens': [1, 5, 6, 13, 16]}"""
    s = html.unescape(raw or "").strip()
    nums = ""
    m = _PAREN_NUMS.search(s)
    if m and (m.group(1).strip() == "" or re.fullmatch(r"[\d.\s]+", m.group(1))):
        nums, s = m.group(1), s[:m.start()].strip()
    else:
        m = _BARE_NUMS.search(s)
        if m:
            nums, s = m.group(1), s[:m.start()].strip()
    for _ in range(2):                                   # 'm*' 처럼 두 개 붙은 경우까지
        s = _MARK.sub("", s).strip()
    allergens = []
    for n in re.findall(r"\d+", nums):
        k = int(n)
        if k in ALLERGENS and k not in allergens:
            allergens.append(k)
    return {"name": s, "allergens": allergens}
```

- **정규식(regex)** 은 글자의 모양을 찾는 식입니다. `\(([\d.\s]*)\)\s*$` 는 "**끝에 있는**, 숫자·점·공백만 든 괄호" 라는 뜻입니다. 그래서 `(완)` 은 걸리지 않습니다.
- `_MARK` 의 `(?<=[가-힣)])[a-z]` 는 "한글이나 `)` **바로 뒤에 붙은** 영어 소문자 한 글자" 입니다. `쌀밥m` 의 `m` 은 지우지만, 영어로 된 메뉴 이름은 건드리지 않습니다.
- 알레르기 번호는 **1~19 만** 받습니다(식약처 고시 번호). 이상한 번호(`99`)는 버립니다.

### 7-2. 하루 캐시와 안전한 실패

```python
class MealCache:
    """(학교, 날짜) 마다 한 번만 받는다. 실패는 RETRY_SECONDS 동안만 기억한다."""

    def get(self, school, day: date, key: str, fetch, now: float | None = None):
        now = time.monotonic() if now is None else now
        k = (school, day.isoformat())
        with self._lock:                                  # 동시에 여러 학생이 열어도 한 번만 부름
            hit = self._data.get(k)
            if hit is not None and (hit[1] is None or now < hit[1]):
                return hit[0]
            try:
                meal, retry_at = parse_meal(fetch(api_url(school, day, key))), None
            except Exception as e:                        # 네트워크·인증키·형식 오류: 카드만 숨김
                print("[급식 실패]", type(e).__name__, str(e)[:120], flush=True)
                meal, retry_at = None, now + RETRY_SECONDS
            self._data = {kk: v for kk, v in self._data.items() if kk[1] == k[1]}   # 지난 날짜는 버림
            self._data[k] = (meal, retry_at)
            return meal
```

- **캐시**는 "한 번 알아낸 답을 적어 두는 메모장" 입니다. 열쇠는 `(학교, 날짜)` 입니다. 날짜가 바뀌면 열쇠가 달라져 새로 받습니다.
- 성공했거나 "급식 없음" 이면 `retry_at = None`(그날 내내 기억), 실패면 `retry_at = 지금 + 600초`(10분만 기억)로 적습니다.
- `fetch` 와 `now` 를 **바깥에서 받는 것**이 테스트를 가능하게 한 설계입니다. 운영에서는 진짜 인터넷 함수(`fetch_json`)와 진짜 시계가, 테스트에서는 가짜가 들어갑니다. 이런 방식을 **의존성 주입**이라고 부릅니다.
- `threading.Lock` 은 쉬는 시간에 학생 수십 명이 동시에 열어도 API 를 한 번만 부르게 하는 **줄 세우기**입니다.

```python
def today_card(day: date, fetch=None, cache: MealCache | None = None) -> str:
    """설정이 없거나, 급식이 없거나, 실패하면 빈 문자열. 절대 예외를 내지 않는다."""
    try:
        school = school_of(os.environ.get("NEIS_SCHOOL")) or school_of(os.environ.get("MEAL_SCHOOL"))
        if not school:
            return ""
        meal = (cache or CACHE).get(school, day, os.environ.get("NEIS_KEY", "").strip(), fetch or fetch_json)
        return card_html(meal, day) if meal else ""
    except Exception as e:
        print("[급식 실패]", type(e).__name__, str(e)[:120], flush=True)
        return ""
```

> 위 두 발췌(`today_card` 와 설정 없음 테스트)는 지금 코드입니다. 12-11 처음 판은 `MEAL_SCHOOL` 만 읽었고, 15-8 에서 학사 일정과 학교 코드를 함께 쓰려고 `NEIS_SCHOOL` 을 먼저 읽게 바꾸었습니다. 그래서 테스트도 두 값을 모두 비웁니다.

- 화면 쪽에서 부르는 함수는 이것 하나입니다. **무슨 일이 있어도 문자열을 돌려줍니다.** 점심 카드는 "있으면 좋은 것" 이라, 그 때문에 학생 화면 전체가 오류가 나면 안 되기 때문입니다.

### 7-3. `app/dashboards.py` — 세 화면에 끼우기

```python
from app import meal as MEAL

def with_meal(body: str) -> str:
    """오늘 점심 카드(app.meal)를 첫 제목(h1) 바로 아래에 넣는다. 급식이 없거나 설정이 없으면 그대로."""
    card = MEAL.today_card(today_kst())
    if not card:
        return body
    i = body.find("</h1>")
    return body[:i + 5] + card + body[i + 5:] if i >= 0 else card + body
```

그리고 `me()`, `teacher()`, `admin()` 세 함수에서 `body = (…)` 를 다 만든 다음 줄에 한 줄씩 더했습니다.

```python
        body = with_meal(body)
```

- `"</h1>"` 는 다섯 글자라서 `i + 5` 가 "제목이 끝난 바로 뒤" 입니다.
- 카드 색(`.meal{background:#fff8ed}` 등) CSS 한 줄도 더했습니다.

### 7-4. 다시 실행

```
Ran 86 tests in 0.526s

OK
```

> 12-11 그날의 숫자입니다. 1권 실습 압축파일 12-15 판에서 같은 명령은 `Ran 89 tests … OK` 입니다(뒤에 더한 테스트 포함).

새 테스트 19개(16 + 3)와 기존 대시보드 테스트 67개가 모두 통과했습니다. (출력에 `[급식 실패] OSError timeout` 같은 줄이 섞여 나오는데, **일부러 실패를 흉내 낸 테스트**가 찍은 로그라 정상입니다.)

## 🎬 장면 8. 전체 테스트(회귀)와 실제 API 확인 (도우미)

### 8-1. 회귀 테스트

```bash
python -m unittest discover -s tests 2>&1 | grep -E "^(Ran|OK|FAILED)"
```

```
Ran 452 tests in 16.516s
OK
```

**회귀(regression) 테스트**는 "새 기능을 넣다가 **예전 기능이 뒤로 물러나(망가지지) 않았는지**" 보는 것입니다. 이 앱에 이미 있던 433개 테스트가 그대로 통과했습니다(433 + 새 19 = 452).

### 8-2. 진짜 API 로 한 번

테스트는 가짜 응답으로 했으니, 실제 나이스 API 가 정말 그 모양으로 주는지 **한 번은 진짜로** 확인했습니다(학교 코드는 가림).

```bash
python -c "
from datetime import date
from app import meal as M
for d in (date(2026,12,11), date(2026,12,1), date(2026,12,13)):
    raw = M.fetch_json(M.api_url(('〈교육청〉','〈학교코드〉'), d, ''))
    print(d, M.parse_meal(raw))
"
```

```
2026-12-11 {'dishes': [{'name': '쌀밥(자율:잡곡밥)', 'allergens': []}, {'name': '새알미역국', 'allergens': [6, 16]},
            {'name': '수육', 'allergens': [5, 6, 10, 13]}, … {'name': '생크림요거트', 'allergens': [2]}], 'kcal': '872.8 Kcal'}
2026-12-01 {'dishes': [{'name': '쌀밥(자율:잡곡밥)', …}, {'name': '로제매콤짬뽕국', 'allergens': [5, 6, 9, 10, 13, 17, 18]}, …],
            'kcal': '837.7 Kcal'}
2026-12-13 none
```

- 12-01 메뉴가 사람이 처음 보낸 캡처의 중식과 **똑같았습니다.** 일요일(12-13)은 급식이 없어 `None`.
- **인증키 없이도** 하루 한 끼는 받아졌습니다. 그래서 `NEIS_KEY` 는 "선택" 으로 두었습니다.

> 💡 **포인트**: 가짜(mock)로 만든 테스트는 빠르고 안정적이지만, **가짜가 진짜와 같은 모양인지는 한 번 진짜로 확인**해야 합니다.

## 🎬 장면 9. 기록과 보고 (도우미)

### 9-1. 상태 파일 갱신

이 저장소의 `CLAUDE.md` 에는 "작업이 끝나면 `PROJECT_STATUS.md` 를 최신 상태로 갱신해 줘" 라고 적혀 있습니다. 그래서 도우미는 5절(최근 수정한 파일)에 이 작업을 적었습니다. 이때 **작은 실수**가 있었습니다. 테스트 수를 `17개` 라고 적었다가, 직접 세어 보니 16개(5 + 2 + 3 + 6)여서 바로 고쳤습니다.

```bash
sed -i 's/`tests\/test_meal.py`(17개)/`tests\/test_meal.py`(16개)/' PROJECT_STATUS.md
```

> 💡 **포인트**: 도우미도 틀립니다. 숫자는 **세어서 확인**하고, 틀린 것은 그 자리에서 고칩니다.

### 9-2. 사람에게 보낸 보고 (줄여 옮김)

```
| 상태 | 파일                      | 내용                                       |
|------|---------------------------|--------------------------------------------|
| U    | app/meal.py               | 급식 받아 오기·정리·하루 캐시·카드          |
| M    | app/dashboards.py         | 세 화면 제목 아래에 카드, 카드 CSS          |
| U    | tests/test_meal.py        | 16개                                        |
| M    | tests/test_dashboards.py  | 3개                                         |
| M    | PROJECT_STATUS.md         | 작업 기록                                   |

이번에는 코드를 바꿨으니 커밋하고 배포해야 해요.
  git add … ; git commit -m "오늘 점심 카드: 내 기록·교사·관리자 (열량·알레르기)"
  powershell -ExecutionPolicy Bypass -File scripts\deploy_hf.ps1
배포 뒤 Space → Settings → Variables 에 MEAL_SCHOOL = 교육청코드:학교코드 → Restart
```

- `U`(Untracked, 새 파일)와 `M`(Modified, 수정)은 VS Code 탐색기와 `git status` 에 보이는 글자 그대로입니다. 사람이 **무엇을 확인해야 하는지** 바로 압니다.
- 커밋·배포·Space 설정은 **명령만 주고 실행하지 않았습니다.** 학생이 쓰는 운영 앱이 바뀌는 일이라 사람이 확인하고 직접 합니다(10-5 의 5절).

## 🎬 장면 10. 다듬기(리팩터)와 공개 전 정리 (도우미)

이 기록을 책과 코드 묶음으로 만들면서, 코드와 테스트에 예시로 들어 있던 **실제 학교 코드**를 발견했습니다. 공개 저장소와 책에 들어갈 코드라서, 동작은 그대로 두고 예시 값만 `X00:0000000` 으로 바꿨습니다. 이것도 일종의 **다듬기**입니다. 바꾼 뒤에는 반드시 다시 초록을 확인합니다.

```bash
sed -i 's/〈실제 코드〉/X00:0000000/g; …' app/meal.py tests/test_meal.py
python -m unittest tests.test_meal tests.test_dashboards 2>&1 | tail -1
```

```
OK
```

> 💡 **포인트**: 다듬기의 규칙은 하나입니다. **동작은 바꾸지 않고, 바꾼 뒤엔 테스트로 확인한다.** 테스트가 있으니 마음 놓고 고칠 수 있습니다.

## 🎬 장면 11. 반영: 배포 순서와 명령 (사람)

여기서부터는 사람의 몫입니다. 사람이 "앱 배포 명령어도 작성해줘" 라고 하자, 도우미는 먼저 바뀐 파일 목록과 배포 스크립트(`scripts/deploy_hf.ps1`)를 읽어 **커밋하지 않은 파일이 있으면 배포가 멈춘다**는 것을 확인했습니다. 그리고 아래 다섯 단계를 정리해 주었습니다.

```bash
git status --short                       # 도우미가 확인한 바뀐 파일
sed -n 1,30p scripts/deploy_hf.ps1       # 배포 스크립트의 조건 확인
```

```
 M PROJECT_STATUS.md
 M app/dashboards.py
 M tests/test_dashboards.py
?? app/meal.py
?? tests/test_meal.py
```

`deploy_hf.ps1` 의 첫 부분입니다. 커밋하지 않은 변경이 있으면 멈추고, `main` 이 아니면 멈춥니다. 그리고 **Space 에만** 올리고 GitHub(`origin`)는 건드리지 않습니다.

```powershell
$dirty = git status --porcelain
if ($dirty) {
    Write-Host "There are uncommitted changes. Commit them first (git add . ; git commit -m ...)."
    $dirty
    exit 1
}
$cur = git branch --show-current
if ($cur -ne "main") {
    Write-Host "Switch to main first: git checkout main"
    exit 1
}
```

### 11-1. 테스트 → 커밋 → 배포 (PowerShell)

```powershell
Set-Location D:\math2026113-_pdf\math20261127

# ① 마지막 확인: 전체 테스트 (끝에 "Ran 452 tests … OK" 가 나와야 함)
python -m unittest discover -s tests

# ② 바뀐 파일 확인 (위의 5개만 나와야 함)
git status --short

# ③ 커밋
git add app/meal.py app/dashboards.py tests/test_meal.py tests/test_dashboards.py PROJECT_STATUS.md
git commit -m "오늘 점심 카드: 내 기록·교사·관리자 (열량·알레르기)"

# ④ Hugging Face Space 에 배포 (GitHub 에는 올라가지 않음)
powershell -ExecutionPolicy Bypass -File scripts\deploy_hf.ps1
```

④가 끝나면 `Done. Watch the build in the Space > Logs tab.` 이 나옵니다. `There are uncommitted changes` 가 나오면 ③이 빠진 것이니, 그 아래 나온 파일을 확인하고 다시 커밋합니다.

- `git add .` 로 모두 올리지 않고 **파일 이름을 하나씩** 적었습니다. 실수로 만든 임시 파일이나 비밀 값 파일이 함께 올라가는 것을 막기 위해서입니다.
- 커밋 메시지는 "무엇을 했는지" 를 사람이 읽을 수 있게 씁니다. 나중에 `git log` 로 이 기능이 언제 들어왔는지 찾을 수 있습니다.

### 11-2. Space 설정 (브라우저)

1. Space → **Logs** 에서 빌드가 끝나고 `Uvicorn running on http://0.0.0.0:7860` 이 나올 때까지 기다립니다.
2. Space → **Settings** → **Variables and secrets** → **New variable**
   - Name: `MEAL_SCHOOL`
   - Value: `교육청코드:학교코드` (형식 예: `X00:0000000`)
   - 학교 코드는 비밀이 아니라서 Secret 이 아닌 **Variable** 로 넣습니다.
3. 저장하면 Space 가 다시 시작됩니다. 안 되면 **Restart this Space** 를 누릅니다.
4. (선택) 나이스 인증키를 받았다면 **New secret** → `NEIS_KEY`. 인증키는 비밀이라 **Secret** 입니다.

같은 날 학교 와이파이 제한(13-4)의 `ALLOWED_NETWORKS` Secret 도 넣을 예정이라면, 같은 화면에서 함께 넣고 Restart 한 번으로 둘 다 반영합니다.

### 11-3. 반영 확인

| 계정 | 주소 | 확인할 것 |
|---|---|---|
| 학생 | `/me` | '내 기록' 제목 바로 아래 🍱 오늘 점심 카드, 열량, '알레르기 정보' 펼침 |
| 교사 | `/teacher` | 학급 현황 제목 아래 같은 카드 |
| 관리자 | `/admin` | 관리자 제목 아래 같은 카드 |

- 장면 8 에서 API 로 본 오늘 메뉴(12-11 은 새알미역국·수육 등, 872.8 Kcal)와 같은지 봅니다.
- 카드가 안 보이면 Space → Logs 에서 `[급식 실패]` 줄을 찾습니다. 그 줄이 없으면 `MEAL_SCHOOL` 값의 오타(가운데 `:` 포함)를 의심합니다.
- 주말·방학처럼 급식이 없는 날은 카드가 없는 것이 정상입니다.

### 11-4. 문제가 생기면 되돌리기

- **카드만 끄기**(가장 빠름): Space Variables 에서 `MEAL_SCHOOL` 을 지우고 Restart. 코드는 그대로 두고 카드만 사라집니다. 설정이 없으면 인터넷에 접속조차 하지 않는다는 것은 장면 5 의 `test_today_card_off_without_setting` 이 지켜 줍니다.
- **코드까지 되돌리기**:

```powershell
git revert --no-edit HEAD
powershell -ExecutionPolicy Bypass -File scripts\deploy_hf.ps1
```

`git revert` 는 지난 커밋을 지우지 않고, **반대로 되돌리는 새 커밋**을 만듭니다. 기록이 남아 나중에 다시 살리기도 쉽습니다.

### 11-5. (원할 때) GitHub 에도 올리기

배포 스크립트는 Space 에만 올립니다. GitHub 저장소도 맞추고 싶을 때 사람이 직접 실행합니다.

```powershell
git push origin main
```

> 💡 **포인트**: 배포는 **스위치(설정)와 코드를 나눠** 두면 안전합니다. 코드는 먼저 올려 두고, 설정 한 줄로 켜고 끕니다. 문제가 생기면 설정만 지워 바로 끌 수 있습니다.

![카드: 처음엔 접혀 있음](../assets/15-7-card-closed.png)

![카드: '알레르기 정보'를 펼친 모습](../assets/15-7-card-open.png)


## 누가 무엇을 했나

| 단계 | 사람 | 도우미 |
|---|---|---|
| 요구 | 무엇을, 얼마나, 질문 | — |
| 계획 | — | 위치·자료 출처·실패 처리·테스트 계획, 질문 2개 |
| 결정 | 세 화면, 열량, 알레르기 | 애매한 말의 해석을 먼저 알림 |
| 테스트 | — | 가짜 응답, 16 + 3개, BDD 로 읽히는 이름 |
| 빨강·초록·회귀 | — | 실패 4 → 통과 86 → 전체 452, 실제 API 1회 |
| 기록·보고 | 보고를 읽고 확인 | 상태 파일, 실수(17→16) 수정, U/M 표, 명령 |
| 반영 | **커밋·배포·Space 설정·확인** | 배포 스크립트 조건 확인, 1~5단계 명령·확인표·되돌리기 준비 |

이 기능을 만드는 동안 사람이 보낸 말은 **세 번**(요구, 결정, 배포 명령 요청)뿐이었습니다. 나머지는 도우미가 규칙대로 진행했고, 사람은 **결정과 확인과 반영**만 했습니다. 바이브 코딩에서 사람의 일은 코드를 치는 것이 아니라 **무엇을 만들지 정하고, 결과가 맞는지 판단하는 것**입니다.

## 되돌아보기

**잘된 점**

- 테스트가 인터넷 없이 0.5초 안에 끝납니다. 언제든 몇 번이고 돌릴 수 있습니다.
- 급식 API 가 멈춰도 학생 화면은 열립니다(안전한 실패). 이 약속이 테스트로 지켜집니다.
- 학교 코드를 설정(`MEAL_SCHOOL`)으로 빼 두어, 다른 학교도 코드 수정 없이 씁니다.

**알고 쓰는 한계**

- 캐시는 서버 **메모리**에 있습니다. Space 를 재시작하면 비고, 그날 첫 화면이 API 를 다시 부릅니다(하루 1~2번이라 괜찮음).
- 그날 처음 연 사람은 API 응답을 기다립니다(최대 3초). 그 사이 다른 사람은 줄을 서서 기다립니다. 학생 수가 아주 많다면, 아침에 미리 받아 두는 방식으로 바꿀 수 있습니다.
- 시험·방학처럼 급식이 없는 날은 카드가 저절로 숨지만, 그날이 학사 일정(13-4)과 맞는지는 따로 보지 않습니다.

## 직접 해 보기

- 2권 10-8 에서 `meal-card-tdd.zip` 으로 빨강 → 초록을 직접 봅니다.
- 같은 방식으로 새 요구를 하나 더해 봅니다. 예: "저녁도 보여 줘", "내 알레르기가 든 메뉴에 ⚠️ 표시". 연습용 테스트가 zip 의 `3_practice` 에 있습니다.
- 도우미와 일하는 일반 요령은 2권 10-5, 이 앱의 테스트 전체는 11-3 에 있습니다.
