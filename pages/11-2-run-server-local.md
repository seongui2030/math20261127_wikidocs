11-1 의 `python -m app.main` 은 로그인 없이 풀이 화면만 띄웁니다. 이 쪽은 세 번째 실행 방법인 **`python -m app.server` + 환경변수**입니다. 실제 구글 로그인, 실제 허용 명단, 실제 Supabase 를 쓰되 앱은 **내 PC** 에서 돌립니다. Hugging Face Space 에 올리기(12장) 전에 로그인·역할·대시보드가 제대로 되는지 확인하는 마지막 단계입니다.

로그인이 **어떻게** 동작하는지(PKCE, 서명 쿠키, 문지기 `Guard`)는 10-1·10-2 에서 코드로 봤습니다. 이 쪽은 그것을 내 PC 에서 **켜고, 확인하고, 막혔을 때 원인을 찾는** 절차입니다.

## 이 장에서 배울 것

- 환경변수를 **PowerShell 창에만** 두고 서버 켜기
- `BASE_URL` 과 Supabase **Redirect URL** 을 맞추기
- 주소별 응답으로 로그인 문이 제대로 섰는지 확인하기
- 서버 창의 `[로그인 거절] 사유=…` 로 원인 찾기
- `TUTOR_AUTH=on` 이 언제, 누구에 의해 켜지는지

## 다룰 소스코드

앱 저장소(`math20261127`) 기준 경로입니다.

- `app/server.py` 의 `create_app`, `__main__` — 환경변수 검사, `TUTOR_AUTH`, uvicorn 실행
- `app/auth.py` 의 `Config.from_env`, `problems` — 로컬 기본 `BASE_URL`, 빠진 값 알려 주기
- `app/main.py` 의 `AUTH_ON`, `STORE` — 로그인 실행에서만 풀이 기록을 Supabase 에 남김


## 0. 세 가지 실행 방법 중 어디에 있나

| | ① `app.main` (11-1) | ② 체험 모드 (2권 02장) | ③ `app.server` + 환경변수 (이 쪽) |
|---|---|---|---|
| 로그인 | 없음(이름만 입력) | 가짜 계정 고르기 | **실제 구글 로그인** |
| 명단·역할 | 없음(늘 교사 시험 모드) | 가상 학교 | **Supabase `allowed_users`·`profiles`** |
| 풀이 기록 | 남지 않음 | 가상 DB(메모리) | **Supabase `answer_log` 에 저장** |
| 필요한 것 | 문항 파일 | 문항 파일 | Supabase·구글 설정, 키 |

③ 은 운영과 **같은 Supabase** 를 씁니다. 그래서 학생 계정으로 문제를 풀면 그 기록이 실제로 저장되고 학급 통계에 들어갑니다(5절 주의).


## 1. 준비: 한 번만 해 두는 것

| 준비 | 어디서 | 이 책 |
|---|---|---|
| Supabase 프로젝트, 구글 로그인 연결 | Supabase · Google Cloud | 01-3 |
| Redirect URLs 에 `http://localhost:7860/auth/callback` | Supabase → Authentication → URL Configuration | 01-3 5번 |
| 표 만들기(`db/001`~) — 가입하면 `profiles` 행을 만드는 트리거 포함 | Supabase SQL Editor | 12-1 |
| 허용 명단에 **내 구글 계정** 넣기 | `scripts/08_import_roster.py` | 10-3 |

허용 명단에 내 계정이 없으면 로그인 단계에서 거절됩니다. 학생·교사·관리자 화면을 모두 보려면 역할이 다른 시험용 계정 세 개를 명단에 넣어 두면 편합니다.


## 2. 환경변수를 PowerShell 창에만 두기

### 2-1. 넣기

앱 저장소 폴더에서 가상환경을 켜고, 값 다섯 개를 넣습니다. 값은 비밀번호 관리자에서 복사해 붙여 넣습니다(01-3).

```powershell
cd D:\math20261127
.\.venv\Scripts\Activate.ps1
$env:SUPABASE_URL = "https://〈프로젝트〉.supabase.co"
$env:SUPABASE_PUBLISHABLE_KEY = "〈publishable 키〉"
$env:SUPABASE_SERVICE_KEY = "〈secret 키〉"
$env:APP_SECRET = "〈24자 이상 무작위 문자열〉"
$env:BASE_URL = "http://localhost:7860"
```

`$env:이름 = "값"` 은 **지금 이 PowerShell 창에서만** 살아 있습니다. 창을 닫으면 사라지고, 어떤 파일에도 남지 않습니다. 그래서:

