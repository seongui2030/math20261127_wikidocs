코드를 보기 전에, 다 만든 앱이 어떻게 움직이는지부터 살펴봅니다. 이 쪽에서 보는 코드는 짧은 일부입니다. 자세한 설명은 뒤 장에서 다시 합니다. 지금은 "어느 파일이 무슨 일을 하는가"만 알면 충분합니다.

## 이 장에서 배울 것

- 카드형 풀이 흐름: 영역 → 단원 → 난이도 → 풀이 → 결과
- 결정형 채점(LLM 미사용)과 학습 사다리
- 학생·교사·관리자 화면이 하는 일
- 한 서버 안에 로그인·대시보드·풀이 화면을 묶는 방법

## 학생 화면: 카드 다섯 장

학생은 버튼처럼 생긴 카드를 차례로 누릅니다. 휴대폰 화면에서 손가락으로 누르기 쉽게 카드를 크게 만들었습니다.

| 순서 | 화면 | 예 |
|---|---|---|
| ① | 영역 카드 | 🌱 초등학교 3학년, 📘 중학교 1학년, … |
| ② | 단원 카드 | 정수와 유리수 · 문항 120 |
| ③ | 난이도 카드 | 하 40 · 중 50 · 상 30 (문항이 없는 난이도는 숨김) |
| ④ | 풀이 | 문제, 객관식 보기 또는 답 입력칸, 수식 기호 입력판 |
| ⑤ | 결과 | 맞힌 수, 다시 풀 문제, 오늘의 띠 |

카드 대신 "중1 일차방정식 쉬운 거"처럼 말로 시작할 수도 있습니다. 이 자연어 시작도 외부 AI 를 부르지 않습니다. 단원 이름·문항 단어와 얼마나 겹치는지를 세는 규칙(`app/intent.py`)으로 처리합니다.

## 학습 사다리: 엔진의 규칙

어떤 문제를 낼지는 `app/engine.py` 가 정합니다. 파일 맨 위 설명에 규칙 여섯 개가 모두 적혀 있습니다.

```python
"""학습 엔진: 문항 선택(하→중→상 사다리, 오답 재도전)과 채점.

이 모듈은 DB·네트워크·LLM 을 전혀 쓰지 않는 '결정형' 규칙입니다. 같은 입력이면 항상 같은 결과가 나오고,
정답 판정은 문항의 정답표(answer, accepted_answers)와의 비교로만 이루어집니다. (LLM 은 판정에 관여하지 않음)
...
  2. 사다리: 맞히면 한 단계 위 난이도로, 틀리면 같은 난이도에 머문다. 같은 난이도에서 2번 연속 틀리면 한 단계 내려간다.
  3. 얇은 칸: 단원 전체 문항이 min_pool(기본 10)개 미만이면 열리지 않는다(오류 신고로 숨긴 문항도 합계에는 셈).
     단원 전체가 min_pool 개 이상이면 문항이 1개 이상 있는 난이도는 모두 선택·출제할 수 있고,
     진행 중 그 난이도 문항이 떨어지면 가장 가까운 난이도로 이어진다. (문항이 없는 난이도는 thin:<난이도> 로 표시)
  4. 오답 재도전: 처음 틀린 문제는 다른 문제를 retry_gap(기본 2)개 푼 뒤 다시 낸다. 다시 맞히면 해결,
     max_retry_attempts(기본 2)번 다 틀리면 '반복 오답(stuck)'으로 교사에게 표시하고 더 내지 않는다.
  5. 종료: 오늘 푼 문제가 min_problems(기본 3)개 이상이고 남은 재도전이 없으면 끝. max_problems(기본 8)개면 무조건 끝.
  6. 학생에게는 public_view() 만 보낸다. 정답·해설은 채점이 끝난 뒤 reveal() 로만 내보낸다.
"""
```

규칙에 나오는 숫자는 한곳에 모아 두었습니다.

```python
@dataclass(frozen=True)
class Rules:
    min_problems: int = 3
    max_problems: int = 8
    min_pool: int = 10
    retry_gap: int = 2
    max_retry_attempts: int = 2
    down_after_wrongs: int = 2
```

**핵심 설명**

- **설명을 코드 맨 위에 둡니다.** 규칙이 바뀌면 이 설명부터 고칩니다. 3번 규칙 괄호 안의 "숨긴 문항도 합계에는 셈"은 운영 중 실제 사고를 겪고 덧붙인 문장입니다(15-2).
- **숫자를 `Rules` 한곳에 모읍니다.** "하루 최대 문항을 10개로 늘리자" 같은 요청이 오면 `max_problems` 하나만 바꾸면 됩니다. 코드 곳곳에 `8` 이 흩어져 있으면 하나를 빠뜨리기 쉽습니다.
- **`frozen=True`** 는 실행 중에 규칙 값이 바뀌지 않게 막습니다. 여러 학생이 동시에 접속하는 서버에서 한 학생의 세션이 규칙을 바꾸면 다른 학생에게까지 영향이 갑니다.
- **6번 규칙은 보안 규칙입니다.** 문제를 보낼 때 정답이 함께 브라우저로 가면, 학생이 개발자 도구로 정답을 볼 수 있습니다. 그래서 문제용(`public_view`)과 채점 뒤 공개용(`reveal`)을 나눴습니다.

