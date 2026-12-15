학생이 답을 하나 제출하면 앱 안에서는 무슨 일이 일어날까요? 이 쪽에서는 앱을 **네 층**으로 나누어, 요청 하나가 층을 지나가는 길을 따라갑니다.

| 층 | 파일 | 하는 일 | 바깥 세계와의 관계 |
|---|---|---|---|
| 서버 | `server.py`, `auth.py` | 주소 나누기, 로그인 확인 | 브라우저와 통신 |
| 화면 | `main.py`, `tutor.py`, `dashboards.py` | 카드·문제·결과·대시보드 그리기 | 서버를 통해서만 |
| 엔진 | `engine.py` | 문제 고르기, 채점, 사다리 | **없음** (순수 계산) |
| 저장소 | `store.py`, `data_source.py` | 문항 읽기, 풀이 기록 저장 | Supabase 와 통신 |

## 이 장에서 배울 것

- FastAPI(Starlette) 서버 위에 Gradio 화면을 `/app` 에 붙이는 구조
- 엔진은 DB·네트워크를 쓰지 않는 순수 규칙이라는 것과 그 장점
- 저장소 층은 Supabase REST 를 서버에서만 부른다는 것
- 답 하나를 제출했을 때 네 층을 지나는 길

## 1. 서버 층: 주소마다 담당자 정하기

01-1 에서 본 `create_app` 은 경로 목록을 받아 등록합니다. 로그인 관련 경로 목록을 만드는 것이 `build_routes` 입니다.

```python
def build_routes(cfg: auth.Config, http=auth.http_json) -> list[tuple[str, object]]:
    """(경로, 처리 함수) 목록. 함수는 Request 를 받아 응답을 돌려준다."""

    base_host = urllib.parse.urlparse(cfg.base_url).netloc

    def current(request: Request):
        return auth.user_from_cookies(request.cookies, cfg.secret)
    ...
    async def home(request: Request):
        if wrong_host(request):
            return wrong_host(request)
        return RedirectResponse("/app" if current(request) else "/login", status_code=303)
    ...
    return [("/", home), ("/login", login), ("/login/start", login_start),
            ("/auth/callback", callback), ("/logout", logout), ("/healthz", healthz)]
```

**핵심 설명**

- **경로 목록을 돌려주는 함수**로 만들었습니다. 서버 프레임워크에 직접 등록하지 않고 `(경로, 함수)` 쌍의 목록만 돌려줍니다. 그래서 테스트에서는 서버를 띄우지 않고 목록에서 함수를 꺼내 가짜 요청으로 호출해 볼 수 있습니다.
- **`http=auth.http_json` 인자**는 Supabase 를 부르는 함수입니다. 테스트에서는 이 자리에 가짜 함수를 넣어, 인터넷 없이 로그인 흐름 전체를 시험합니다(11-3).
- **`/healthz`** 는 `ok` 한 줄만 돌려주는 경로입니다. 배포 직후 서버가 살아 있는지 확인할 때 씁니다.
- 대시보드 경로(`/me`, `/teacher`, `/admin`)도 같은 방식으로 `dashboards.routes` 가 목록을 돌려줍니다. 다만 GET 과 POST 를 모두 쓰므로 `(경로, 함수, 방식)` 세 개짜리입니다.

### Gradio 를 서버 안에 붙이기

Gradio 는 원래 혼자 서버를 띄우는 도구입니다(`demo.launch()`). 하지만 이 앱은 구글 로그인, HTML 대시보드처럼 Gradio 밖의 화면도 필요합니다. 그래서 FastAPI 서버를 먼저 만들고 그 안의 `/app` 경로에 Gradio 를 붙였습니다.

```python
    app.add_middleware(Guard, secret=cfg.secret)
    ...                                                  # 학교 와이파이 제한(NetworkGuard, 01-1·13-4)
    extra = {k: v for k, v in ui.LAUNCH_CSS.items() if k in inspect.signature(gr.mount_gradio_app).parameters}
    return gr.mount_gradio_app(app, ui.demo, path="/app", **extra)
```

`Guard` 는 모든 요청 앞에 서는 문지기입니다. `/app` 으로 시작하는 요청은 Gradio 에 닿기 전에 로그인 쿠키를 검사받습니다. Gradio 는 실시간 통신(웹소켓)을 쓰므로, `Guard` 를 웹소켓까지 처리하는 순수 ASGI 방식으로 만들었습니다(10-2).

## 2. 화면 층: 상태를 들고 다니기

`main.py` 는 Gradio 로 카드와 문제 화면을 만듭니다. 화면 코드가 직접 엔진을 부르지는 않고, 엔진을 화면용으로 감싼 `Tutor`(`tutor.py`)를 거칩니다.

```python
@dataclass
class Tutor:
    pool: Pool
    units: list[dict]
    rules: Rules = Rules()
    ...
    def start(self, unit_id: str, level_ko: str, seed: int | None = None) -> dict:
        s = start_session(self.pool, unit_id, LEVEL_FROM_KO[level_ko], self.rules)
        return {"session": s, "rng": random.Random(seed), "t0": time.time(), "saved": False,
```