- 키가 `.env` 파일이나 코드에 들어가 GitHub 에 올라갈 일이 없습니다.
- 대신 **창을 새로 열 때마다 다시 넣어야** 합니다. 이것이 이 방식의 대가입니다.
- VS Code 터미널도 창 하나하나가 따로입니다. 값을 넣은 그 터미널에서 서버를 켜야 합니다.

### 2-2. 값은 보이지 않게, 있는지만 확인

화면 녹화나 스크린숏에 키가 찍히지 않도록, **값 대신 있는지만** 확인합니다.

```powershell
foreach ($n in "SUPABASE_URL", "SUPABASE_PUBLISHABLE_KEY", "SUPABASE_SERVICE_KEY", "APP_SECRET", "BASE_URL") {
  "{0,-26} {1}" -f $n, $(if (Test-Path "env:$n") { "있음" } else { "없음" })
}
```

```text
SUPABASE_URL               있음
SUPABASE_PUBLISHABLE_KEY   있음
SUPABASE_SERVICE_KEY       있음
APP_SECRET                 있음
BASE_URL                   있음
```

`$env:SUPABASE_SERVICE_KEY` 처럼 값을 그대로 출력하는 명령은 쓰지 않습니다.

### 2-3. 코드는 이 값을 이렇게 읽습니다

`app/auth.py` 입니다.

```python
    @classmethod
    def from_env(cls) -> "Config":
        svc = os.environ.get("SUPABASE_SERVICE_KEY", "").strip()
        return cls(
            supabase_url=os.environ.get("SUPABASE_URL", "").strip().rstrip("/"),
            auth_key=os.environ.get("SUPABASE_PUBLISHABLE_KEY", "").strip() or svc,
            service_key=svc,
            secret=os.environ.get("APP_SECRET", "").strip(),
            base_url=os.environ.get("BASE_URL", "http://localhost:7860").strip().rstrip("/"),
        )

    def problems(self) -> list[str]:
        out = []
        if not self.supabase_url:
            out.append("SUPABASE_URL")
        if not self.service_key:
            out.append("SUPABASE_SERVICE_KEY")
        if len(self.secret) < 24:
            out.append("APP_SECRET (24자 이상의 임의 문자열)")
        return out
```

- 모든 값에 `.strip()`: 붙여 넣을 때 딸려 온 앞뒤 공백·줄바꿈을 지웁니다. 주소 끝의 `/` 도 `rstrip("/")` 로 지워, 뒤에 `/auth/v1/…` 를 붙일 때 `//` 가 생기지 않게 합니다.
- `BASE_URL` 을 주지 않으면 **`http://localhost:7860`** 입니다. 내 PC 시험이 기본값이라 로컬에서는 이 줄을 빼도 됩니다. Space 에서는 반드시 Space 주소를 넣습니다(12-4).
- `SUPABASE_PUBLISHABLE_KEY` 가 없으면 secret 키로 대신합니다. 동작은 하지만, 로그인용 호출에는 공개용 키를 쓰는 것이 원칙입니다.
- `problems()` 는 빠진 값의 **이름만** 모아 돌려줍니다. 값은 어디에도 출력하지 않습니다.


## 3. 서버 켜기

```powershell
python -m app.server
```

### 3-1. 값이 빠졌을 때

환경변수를 넣지 않은 새 창에서 켜면 바로 멈춥니다(집필 때 실행한 결과).

```text
[중단] 환경변수가 필요합니다: SUPABASE_URL, SUPABASE_SERVICE_KEY, APP_SECRET (24자 이상의 임의 문자열)
```

`create_app` 의 이 부분입니다.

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
```

반쯤 설정된 채로 켜져서 학생이 들어온 뒤에 이상하게 실패하는 것보다, **시작할 때 멈추고 무엇이 빠졌는지 알려 주는 편**이 낫습니다. 운영 Space 에서도 같은 메시지가 Logs 에 나옵니다(12-5).

### 3-2. `TUTOR_AUTH=on` 은 서버가 스스로 켭니다

위 코드의 `os.environ["TUTOR_AUTH"] = "on"` 은 사람이 넣는 값이 아니라 **서버가 켜는** 값입니다. `app/main.py` 는 불러오는 순간 이 값을 읽어 두 가지를 정합니다.

```python
AUTH_ON = os.environ.get("TUTOR_AUTH") == "on"
...
STORE = None
if AUTH_ON:                                              # 정식 실행에서만 Supabase 에 풀이 기록을 남김
    from app.store import Store  # noqa: E402
    from app import demo  # noqa: E402
    if demo.enabled():
        demo.refuse_on_production()                     # 운영 키가 있는 서버에서는 체험 모드 거부
    STORE = demo.store() if demo.enabled() else Store(auth.Config.from_env())   # 체험 모드는 가상 학교 DB(app/demo.py)