## 결정형 채점

채점 함수 `grade` 는 문항과 학생 답을 받아 참·거짓을 돌려줍니다.

```python
def grade(q: dict, response: Any) -> bool:
    """정답이면 True. 객관식은 번호 집합 비교(복수 정답 포함).
    단답형: (1) 학생 입력을 LaTeX 로 바꾸고(to_latex) (2) 표준형 글자 비교 (3) 분수·소수 수치 비교
            (4) 근호·π·문자식은 sympy 로 값(식)이 같은지 정확히 비교 (예: 2\\sqrt{3} = \\sqrt{12}). LLM 은 쓰지 않음."""
    if q.get("qtype") == "multiple_choice":
        want = {int(x) for x in str(q.get("answer", "")).split(",") if x.strip().isdigit()}
        got = parse_choice_set(response)
        return bool(want) and got is not None and got == want
    r = normalize_answer(to_latex(response))
    if not r:
        return False
    rf = _as_fraction(r) or _as_fraction(_unitless(r))
    for cand in [q.get("answer", "")] + list(q.get("accepted_answers") or []):
        c = normalize_answer(to_latex(cand))
        if not c:
            continue
        if r == c or _unitless(r) == _unitless(c):
            return True
        cf = _as_fraction(c)
        if rf is not None and cf is not None and rf == cf:
            return True
        if _sym_equal(r, c):
            return True
    return False
```

**핵심 설명**

- **객관식은 집합으로 비교합니다.** 정답이 "1,5"인 문항에 학생이 "5 1"이나 "①⑤"로 답해도 같은 집합 {1, 5} 가 되어 정답입니다.
- **주관식은 쉬운 비교부터 차례로 합니다.** 글자 비교 → 분수·소수 값 비교 → sympy 식 비교 순서입니다. 앞 단계에서 정답이 나오면 바로 끝나므로 대부분 빠르게 끝나고, 무거운 sympy 는 필요할 때만 씁니다.
- `0.5` 와 `\frac{1}{2}` 는 ③에서 같은 값으로 판정됩니다. `2\sqrt{3}` 과 `\sqrt{12}` 는 ④에서 같은 식으로 판정됩니다.
- 정답을 여러 형태로 인정해야 하면 문항의 `accepted_answers` 에 추가합니다. 채점 코드를 고치지 않고 데이터로 해결하는 방식입니다.
- 이 함수 안에는 네트워크 호출이 하나도 없습니다. 그래서 테스트에서 `grade({"answer": "3"}, "x=3")` 처럼 바로 확인할 수 있습니다(8장, 11장).

## 학생에게 보일 문항 고르기

데이터베이스에는 아직 검수하지 않은 문항도 들어 있습니다. 학생에게 무엇을 보여 줄지는 `app/data_source.py` 의 함수 하나가 정합니다.

```python
def _visible(row: dict, mode: str) -> bool:
    status = row.get("status", "draft")
    if mode == "teacher":
        return status in ("draft", "published")
    return status == "published" and row.get("rights_status") == "cleared"
```

**핵심 설명**

- 문항에는 상태(`status`)가 있습니다. `draft`(초안), `published`(공개), `retired`(퇴역)입니다.
- **교사 화면**은 초안까지 보여 줍니다. 교사가 직접 풀어 보며 검수하기 위해서입니다.
- **학생 화면**은 공개 상태이면서 이용 권리 확인(`rights_status = cleared`)까지 끝난 문항만 보여 줍니다. EBSi 문항처럼 이용 조건을 아직 확인하지 않은 자료가 학생에게 나가지 않게 하는 이중 잠금입니다.
- 실제 운영에서는 Space 변수 `STUDENT_POOL` 로 학생에게 초안까지 보여 줄지 정할 수 있습니다(12-4).

## 교사·관리자 화면

| 주소 | 누가 | 무엇을 |
|---|---|---|
| `/app` | 모두 | 풀이 화면 (Gradio) |
| `/me` | 학생 | 달력, 연속 목표, 태권도 띠, 반복 오답 다시 풀기, 멘토 신청 |
| `/teacher` | 교사 | 학급 현황, 미접속·반복 오답 학생, 상담 메모, 단원별 멘토 연결 |
| `/admin` | 관리자 | 전체 통계, 명단 관리, 오류 신고 처리, 학년도 전환 |

## 한 서버에 모두 묶기: create_app

로그인 화면, 대시보드, Gradio 풀이 화면은 모두 **한 서버, 한 주소**에서 돌아갑니다. 그 조립을 `app/server.py` 의 `create_app` 이 합니다.