`main.py` 는 시작할 때 `Tutor` 를 두 개 만듭니다.

```python
_ALL_ROWS = load_questions("teacher")                                   # 검수 전 문항 포함 전체
_UNITS = load_units({r.get("unit_id") for r in _ALL_ROWS})              # 시범 단원 + 문항이 있는 단원
_STUDENT_ROWS = _ALL_ROWS if STUDENT_SEES_DRAFT else [r for r in _ALL_ROWS if visible_for(r, "student")]
TUTORS = {"teacher": Tutor(Pool(_ALL_ROWS), _UNITS), "student": Tutor(Pool(_STUDENT_ROWS), _UNITS)}
```

**핵심 설명**

- **교사용과 학생용 문항 묶음을 따로 둡니다.** 교사는 검수 전 문항까지 풀어 보고, 학생은 공개 문항만 받습니다. 로그인한 사람의 역할에 따라 `TUTORS["teacher"]` 나 `TUTORS["student"]` 를 씁니다.
- **문항은 서버가 시작할 때 한 번만 읽습니다.** 학생이 카드를 누를 때마다 DB 에서 1만 문항을 다시 읽으면 느립니다. 대신 문항을 고친 뒤에는 **서버를 다시 시작해야** 반영됩니다. 운영 중 자주 만나는 일이라 12장과 13장에서 다시 다룹니다.
- **세션 상태(`st`)는 딕셔너리 하나**입니다. 엔진의 세션, 난수 생성기, 시작 시각이 들어 있고, Gradio 의 `gr.State` 에 담겨 학생마다 따로 유지됩니다. `seed` 를 줄 수 있게 한 것은 테스트에서 문제 순서를 고정하기 위해서입니다.

## 3. 엔진 층: 바깥 세계를 모르는 계산기

엔진은 이 앱의 두뇌이지만, 가장 단순한 층입니다. 파일 맨 위의 설명이 그 성격을 정합니다.

```python
"""학습 엔진: 문항 선택(하→중→상 사다리, 오답 재도전)과 채점.

이 모듈은 DB·네트워크·LLM 을 전혀 쓰지 않는 '결정형' 규칙입니다. 같은 입력이면 항상 같은 결과가 나오고,
정답 판정은 문항의 정답표(answer, accepted_answers)와의 비교로만 이루어집니다. (LLM 은 판정에 관여하지 않음)
문항 목록(pool)은 호출하는 쪽(Gradio 앱)이 DB 에서 가져와 넘깁니다. 어떤 문항을 pool 에 넣을지(draft 포함 여부)도 호출하는 쪽이 정합니다.
...
"""
```

**핵심 설명**

- **엔진은 문항을 직접 읽지 않습니다.** "문항 목록(pool)은 호출하는 쪽이 넘깁니다." 문항이 파일에서 왔는지 DB 에서 왔는지, 초안이 섞였는지도 엔진은 모릅니다. 그런 결정은 바깥 층이 합니다.
- **그래서 테스트가 쉽습니다.** 문항 세 개짜리 목록을 손으로 만들어 넘기면 사다리 규칙 전체를 시험할 수 있습니다. 실제로 `tests/test_engine.py` 는 DB 없이 몇 초 만에 끝납니다.
- **그래서 설명할 수 있습니다.** 학생이 "왜 갑자기 쉬운 문제가 나와요?"라고 물으면 "같은 난이도에서 두 번 연속 틀려서 한 단계 내려갔어"라고 답할 수 있습니다. 규칙이 코드 맨 위에 글로 적혀 있기 때문입니다.

## 4. 저장소 층: Supabase 와 이야기하는 유일한 곳

풀이 기록 저장은 `store.py` 의 `Store` 가 맡습니다.

```python
"""Supabase 에 풀이 기록을 저장하고, 대시보드용 숫자를 계산합니다.

- Store      : Supabase REST 를 부르는 얇은 층 (service_role 키는 서버에서만 사용)
- 아래 순수 함수들 : 네트워크 없이 시험할 수 있는 집계 (달력·연속일·반복 오답·학급 현황)
"""
...
PAGE = 1000                                     # Supabase 는 한 번에 최대 1000행
...
class Store:
    def __init__(self, cfg: auth.Config, http=auth.http_json):
        self.cfg, self.http = cfg, http
        self._warned = False
    ...
    def get_all(self, path: str) -> list:
        """1000행씩 끊어 끝까지 가져온다. path 에 order 를 꼭 넣을 것(페이지가 섞이지 않게)."""
        out, offset = [], 0
        sep = "&" if "?" in path else "?"
        while True:
            chunk = self.get(f"{path}{sep}limit={PAGE}&offset={offset}")
            out.extend(chunk)
            if len(chunk) < PAGE:
                return out
            offset += PAGE
    ...
    def log_answer(self, uid: str, session_key: str, unit_id: str, qid: str, phase: str,
                   level: str, correct: bool, done: bool) -> bool:
        """한 번 제출 = 한 줄. 실패해도 풀이는 계속되게 False 만 돌려준다."""
        ok = self.send("POST", "answer_log", {
            "student_id": uid, "session_key": session_key, "unit_id": unit_id, "qid": qid,
            "phase": phase, "level": level, "correct": bool(correct), "done": bool(done)})
        if not ok and not self._warned:
            self._warned = True
            print("[기록 실패] answer_log 저장에 실패했어요. db/004_records.sql 을 실행했는지 확인하세요.")
        return ok
```