```

- 이름 입력 화면 대신 **로그인한 사람의 이름·역할**로 화면을 만듭니다.
- `STORE`(Supabase 연결)를 만들어 풀이 기록을 남깁니다. `app.main` 단독 실행(11-1)에서는 `STORE` 가 `None` 이라 아무것도 저장하지 않습니다.

그래서 순서가 중요합니다. `create_app` 은 `TUTOR_AUTH` 를 켠 **다음에** `from app import main as ui` 로 화면을 불러옵니다. 반대 순서였다면 `AUTH_ON` 이 `False` 로 굳어 로그인 모드가 되지 않았을 것입니다. 사람이 `$env:TUTOR_AUTH` 를 따로 넣을 필요는 없습니다.

### 3-3. 잘 켜졌을 때

```text
INFO:     Started server process [22848]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://127.0.0.1:7860 (Press CTRL+C to quit)
```

- `[오류 신고] 숨긴 문항 N개를 학생 출제에서 뺐어요.` 가 함께 나오면, 오류 신고로 숨긴 문항(`db/008`)을 읽은 것입니다.
- `[조회 실패] 표=question_flags 상태=…` 가 나오면 `db/008` 을 아직 실행하지 않았거나 주소·키가 틀린 것입니다. 서버는 그래도 켜지지만 다른 표도 같은 이유로 실패할 수 있으니 12-1 과 주소·키를 확인합니다. (상태가 `0` 이면 주소에 아예 닿지 못한 것입니다. 가짜 주소로 켠 집필 시험에서 이 줄이 나왔습니다.)

서버를 켜는 마지막 줄입니다.

```python
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(create_app(), host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", "7860")),
                proxy_headers=True, forwarded_allow_ips="*")      # 허깅페이스 같은 프록시 뒤에서 https 주소를 올바르게 인식
```

`HOST` 기본값 `127.0.0.1` 은 **이 PC 에서만** 접속할 수 있다는 뜻입니다. 같은 와이파이의 휴대폰으로 열어 보고 싶어도, 구글 로그인은 `BASE_URL`(`localhost`, 곧 휴대폰 자신)로 돌아가므로 휴대폰에서는 로그인이 끝나지 않습니다. 휴대폰 시험은 Space 에 올린 뒤에 합니다.


## 4. 확인 1: 주소별 응답 (브라우저 없이)

로그인하기 전에, 로그인 문이 제대로 섰는지 주소마다 확인합니다. 서버를 켠 창은 그대로 두고 **PowerShell 창을 하나 더** 엽니다. Windows 10·11 에 들어 있는 `curl.exe` 를 씁니다(PowerShell 의 `curl` 별명과 다른 프로그램이라 `.exe` 까지 씁니다).

```powershell
foreach ($p in "/healthz", "/", "/app", "/teacher", "/admin", "/login", "/login/start", "/auth/callback") {
  curl.exe -s -o NUL -w "$p  %{http_code} %{redirect_url}`n" "http://localhost:7860$p"
}
```

집필 때 실행한 결과입니다(가짜 Supabase 주소 `example-project` 로 켰고, `code_challenge` 의 긴 값은 `…` 로 줄였습니다).

```text
/healthz  200
/  303 http://localhost:7860/login
/app  303 http://localhost:7860/login
/teacher  303 http://localhost:7860/login
/admin  303 http://localhost:7860/login
/login  200
/login/start  303 https://example-project.supabase.co/auth/v1/authorize?provider=google&redirect_to=http%3A%2F%2Flocalhost%3A7860%2Fauth%2Fcallback&code_challenge=…&code_challenge_method=s256&prompt=select_account
/auth/callback  403
```

| 주소 | 응답 | 뜻 |
|---|---|---|
| `/healthz` | 200 | 서버가 살아 있음 |
| `/`, `/app`, `/teacher`, `/admin` | 303 → `/login` | 로그인하지 않았으니 **문지기(`Guard`)가 돌려보냄** (10-2) |
| `/login` | 200 | 로그인 안내 화면 |
| `/login/start` | 303 → Supabase | 구글 로그인으로 보냄. **`redirect_to` 가 `BASE_URL` + `/auth/callback`** 인지 확인 |
| `/auth/callback` | 403 | `code` 없이 들어오면 거절 (정상) |

`/login/start` 줄의 `redirect_to=http%3A%2F%2Flocalhost%3A7860%2Fauth%2Fcallback` 는 `http://localhost:7860/auth/callback` 을 주소 안에 넣으려고 바꾼 글자(URL 인코딩)입니다. **이 주소가 Supabase Redirect URLs 에 똑같이 들어 있어야** 로그인 뒤 우리 앱으로 돌아옵니다.