```python
def create_app():
    from app import demo
    if demo.enabled():                                  # 체험 모드: Supabase·구글 없이 가상 학교로 (app/demo.py)
        cfg = demo.setup()
    else:
        cfg = auth.Config.from_env()
        missing = cfg.problems()
        if missing:
            sys.exit("[중단] 환경변수가 필요합니다: " + ", ".join(missing))
    os.environ["TUTOR_AUTH"] = "on"                      # 화면(main.py)이 로그인 모드로 만들어지게 함
    os.environ["APP_SECRET"] = cfg.secret
    from fastapi import FastAPI
    import gradio as gr
    from app import main as ui

    n_hidden = ui.load_hidden()                         # 오류 신고로 숨긴 문항(db/008)을 학생 출제에서 뺀다
    if n_hidden:
        print(f"[오류 신고] 숨긴 문항 {n_hidden}개를 학생 출제에서 뺐어요.")
    app = FastAPI()
    if demo.enabled():
        for path, fn, methods in demo.routes(cfg, demo.db()):
            app.add_route(path, fn, methods=methods)
    else:
        for path, fn in build_routes(cfg):
            app.add_route(path, fn, methods=["GET"])
    from app import dashboards
    for path, fn, methods in dashboards.routes(cfg, store=ui.STORE if demo.enabled() else None,
                                               on_mentor_change=ui.clear_mentor_cache,
                                               question_pool=ui.TUTORS["student"].pool):
        app.add_route(path, fn, methods=methods)
    app.add_middleware(Guard, secret=cfg.secret)
    from app import network                              # 학교 와이파이에서만 (ALLOWED_NETWORKS 가 있을 때만 켜짐)
    nets, bad, hops = network.settings_from_env()
    if nets or bad:
        from app.store import Store
        grant_store = ui.STORE if demo.enabled() else Store(cfg)
        app.add_middleware(network.NetworkGuard, secret=cfg.secret, nets=nets, bad=bad, hops=hops,
                           grant_lookup=grant_store.remote_until)
        print(f"[접속 제한] 켜짐: 학교 주소 {len(nets)}개, 프록시 {hops}단" + (f", 읽지 못한 값 {len(bad)}개(학생·교사 막힘)" if bad else ""))
    extra = {k: v for k, v in ui.LAUNCH_CSS.items() if k in inspect.signature(gr.mount_gradio_app).parameters}
    return gr.mount_gradio_app(app, ui.demo, path="/app", **extra)
```

**핵심 설명**

조립 순서를 따라가면 앱 전체 구조가 보입니다.

1. **설정 검사가 맨 먼저입니다.** 환경변수가 빠졌으면 서버를 띄우지 않고 무엇이 빠졌는지 알려 주며 멈춥니다. 반쯤 동작하는 서버보다 바로 멈추는 서버가 문제를 찾기 쉽습니다(01-3). 다만 `DEMO=on` 인 체험 모드에서는 이 검사 대신 `demo.setup()` 이 가상 학교 설정을 만듭니다. 체험 모드는 교사 연수용으로 나중에 더한 기능이라, `if demo.enabled():` 로 갈라지는 곳만 보면 운영 흐름은 그대로입니다(11장, 2권 02장).
2. **숨긴 문항을 먼저 불러옵니다.** 학생이 오류를 신고한 문항은 자동으로 출제에서 빠집니다(13-1).
3. **로그인 경로**(`/login`, `/auth/callback`, `/logout`)를 등록하고, 이어서 **대시보드 경로**(`/me`, `/teacher`, `/admin`)를 등록합니다.
4. **`Guard`** 는 문지기입니다. 로그인하지 않은 사람이 보호 경로에 들어오면 `/login` 으로 돌려보냅니다(10-2). 체험 모드의 로그인 경로는 `demo.routes` 가 대신 등록합니다.
5. **`NetworkGuard`** 는 두 번째 문지기입니다. 환경변수 `ALLOWED_NETWORKS` 에 학교 공인 IP 가 있을 때만 붙어서, 학교 와이파이 밖에서 들어온 학생·교사를 막습니다. 값이 없으면 이 블록 전체를 건너뛰므로 처음 따라 하는 단계에서는 신경 쓰지 않아도 됩니다(13-4).
6. 마지막으로 Gradio 풀이 화면을 **`/app` 아래에 붙입니다**(`mount_gradio_app`).
7. `extra` 줄은 Gradio 버전에 따라 `mount_gradio_app` 이 받는 인자가 다른 것에 대비한 코드입니다. 함수가 실제로 받는 인자만 골라 넘깁니다.

`from app import main as ui` 가 함수 안에 있는 것도 이유가 있습니다. `main.py` 는 불러오는 순간 문항을 읽고 화면을 만듭니다. 그래서 바로 위 줄에서 `TUTOR_AUTH=on` 을 정한 **다음에** 불러와야 로그인 모드 화면이 만들어집니다.

## 직접 해 보기

아직 개발 환경이 없다면 01-2 와 01-4 를 먼저 끝내고 돌아오세요. 저장소를 받았다면 키 없이도 풀이 화면을 띄울 수 있습니다.

```powershell
cd D:\math20261127
python -m app.main
```

화면에 나온 주소(보통 `http://127.0.0.1:7860`)를 브라우저로 엽니다. 이 방식은 로그인 없이 내 PC 의 적재 파일로 문제를 냅니다. 자세한 실행 방법은 11장에서 다룹니다.