**핵심 설명**

- **얇은 층과 순수 함수를 나눴습니다.** `Store` 는 요청을 보내고 받기만 합니다. "이 학생이 며칠 연속 풀었나" 같은 계산은 아래쪽 순수 함수가 합니다. 계산 함수는 네트워크 없이 테스트할 수 있습니다.
- **`get_all` 은 1000행 제한에 대비합니다.** Supabase 는 한 번에 최대 1000행만 돌려줍니다. 학생 30명이 하루 5문제씩 풀면 일주일 만에 1000줄을 넘습니다. 한 번만 받으면 대시보드 숫자가 어느 날부터 멈춘 것처럼 보이게 됩니다. 그래서 처음부터 1000행씩 끝까지 이어 받게 했습니다. "order 를 꼭 넣을 것"이라는 주석은, 순서를 정하지 않으면 페이지끼리 행이 겹치거나 빠질 수 있기 때문입니다.
- **기록 실패가 풀이를 멈추지 않습니다.** 저장에 실패해도 `False` 만 돌려주고 학생은 계속 풉니다. 수업 중에 DB 가 잠깐 느려졌다고 학생 화면이 멈추면 안 되기 때문입니다. 대신 로그에 `[기록 실패]` 를 한 번만 남겨, 교사가 Space 의 Logs 에서 찾을 수 있게 했습니다. 같은 경고가 수천 줄 쌓이지 않도록 `_warned` 로 한 번만 출력합니다.
- 경고 문장에 **무엇을 확인하라는지**(`db/004_records.sql` 실행 여부)까지 적었습니다. 가장 흔한 원인이 표를 만들지 않은 것이기 때문입니다.

## 5. 답 하나를 제출하면: 네 층을 지나는 길

학생이 답을 입력하고 [제출]을 누르면 `main.py` 의 제출 처리 함수가 이렇게 움직입니다.

```python
    res = t.submit(c["st"], resp)
    t.log_answer(c["st"], res, who=c.get("name", "teacher"))
    if STORE is not None and c.get("role") == "student" and c.get("uid"):     # 교사·관리자의 시험 풀이는 통계에 넣지 않음
        e = c["st"]["session"].log[-1]
        STORE.log_answer(c["uid"], c["st"].get("sid", ""), c["st"]["session"].unit_id, e["qid"], e["phase"],
                         e["level"], e["correct"], res["done"])
    spic = load_stack(res["reveal"].get("solution_figure_paths"))
```

```
브라우저 ─(웹소켓)─▶ Guard: 로그인 쿠키 확인                        [서버]
          ▶ main.py 제출 처리 → Tutor.submit                       [화면]
              ▶ engine: grade() 채점, 사다리 갱신, 다음 문제 고르기 [엔진]
          ◀ 결과 + reveal(정답·해설)
          ▶ Store.log_answer → Supabase answer_log 한 줄         [저장소]
          ▶ images.load_stack → 해설 그림                         [저장소]
브라우저 ◀ 결과 화면
```

**핵심 설명**

- **교사·관리자의 풀이는 기록하지 않습니다.** `c.get("role") == "student"` 조건입니다. 교사가 문항을 검수하며 푼 기록이 학급 통계에 섞이면 정답률이 왜곡됩니다.
- **정답과 해설은 채점 뒤에야 나갑니다.** `res["reveal"]` 은 `submit` 이 채점을 끝낸 뒤에만 만들어집니다(01-1 의 6번 규칙).
- 층마다 할 일이 정해져 있으므로, 문제가 생겼을 때 **어느 층을 볼지** 바로 압니다. 채점이 이상하면 엔진, 기록이 안 남으면 저장소, 로그인이 풀리면 서버입니다.

## 직접 해 보기

엔진이 정말 바깥 세계 없이 동작하는지 확인해 봅니다. 저장소 폴더에서 파이썬을 켜고 다음을 입력합니다.

```powershell
cd D:\math20261127
python -c "from app.engine import grade; print(grade({'qtype':'short_answer','answer':'\\frac{1}{2}'}, '0.5'))"
```

`True` 가 나오면 성공입니다. 키도 인터넷도 없이, 분수 정답과 소수 답을 같은 값으로 판정했습니다. 엔진 테스트도 같은 방식으로 돌아갑니다.

```powershell
python -m unittest tests.test_engine -v
```