이 확인에는 실제 키가 필요 없습니다. 가짜 값으로도 서버는 켜지고 위 표가 그대로 나옵니다. 실제 로그인은 다음 절입니다.


## 5. 확인 2: 브라우저로 로그인

브라우저 주소창에 **`http://localhost:7860`** 을 넣습니다. `127.0.0.1` 로 들어가도 서버가 `localhost` 로 돌려보내지만(10-2, 집필 시험에서 `303 → http://localhost:…/login` 확인), 처음부터 `BASE_URL` 과 같은 주소로 여는 습관을 들입니다.

| 순서 | 할 일 | 확인할 것 |
|---|---|---|
| 1 | `Google로 로그인` | 구글 계정 고르기 화면이 뜸(`prompt=select_account`) |
| 2 | 명단에 있는 **학생** 계정 고르기 | `/app` 으로 돌아오고 위에 `1학년 10반 25번 〈이름〉` 처럼 학급 표시 |
| 3 | 문제 몇 개 풀기 | 서버 창에 `[기록 실패]`·`[조회 실패]` 줄이 없음 |
| 4 | `/me` 열기 | 방금 푼 기록이 보임 → `answer_log` 저장 확인 |
| 5 | `/logout` → **교사** 계정 | `/teacher` 에서 담임 반 학생 목록 |
| 6 | `/logout` → **관리자** 계정 | `/admin` 화면들 |
| 7 | 명단에 **없는** 계정 | "로그인할 수 없어요" 화면(403) |

> **주의: 실제 DB 에 기록이 남습니다.** ③ 은 운영과 같은 Supabase 를 씁니다. 학생 계정으로 푼 기록은 그 학생의 실제 기록이 되어 담임 화면과 통계에 나옵니다. 시험에는 **시험용 학생 계정**을 쓰거나, 운영 전이라면 시험용 Supabase 프로젝트로 합니다. 교사·관리자 계정으로 푼 문제는 학급 통계에 들어가지 않습니다.

학생에게 보이는 문항은 11-1 5절의 규칙 그대로입니다. 로컬 문항 파일(`DATA_SOURCE` 기본값 `local`)에서 `published` 이고 이용 허락이 확인된 문항만 보입니다. 운영처럼 DB 의 문항을 쓰려면 `$env:DATA_SOURCE = "supabase"` 를 함께 넣습니다(11-1 4절).


## 6. 막혔을 때: 서버 창의 `[로그인 거절] 사유=`

로그인에 실패하면 브라우저에는 짧은 안내만 나오고, **원인은 서버 창에** 한 줄로 남습니다(이메일·키는 적지 않음). 집필 때 일부러 실패시킨 결과입니다.

```text
[로그인 거절] 사유=code_missing 접속주소=localhost:7860
[로그인 거절] 사유=pkce_cookie_missing 접속주소=localhost:7860
[로그인 거절] 사유=provider_error:signup_disabled 접속주소=localhost:7860
```

| 사유 | 흔한 원인 | 고칠 곳 |
|---|---|---|
| `code_missing` | 주소창에 `/auth/callback` 을 직접 입력함 | `/login` 에서 다시 시작 |
| `pkce_cookie_missing` | 시작한 주소와 돌아온 주소가 다름(`127.0.0.1` ↔ `localhost`, 포트 다름) | `BASE_URL`, 브라우저 주소, Redirect URL 을 똑같이 |
| `pkce_cookie_invalid_or_expired` | 구글 화면에서 10분 넘게 머묾, 또는 그사이 `APP_SECRET` 을 바꿈 | 처음부터 다시 |
| `provider_error:…` | Supabase 가 가입 단계에서 거절(명단에 없는 계정 등) | 10-3 허용 명단 |
| `not_allowed` | 명단에 없거나 `active=false` | 10-3 |
| `no_profile` | 명단에는 있으나 `profiles` 행이 없음 | 12-1 의 `001`(가입 트리거) 실행 여부 |
| `exchange_failed` | code 교환 실패(키가 다른 프로젝트 것 등) | `SUPABASE_URL` 과 키가 같은 프로젝트인지 |
| `db_error` | 명단 표를 못 읽음(secret 키 틀림, 표 없음) | `SUPABASE_SERVICE_KEY`, 12-1 |

