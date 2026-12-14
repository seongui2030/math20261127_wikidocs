이 앱을 만들고 배포하려면 외부 서비스 계정 네 개가 필요합니다. 모두 무료로 시작할 수 있습니다. 이 쪽에서는 각 계정을 왜 쓰는지, 무엇을 받아 두어야 하는지 정리합니다. 그리고 받아 둔 비밀 값을 **어디에 두고 어디에 두지 않는지**도 정합니다.

| 서비스 | 하는 일 | 받아 둘 것 | 처음 쓰는 장 |
|---|---|---|---|
| AI Hub | 문항 원본 데이터 | 데이터 이용 승인 | 3장 |
| Supabase | 데이터베이스(문항·명단·풀이 기록), 로그인 중계, 그림 저장소 | 프로젝트 주소, publishable 키, secret 키 | 10장, 12장 |
| Google Cloud | 구글 계정 로그인 | OAuth Client ID·Client secret (Supabase 에만 입력) | 10장 |
| Hugging Face | 앱을 인터넷에 띄우는 서버(Space) | Write 토큰 | 12장 |
| (GitHub) | 코드 보관 | 저장소 | 01-4 |

## 이 장에서 배울 것

- AI Hub 회원 가입과 데이터 이용 신청
- Supabase 프로젝트 만들기와 키 두 종류(publishable / secret)의 차이
- Google OAuth 클라이언트를 Supabase 로그인에 연결하는 큰 그림
- Hugging Face 계정과 Write 토큰
- 앱이 필요한 환경변수를 검사하는 코드(`app/auth.py` 의 `Config`)
- 비밀 값을 코드·GitHub 에 남기지 않는 원칙과 점검 명령

## 1. AI Hub: 데이터 이용 신청

AI Hub(aihub.or.kr)에 회원 가입하고 **'수학 교과 문제 풀이과정 데이터'** 를 검색해 이용 신청을 합니다. 승인이 나야 내려받을 수 있습니다. 승인까지 며칠이 걸릴 수 있으니 **가장 먼저** 신청해 두세요. 신청 화면의 이용 목적에는 교육용 학습 앱 개발처럼 실제 목적을 적습니다.

알아 둘 이용 조건이 하나 있습니다. **원본 데이터를 그대로 다시 배포하면 안 됩니다.** 그래서 이 책의 저장소는 문항 파일(`*.jsonl`)과 손 보정 배치(문항 글이 든 파이썬 파일)를 `.gitignore` 로 막아 둡니다(01-4). 이 책에도 문항 전체를 싣지 않고, 설명에 필요한 짧은 일부만 인용합니다.

내려받기와 파일 구조는 3장에서 다룹니다.

## 2. Supabase: 데이터베이스와 로그인

Supabase(supabase.com)는 PostgreSQL 데이터베이스에 로그인 기능과 파일 저장소를 붙여 주는 서비스입니다. GitHub 계정으로 가입한 뒤 **New project** 로 프로젝트를 만듭니다.

- **지역(Region)**: 학생이 한국에 있으므로 서울(Northeast Asia, Seoul)을 고릅니다.
- **데이터베이스 비밀번호**: 만들 때 한 번만 보여 줍니다. 비밀번호 관리자에 저장해 두세요. 이 앱의 코드는 이 비밀번호를 쓰지 않지만, 나중에 직접 DB 에 접속할 때 필요합니다.

프로젝트가 만들어지면 **Project Settings → API Keys** 에서 키 두 개를 확인합니다.

| 키 | 모양 | 성격 | 이 앱에서 쓰는 곳 |
|---|---|---|---|
| publishable | `sb_publishable_…` | 공개되어도 되는 키 | 로그인 API 호출 |
| secret | `sb_secret_…` | **절대 공개하면 안 되는 키.** DB 의 모든 행을 읽고 쓸 수 있음 | 서버에서 문항·명단·기록 조회와 저장 |

프로젝트 주소(`https://〈프로젝트〉.supabase.co`)도 함께 적어 둡니다.

> 예전 Supabase 화면에서는 같은 키를 `anon` 키와 `service_role` 키라고 불렀습니다. 오래된 글을 볼 때는 `anon` ≈ publishable, `service_role` ≈ secret 으로 읽으면 됩니다.

**핵심 설명: 왜 secret 키를 서버에서만 쓰는가**

Supabase 는 원래 브라우저가 publishable 키로 DB 에 직접 접속하는 방식을 권합니다. 그 대신 행 단위 보안(RLS) 규칙을 꼼꼼히 짜야 합니다. 이 앱은 다른 길을 택했습니다.

- 브라우저는 **우리 서버하고만** 이야기합니다.
- 서버만 secret 키로 DB 에 접속하고, 서버 코드에서 "이 학생은 자기 기록만" 같은 권한을 확인합니다.

