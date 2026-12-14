10-1 의 함수들을 실제 주소에 연결하고, 로그인하지 않은 사람이 `/app` 이나 `/admin` 에 들어오지 못하게 막는 곳이 `app/server.py` 입니다. 이 쪽은 로그인 주소들, 문지기(`Guard`), 그리고 앱 전체를 조립하는 `create_app` 을 봅니다.

## 이 장에서 배울 것

- `/login`, `/auth/callback`, `/logout` 라우트
- `Guard` 가 `/app`, `/me`, `/teacher`, `/admin` 을 막는 방식
- 역할(학생/교사/관리자)별 화면 권한
- 로그인이 실패할 때 서버 로그 읽기

## 1. 실행과 주소 구조

```python
"""로그인이 붙은 서버: Gradio 화면 앞에 로그인 문을 세웁니다.

실행 (저장소 루트에서):   python -m app.server
필요한 환경변수 (PowerShell 에서 $env:이름="값" 으로 설정. 채팅·코드·GitHub 에 적지 마세요):
    SUPABASE_URL             https://<프로젝트ID>.supabase.co
    SUPABASE_SERVICE_KEY     서버 비밀 키 (sb_secret_...)  -- DB 조회용, 브라우저로 나가지 않음
    SUPABASE_PUBLISHABLE_KEY 공개용 키 (sb_publishable_...) -- 로그인 API 호출용 (없으면 위 키로 대체)
    APP_SECRET               쿠키 서명용 임의 문자열 (24자 이상). 바꾸면 모두 다시 로그인해야 함
    BASE_URL                 이 앱의 주소 (기본 http://localhost:7860)
선택: PORT(기본 7860), HOST(기본 127.0.0.1), STUDENT_POOL=draft (학생에게도 검수 전 문제를 보여 줌)

주소 구조
    /login        로그인 안내 화면     /login/start  구글 로그인 시작     /auth/callback  로그인 복귀 지점
    /logout       로그아웃            /app          문제 풀이 화면 (로그인한 사람만)
"""
```

`python -m app.server` 로 켜면 로그인이 붙은 앱이, `python app/main.py` 로 켜면 로그인 없는 개발용 풀이 화면만 뜹니다(11장).

## 2. 로그인 주소들: build_routes

```python
    async def login_start(request: Request):
        if wrong_host(request):
            return wrong_host(request)
        verifier, challenge = auth.make_pkce()
        resp = RedirectResponse(auth.authorize_url(cfg, challenge), status_code=303)
        resp.set_cookie(auth.PKCE_COOKIE, auth.sign({"v": verifier}, cfg.secret, auth.PKCE_TTL),
                        max_age=auth.PKCE_TTL, httponly=True, samesite="lax", secure=cfg.secure_cookie, path="/")
        return resp
```

PKCE 열쇠(`verifier`)는 서버 메모리가 아니라 **서명 쿠키 `mt_pkce`** 에 10분간 맡깁니다. 서버가 여러 대이거나 중간에 다시 시작되어도, 돌아온 브라우저가 열쇠를 들고 오므로 로그인이 이어집니다.

```python
    async def callback(request: Request):
        q = request.query_params
        if q.get("error") or q.get("error_description"):
            # 명단에 없으면 Supabase 가 가입 단계에서 거절하고 '가입 중 오류'로 알려 준다
            return fail("허용 명단에 없는 계정이거나 로그인이 취소됐어요. 선생님께 등록을 요청해 주세요.",
                        "provider_error:" + str(q.get("error_code") or q.get("error") or ""), request)
        code = q.get("code")
        pk = auth.verify(request.cookies.get(auth.PKCE_COOKIE), cfg.secret)
        if not code or not pk or not pk.get("v"):
            why = ("code_missing" if not code else
                   "pkce_cookie_missing" if not request.cookies.get(auth.PKCE_COOKIE) else "pkce_cookie_invalid_or_expired")
            return fail("로그인 시간이 지났거나 잘못된 접근이에요. 처음부터 다시 시도해 주세요.", why, request)
        try:
            user = auth.login_user(cfg, code, pk["v"], http)
        except auth.AuthError as e:
            return fail(e.reason, e.code, request)
        resp = RedirectResponse("/app", status_code=303)
        resp.set_cookie(auth.SESSION_COOKIE, auth.sign(user, cfg.secret, auth.SESSION_TTL),
                        max_age=auth.SESSION_TTL, httponly=True, samesite="lax", secure=cfg.secure_cookie, path="/")
        resp.delete_cookie(auth.PKCE_COOKIE, path="/")
        return resp
```