로그인 뒤 **우리 앱이 아니라 다른 주소**(Supabase 의 Site URL 등)로 가 버린다면, `redirect_to` 주소가 Redirect URLs 목록에 없어서 Supabase 가 기본 주소로 보낸 것입니다. 4절의 `/login/start` 결과에 보이는 주소를 그대로 Redirect URLs 에 넣습니다.


## 7. 포트를 바꿀 때

7860 을 다른 프로그램(체험 모드 등)이 쓰고 있으면 포트를 바꿉니다. 이때 **세 곳을 함께** 바꿔야 합니다.

```powershell
$env:PORT = "7861"
$env:BASE_URL = "http://localhost:7861"
python -m app.server
```

그리고 Supabase Redirect URLs 에 `http://localhost:7861/auth/callback` 을 추가합니다. `PORT` 만 바꾸면 서버는 7861 에서 켜지지만, 로그인 뒤 7860 으로 돌아가서 로그인이 끝나지 않습니다.


## 8. 끝낼 때

서버 창에서 `Ctrl+C` 로 멈춥니다. 키를 넣은 PowerShell 창은 **닫는 것**이 가장 확실한 정리입니다. 창을 계속 쓰려면 값을 지웁니다.

```powershell
Remove-Item env:SUPABASE_URL, env:SUPABASE_PUBLISHABLE_KEY, env:SUPABASE_SERVICE_KEY, env:APP_SECRET, env:BASE_URL -ErrorAction SilentlyContinue
```

키가 남은 창에서 체험 모드(`$env:DEMO="on"`)를 켜면 앱이 멈춥니다.

```text
[중단] 운영 설정(…)이 있는 서버에서는 체험 모드(DEMO=on)를 켤 수 없습니다. 운영 서버라면 DEMO 변수를 지우세요. 체험용이라면 Supabase 변수가 없는 PowerShell 창이나 별도 Space 에서 실행하세요.
```

체험 모드의 로그인은 **아무 계정이나 골라 들어가는 화면**입니다. 운영 키가 있는 곳(학교 Space 등)에서 이 화면이 열리면 누구나 교사·관리자로 들어갈 수 있으므로, 앱이 스스로 거부합니다(`demo.refuse_on_production`, 2권 02-5).


## 핵심 설명

- **키는 창에, 코드에는 이름만.** `$env:` 로 넣은 값은 그 PowerShell 창에서만 살아 있고 파일에 남지 않습니다. 코드는 `os.environ.get("이름")` 으로 읽을 뿐 값을 출력하지 않습니다.
- **시작할 때 멈춘다.** `problems()` 가 빠진 값의 이름을 알려 주고 서버가 켜지지 않습니다. 반쯤 설정된 앱이 학생 앞에서 실패하는 것보다 낫습니다.
- **`TUTOR_AUTH` 는 서버가 켠다.** `create_app` 이 켠 뒤 화면을 불러오므로 사람이 따로 넣지 않습니다. 이 값이 켜져야 풀이 기록이 Supabase 에 저장됩니다.
- **`BASE_URL` = 브라우저 주소 = Redirect URL.** 세 주소가 글자 하나까지 같아야 로그인이 끝납니다. 막히면 4절처럼 `/login/start` 의 `redirect_to` 를 먼저 봅니다.
- **확인은 브라우저 없이 먼저.** `curl.exe` 로 주소별 응답 코드를 보면, 로그인 문이 섰는지 키 없이도 확인할 수 있습니다.

## 직접 해 보기

1. 새 PowerShell 창에서 환경변수 없이 `python -m app.server` 를 실행해 `[중단]` 메시지를 확인합니다.
2. 가짜 값(`$env:SUPABASE_URL="https://example-project.supabase.co"`, 아무 글자의 키, 24자 이상 `APP_SECRET`)으로 켜고 4절의 `curl.exe` 확인을 해 봅니다. 실제 키 없이도 표가 그대로 나옵니다.
3. 실제 값으로 다시 켜고 5절 표의 1~7을 차례로 확인합니다.
4. `$env:BASE_URL` 만 `http://localhost:7861` 로 바꾸고(포트는 그대로) 4절 확인을 다시 해 보세요. `/login/start` 의 `redirect_to` 가 어떻게 바뀌는지, 그대로 로그인하면 왜 끝나지 않는지 설명해 봅니다.

## 2권에서 더 보기

- 2권 08-4 "내 PC 에서 로그인 시험": 같은 절차를 2권 실습 압축파일로 따라 합니다.
- 2권 02-5: 체험 모드의 `DemoDB` 와 운영 키가 있을 때 체험 모드를 거부하는 안전장치.