교사 한 사람이 관리하기에는 이쪽이 단순합니다. 권한 규칙이 SQL 정책과 파이썬 코드 두 곳에 흩어지지 않고 파이썬 코드 한곳에 모이기 때문입니다. 대신 **secret 키가 새면 모든 것이 열립니다.** 그래서 이 키는 내 PC 환경변수와 Hugging Face 의 Secret 에만 둡니다.

## 3. Google Cloud: OAuth 클라이언트

학생은 구글 계정으로 로그인합니다. 우리 서버가 구글과 직접 통신하지는 않습니다. 순서는 이렇습니다.

```
학생 → 우리 서버 /login/start → Supabase → 구글 로그인 화면
     ← 구글이 Supabase 로 돌려보냄 ← Supabase 가 우리 서버 /auth/callback 으로 돌려보냄
```

그래서 구글에서 받은 값은 **Supabase 에만** 입력하고, 우리 코드에는 넣지 않습니다.

1. Google Cloud Console 에서 프로젝트를 만들고, 동의 화면(앱 이름, 지원 이메일)을 설정합니다.
2. **Clients → Create client → Web application** 을 만듭니다.
3. **Authorized redirect URIs** 에 앱 주소가 **아니라** Supabase 의 복귀 주소를 넣습니다.

   ```
   https://〈프로젝트〉.supabase.co/auth/v1/callback
   ```

4. 만들어진 **Client ID** 와 **Client secret** 을 Supabase → Authentication → Sign In / Providers → **Google** 에 입력하고 켭니다.
5. Supabase → Authentication → **URL Configuration** 의 Redirect URLs 에 우리 앱의 복귀 주소를 추가합니다. 처음에는 내 PC 주소만 넣고, 배포할 때 Space 주소를 추가합니다.

   ```
   http://localhost:7860/auth/callback
   ```

3번에서 앱 주소를 넣는 실수가 가장 흔합니다. 구글은 Supabase 로 돌려보내고, Supabase 가 다시 우리 앱으로 돌려보낸다는 두 단계 구조를 기억하면 헷갈리지 않습니다. 이 흐름을 코드로 처리하는 방법(PKCE)은 10-1 에서 다룹니다.

## 4. Hugging Face: Space 와 Write 토큰

Hugging Face(huggingface.co)에 가입합니다. 앱을 올릴 **Space** 는 12-4 에서 만듭니다. 지금은 **Settings → Access Tokens** 에서 **Write** 권한 토큰을 하나 만들어 비밀번호 관리자에 저장해 둡니다. Space 로 코드를 `git push` 할 때 비밀번호 대신 이 토큰을 씁니다.

## 5. 앱이 필요한 값: 환경변수 다섯 개