- 명단에 없는 계정이 **처음** 로그인하면, DB 트리거(10-3)가 가입을 거절하고 Supabase 가 `error` 를 붙여 돌려보냅니다. 첫 `if` 가 그 경우입니다.
- 성공하면 세션 쿠키를 주고, 다 쓴 PKCE 쿠키는 지웁니다.

### 실패 로그: 학생에게는 짧게, 서버에는 이유를

```python
    def fail(reason: str, why: str = "", request: Request | None = None):
        # 서버 창에만 남기는 진단 줄 (이메일·키는 적지 않음)
        host = request.headers.get("host") if request is not None else ""
        print(f"[로그인 거절] 사유={why or 'unknown'} 접속주소={host}", flush=True)
        ...
```

학생 화면에는 "허용 명단에 없는 계정이에요" 같은 한 문장만, 서버 로그(HF Logs)에는 `[로그인 거절] 사유=not_allowed 접속주소=…` 처럼 원인을 남깁니다. 로그에는 **이메일과 키를 적지 않습니다.**

| 로그의 사유 | 뜻 | 할 일 |
|---|---|---|
| `provider_error:…` | 처음 가입에서 명단 트리거가 거절, 또는 로그인 취소 | 명단에 그 이메일이 있고 활성인지(10-3) |
| `not_allowed` | 가입은 되어 있지만 지금 명단에 없거나 비활성 | 명단 확인 |
| `pkce_cookie_missing` | 시작한 주소와 돌아온 주소가 달라 쿠키가 없음 | `BASE_URL` 과 Supabase 의 Redirect URL 이 같은지 |
| `pkce_cookie_invalid_or_expired` | 10분이 지났거나 `APP_SECRET` 이 바뀜 | 처음부터 다시 |
| `exchange_failed` | Supabase 가 code 를 받아 주지 않음 | Supabase 키·구글 설정(12장) |
| `db_error` | 명단·프로필 조회 실패 | `SUPABASE_SERVICE_KEY`, 003 SQL 실행 여부 |

### localhost 와 127.0.0.1 은 다른 주소

```python
    def wrong_host(request: Request):
        """내 PC 에서 localhost 대신 127.0.0.1 로(또는 반대로) 접속하면 쿠키가 갈라져 로그인이 깨진다 -> 정식 주소로 돌려보냄.
        배포(https 도메인) 환경에서는 프록시 때문에 Host 가 달라 보일 수 있으므로 이 처리를 하지 않는다."""
        h = (request.headers.get("host") or "").split(":")[0]
        if base_name in LOCAL and h in LOCAL and h != base_name:
            return RedirectResponse(cfg.base_url + request.url.path, status_code=303)
        return None
```

내 PC 에서 로그인을 시험할 때 생기기 쉬운 문제입니다. `http://127.0.0.1:7860` 으로 들어가 로그인을 시작하면 PKCE 쿠키는 `127.0.0.1` 에 저장되는데, Supabase 는 `BASE_URL` 인 `http://localhost:7860/auth/callback` 으로 돌려보냅니다. 브라우저는 두 주소를 다른 사이트로 보므로 쿠키가 없고, 로그 사유는 `pkce_cookie_missing` 이 됩니다. 그래서 내 PC 에서는 `BASE_URL` 과 다른 쪽으로 들어오면 정식 주소로 먼저 돌려보냅니다. 배포 환경에서는 프록시 때문에 Host 가 달라 보일 수 있어 이 처리를 하지 않습니다(테스트 `test_no_host_redirect_on_deployed_domain`).

### 허깅페이스 액자 벗어나기