받아 둔 값은 **환경변수**로 앱에 전달합니다. 앱이 필요한 이름은 `app/server.py` 맨 위 설명에 모두 적혀 있습니다.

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
...
"""
```

이 값을 읽고 검사하는 코드가 `app/auth.py` 의 `Config` 입니다.

```python
@dataclass(frozen=True)
class Config:
    supabase_url: str
    auth_key: str        # Supabase 인증 API 를 부를 때 쓰는 키 (publishable 권장, 없으면 service 키)
    service_key: str     # DB 조회용 서버 비밀 키 (브라우저로 절대 내보내지 않음)
    secret: str          # 쿠키 서명용 비밀값
    base_url: str        # 이 앱의 주소. 예: http://localhost:7860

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

    @property
    def secure_cookie(self) -> bool:
        return self.base_url.startswith("https://")
```

**핵심 설명**

- **환경변수는 `from_env` 한곳에서만 읽습니다.** 다른 코드는 `os.environ` 을 직접 보지 않고 `cfg.service_key` 처럼 `Config` 를 받아 씁니다. 그래서 테스트에서는 `Config(supabase_url="http://x", ...)` 처럼 가짜 값을 직접 넣어 만들 수 있습니다.
- **`.strip()` 과 `.rstrip("/")` 는 붙여 넣기 실수를 막습니다.** Space 설정 화면에 값을 붙여 넣으면 끝에 공백이나 줄바꿈이 붙기 쉽습니다. 주소 끝에 `/` 가 붙으면 `…co//auth/v1` 처럼 슬래시가 두 번 들어갑니다. 그림 주소 변수(`FIGURE_BASE_URL`)에는 이 처리가 빠져 있었습니다. 그래서 운영 중 그림이 400 오류로 안 나오는 일을 겪고 나서야 같은 처리를 넣었습니다(15-1).
- **`problems()` 는 빠진 것을 모두 모아 한 번에 알려 줍니다.** 하나씩 알려 주면 고치고 실행하고 또 고치기를 반복해야 합니다. `create_app` 은 이 목록이 비어 있지 않으면 서버를 띄우지 않고 멈춥니다(01-1).

  ```
  [중단] 환경변수가 필요합니다: SUPABASE_SERVICE_KEY, APP_SECRET (24자 이상의 임의 문자열)
  ```

- **`APP_SECRET` 의 길이를 검사합니다.** 이 값은 로그인 쿠키에 서명하는 열쇠입니다. `1234` 처럼 짧으면 누군가 추측해 교사 쿠키를 위조할 수 있습니다. 24자 미만이면 시작하지 않게 막았습니다.
- **`secure_cookie`**: 주소가 `https://` 이면 쿠키에 Secure 표시를 붙여 암호화된 연결에서만 보내게 합니다. 내 PC(`http://localhost`)에서도 같은 코드로 로그인을 시험할 수 있도록 주소를 보고 자동으로 정합니다.

## 6. 비밀 값을 두는 곳과 두지 않는 곳

| 두는 곳 | 두지 않는 곳 |
|---|---|
| 내 PC: PowerShell 환경변수 | 코드 파일, `DEPLOY.md` 같은 문서 |
| Hugging Face: Space 의 Secrets | GitHub 저장소, 커밋 메시지 |
| 비밀번호 관리자 | 채팅 창, 메신저, 스크린숏 |

내 PC 에서는 터미널을 열 때마다 이렇게 설정합니다. 이 방식은 그 터미널 창에서만 유지되고 파일에 남지 않습니다.

```powershell
$env:SUPABASE_URL = "https://〈프로젝트〉.supabase.co"
$env:SUPABASE_PUBLISHABLE_KEY = "〈publishable 키〉"
$env:SUPABASE_SERVICE_KEY = "〈secret 키〉"
$env:APP_SECRET = "〈24자 이상 무작위 문자열〉"
$env:BASE_URL = "http://localhost:7860"
```

`APP_SECRET` 으로 쓸 무작위 문자열은 파이썬으로 만듭니다.

```powershell
python -c "import secrets; print(secrets.token_urlsafe(40))"
```

### 올리기 전 비밀 키 검사

GitHub 에 올리기 전에는 항상 이 검사를 실행합니다.

```powershell
git status --short                             # data\, *.csv 가 목록에 없어야 함
git grep -n -E "sb_secret_[A-Za-z0-9_-]{30,}|eyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}|hf_[A-Za-z0-9]{30,}"   # 아무것도 안 나와야 함
```

**핵심 설명**

- 키의 **이름**이 아니라 **모양**을 찾습니다. `sb_secret_` 뒤에 글자가 30개 넘게 이어지면 새 secret 키, `eyJ…` 로 시작하는 긴 조각 세 개가 점으로 이어지면 옛 키(JWT), `hf_` 뒤에 30자가 넘으면 Hugging Face 토큰입니다.
- 처음에는 `"sb_secret\|service_role\|eyJ"` 처럼 **낱말**로 찾았습니다. 그런데 코드와 문서에는 키 이름을 **설명하는** 줄(예: `서버 비밀 키 (sb_secret_...)`)이 많아, 12-11 에 실행해 보니 키가 하나도 없는데도 28줄이 나왔습니다. 늘 무언가 나오는 검사는 결국 아무도 보지 않게 되므로, 실제 키에만 걸리도록 길이 조건을 넣었습니다. 테스트 파일의 일부러 짧게 만든 가짜 키(`sb_secret_abcdefghijklmnop`)에도 걸리지 않습니다.
- 아무것도 찾지 못하면 아무것도 출력하지 않습니다(종료 코드 1). 한 줄이라도 나오면 **멈추고** 그 파일을 고칩니다.
- 실수로 키를 커밋했다면 파일에서 지우는 것만으로는 부족합니다. Git 기록에 남기 때문입니다. **그 키를 Supabase 에서 즉시 새로 발급(rotate)** 하고, 옛 키를 폐기해야 합니다.

## 직접 해 보기

1. AI Hub 이용 신청을 넣습니다(승인까지 기다리는 동안 다음을 진행).
2. Supabase 프로젝트를 만들고 주소와 키 두 개를 비밀번호 관리자에 저장합니다.
3. 무작위 `APP_SECRET` 을 만들어 저장합니다.
4. 01-4 에서 저장소를 받은 뒤, 환경변수를 **일부러 하나 빼고** 서버를 실행해 봅니다. `[중단] 환경변수가 필요합니다: …` 메시지가 나오면, 설정 검사가 제대로 동작하는 것입니다.

```powershell
Remove-Item Env:APP_SECRET -ErrorAction SilentlyContinue
python -m app.server
```