```python
        # 허깅페이스 화면(액자) 안에서 열렸을 때 구글이 로그인을 막으므로, 눌렀을 때 액자를 벗어나 전체 창으로 이동한다.
        return page('<h1>\U0001F9EE 수학 AI 튜터</h1><p>안녕! 학교에서 등록한<br><b>구글 계정</b>으로 들어와.</p>'
                    '<a class="btn" target="_top" href="/login/start">Google로 로그인</a>'
                    ...
```

HF Space 페이지(`huggingface.co/spaces/…`)는 앱을 액자(iframe) 안에 보여 줍니다. 구글은 보안상 액자 안의 로그인 화면을 막으므로, 버튼에 `target="_top"` 을 붙여 전체 창으로 나가게 했습니다. 그래도 안 되는 학생을 위해 앱의 직접 주소(`…hf.space`)를 화면에 적어 둡니다.

## 3. 문지기: Guard

```python
class Guard:
    """/app 아래는 로그인한 사람만. 아니면 /login 으로 돌려보낸다. (순수 ASGI 라서 Gradio 의 실시간 통신을 방해하지 않음)"""

    PROTECTED = ("/app", "/me", "/teacher", "/admin")        # 로그인 필요한 곳 (각 화면의 역할 확인은 화면이 따로 함)

    def __init__(self, app, secret: str, protect=None):
        if protect is None:
            protect = self.PROTECTED
        self.app, self.secret = app, secret
        self.protect = (protect,) if isinstance(protect, str) else tuple(protect)

    def guarded(self, path: str) -> bool:
        return any(path == p or path.startswith(p + "/") for p in self.protect)

    async def __call__(self, scope, receive, send):
        if scope["type"] in ("http", "websocket") and self.guarded(scope["path"]):
            if not auth.user_from_cookies(Request(scope).cookies, self.secret):
                if scope["type"] == "http":
                    await RedirectResponse("/login", status_code=303)(scope, receive, send)
                else:
                    await send({"type": "websocket.close", "code": 1008})
                return
        await self.app(scope, receive, send)
```

- **모든 요청이 Guard 를 지납니다.** 보호 경로인데 유효한 세션 쿠키가 없으면 `/login` 으로 돌려보냅니다.
- `path.startswith(p + "/")` 처럼 `/` 를 붙여 비교합니다. 그냥 `startswith("/app")` 이면 `/apple` 같은 주소도 보호 경로로 잡힙니다.
- Gradio 는 화면을 그린 뒤 **실시간 통신(웹소켓 등)** 으로 버튼 이벤트를 주고받습니다. Guard 는 Starlette 의 일반 미들웨어가 아니라 **순수 ASGI** 로 만들어 http 와 websocket 을 모두 직접 다룹니다. 로그인 없는 웹소켓 연결은 정책 위반 코드(1008)로 닫습니다.
- Guard 는 "로그인했는가" 만 봅니다. "이 화면을 볼 역할인가" 는 각 화면 함수가 확인합니다(09-4). 한곳에서 모든 역할 규칙을 관리하면 화면이 늘 때마다 Guard 를 고쳐야 하기 때문입니다.

### 역할별 권한 한눈에

| 주소 | 학생 | 교사 | 관리자 | 확인하는 곳 |
|---|---|---|---|---|
| `/app` | ○ (공개 문항) | ○ (검수 전 포함) | ○ (검수 전 포함) | Guard + `main.T()` |
| `/me`, `/me/stuck` | ○ 자기 것 | ○ 자기 것 | ○ 자기 것 | Guard + 화면 |
| `/teacher` | × | ○ 담임 학급 | ○ 모든 학급 | Guard + 화면 |
| `/admin/…` | × | × | ○ | Guard + 화면 |
| `/login`, `/logout`, `/healthz` | 누구나 | 누구나 | 누구나 | — |

`/healthz` 는 `ok` 만 돌려주는 주소입니다. 서버가 살아 있는지 확인하는 데 씁니다.

## 4. 앱 조립: create_app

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
    ...
    app = FastAPI()
    ...
        for path, fn in build_routes(cfg):
            app.add_route(path, fn, methods=["GET"])
    from app import dashboards
    for path, fn, methods in dashboards.routes(cfg, store=ui.STORE if demo.enabled() else None,
                                               on_mentor_change=ui.clear_mentor_cache,
                                               question_pool=ui.TUTORS["student"].pool):
        app.add_route(path, fn, methods=methods)
    app.add_middleware(Guard, secret=cfg.secret)
    ...
    return gr.mount_gradio_app(app, ui.demo, path="/app", **extra)
```

순서가 중요합니다.

1. **환경 변수부터 확인.** 빠진 것이 있으면 이름을 알려 주고 바로 멈춥니다. 반쯤 켜진 앱이 엉뚱한 오류를 내는 것보다 낫습니다.
2. `TUTOR_AUTH=on` 을 정한 **다음에** `app.main` 을 import 합니다. `main.py` 는 import 될 때 화면을 만들며 이 값을 읽기 때문입니다(로그인 모드에서는 인사 화면 대신 로그인 확인).
3. 숨긴 문항 적용 → 로그인 주소 → 대시보드 → Guard → (설정되어 있으면) 학교 와이파이 제한(13-4) → `/app` 에 Gradio.

체험 모드(`demo.enabled()`)는 같은 조립 과정에서 Supabase·구글 대신 가상 학교를 씁니다(2권 02-5). 로그인 주소만 체험용으로 바뀌고 Guard·대시보드는 같은 코드라서, 체험 모드에서 확인한 화면이 실제와 같습니다.

```python
    uvicorn.run(create_app(), host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", "7860")),
                proxy_headers=True, forwarded_allow_ips="*")      # 허깅페이스 같은 프록시 뒤에서 https 주소를 올바르게 인식
```

HF Space 는 앱 앞에 프록시를 둡니다. `proxy_headers=True` 가 있어야 앱이 자기 주소를 `https://` 로 알아봅니다.

## 5. 테스트

`tests/test_auth.py` 는 가짜 Supabase(`fake_http_factory`)로 로그인 전체를 돌려 봅니다.

```powershell
python -m unittest tests.test_auth
```

```
Ran 18 tests in 0.018s

OK
```

| 테스트 | 확인하는 것 |
|---|---|
| `test_happy_path_and_guard` | 로그인 성공 → 쿠키 → `/app` 통과, 쿠키 없으면 `/login` 으로 |
| `test_not_in_roster_denied`, `test_missing_profile_denied` | 명단 없음·프로필 없음은 403 과 한국어 안내 |
| `test_bad_code_error_param_and_missing_cookie` | `error` 붙은 복귀, PKCE 쿠키 없음 |
| `test_wrong_host_redirected_to_canonical` | `127.0.0.1` → `localhost` 로 돌려보냄 |
| `test_login_page_breaks_out_of_iframe_and_shows_direct_address` | `target="_top"` 과 직접 주소 |
| `test_roundtrip_and_tamper`, `test_expired_and_garbage` | 쿠키 서명·만료(10-1) |

## 핵심 설명

- **문지기는 하나, 권한 확인은 화면마다.** Guard 는 로그인 여부만, 역할은 각 화면이 봅니다.
- **실패는 두 말투로.** 학생에게는 할 일을 한 문장으로, 서버 로그에는 원인 코드를 남기되 이메일·키는 빼고 남깁니다.
- **환경에서 생기는 문제를 코드로.** localhost/127.0.0.1 쿠키 문제, HF 액자 안 구글 로그인 차단(11-29 커밋 `f829f5a`), 프록시 뒤 https 인식을 코드와 테스트로 막아 두었습니다.

## 직접 해 보기

1. 체험 모드로 서버를 켜고(2권 02-1), 로그인하지 않은 새 시크릿 창에서 `/admin` 을 열어 `/login` 으로 돌아가는지 확인해 보세요.
2. 학생 계정으로 로그인한 뒤 주소창에 `/admin` 을 치면 어떤 화면이 나오는지 확인하고, 그 화면을 만든 함수를 `app/dashboards.py` 에서 찾아보세요.
3. HF Logs 에 `[로그인 거절] 사유=pkce_cookie_missing` 이 찍혔습니다. 2절의 표를 보고 확인할 것 두 가지를 적어 보세요.

## 2권에서 더 보기

- 2권 08-4 내 PC 에서 로그인 시험
- 2권 10-2 문제 해결 표: 로그인
