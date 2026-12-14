구글 로그인은 Supabase Auth 가 대신 처리합니다. 우리 서버는 "로그인하러 보내기" 와 "돌아온 결과 확인하기" 두 가지만 합니다. 그 사이에서 결과를 가로채지 못하게 하는 장치가 **PKCE** 이고, 로그인한 뒤 "이 사람이 누구인지" 를 기억하는 장치가 **서명 쿠키**입니다.

## 이 장에서 배울 것

- PKCE 값 만들기와 로그인 주소
- 코드 교환과 사용자 정보 확인
- 쿠키 서명·검증(`APP_SECRET`)

## 1. 파일 맨 위의 흐름

```python
"""로그인 핵심 로직 (웹 프레임워크와 무관한 순수 함수들 — 그래서 시험하기 쉽습니다).

흐름 (구글 로그인을 Supabase 가 대신 처리하는 PKCE 방식)
  1) 서버가 일회용 비밀값(code_verifier)을 만들고, 그 해시(code_challenge)와 함께 학생을 Supabase 로 보냄
  2) Supabase -> 구글 로그인 -> 다시 우리 서버 /auth/callback?code=... 로 돌아옴
  3) 서버가 code + code_verifier 를 Supabase 에 내밀어 사용자 정보(uid, 이메일)를 받음
  4) 서버가 DB(profiles, allowed_users)에서 역할을 확인하고, 서명된 쿠키(mt_session)를 발급
브라우저에는 구글/Supabase 토큰을 남기지 않고, 이름·역할만 담은 서명 쿠키만 둡니다.
"""
```

`app/auth.py` 는 Starlette·Gradio 를 import 하지 않습니다. 쿠키 서명, PKCE, Supabase 호출 모두 표준 라이브러리(`hmac`, `hashlib`, `secrets`, `urllib`)만 씁니다.

## 2. PKCE: 돌아오는 code 를 가로채도 쓸 수 없게

```python
def make_pkce() -> tuple[str, str]:
    verifier = secrets.token_urlsafe(48)
    challenge = _b64e(hashlib.sha256(verifier.encode("ascii")).digest())
    return verifier, challenge


def authorize_url(cfg: Config, challenge: str) -> str:
    q = urllib.parse.urlencode({
        "provider": "google",
        "redirect_to": cfg.base_url + "/auth/callback",
        "code_challenge": challenge,
        "code_challenge_method": "s256",
        "prompt": "select_account",      # 학교 공용 태블릿에서 계정을 직접 고르게 함
    })
    return f"{cfg.supabase_url}/auth/v1/authorize?{q}"
```

실제로 만든 값입니다.

```
verifier 길이 64 challenge 길이 43
https://PROJECT.supabase.co/auth/v1/authorize?provider=google&redirect_to=http%3A%2F%2Flocalhost%3A7860%2Fauth%2Fcallback&code_challenge=CHALLENGE&code_challenge_method=s256&prompt=select_account
```

PKCE 를 자물쇠와 열쇠로 비유하면 이렇습니다.

| 값 | 비유 | 어디에 |
|---|---|---|
| `verifier`(64자 무작위) | 열쇠 | 우리 서버만 앎(브라우저에는 서명 쿠키 `mt_pkce` 로 10분간 맡겨 둠) |
| `challenge`(verifier 의 SHA-256) | 자물쇠 모양 | 로그인 주소에 실어 Supabase 에 보냄 |
| `code` | 잠긴 상자 | 로그인 뒤 주소창으로 돌아옴 |

`code` 는 주소창에 보이므로 누군가 엿볼 수 있습니다. 하지만 `code` 만으로는 사용자 정보를 받을 수 없고, 처음에 보낸 자물쇠에 맞는 **열쇠(verifier)** 를 함께 내야 합니다. 해시는 거꾸로 풀 수 없으므로, 자물쇠 모양(challenge)을 본 사람도 열쇠를 만들 수 없습니다.

`prompt=select_account` 는 학교 공용 태블릿에서 앞 사람의 구글 계정으로 자동 로그인되지 않게, 매번 계정을 고르게 합니다.

## 3. 코드 교환

```python
def exchange_code(cfg: Config, code: str, verifier: str, http=http_json) -> dict:
    status, data = http("POST", f"{cfg.supabase_url}/auth/v1/token?grant_type=pkce",
                        _key_headers(cfg.auth_key), {"auth_code": code, "code_verifier": verifier})
    user = (data or {}).get("user") if status == 200 else None
    if not user or not user.get("id") or not user.get("email"):
        raise AuthError("로그인 정보를 확인하지 못했어요. 처음부터 다시 시도해 주세요.", "exchange_failed")
    return user
```

```python
def _key_headers(key: str) -> dict:
    h = {"apikey": key, "Content-Type": "application/json"}
    if key.count(".") == 2:                       # 예전 JWT 방식 키만 Authorization 도 필요
        h["Authorization"] = "Bearer " + key
    return h
```

- Supabase 의 응답에서 `user` 의 `id` 와 `email` 만 꺼내 씁니다. 함께 온 접근 토큰은 **저장하지 않습니다.** 이 앱은 로그인 뒤 사용자 권한으로 Supabase 를 부를 일이 없고, DB 는 서버 비밀 키로 읽기 때문입니다.
- Supabase 키는 두 방식이 있습니다. 새 방식(`sb_publishable_…`, `sb_secret_…`)은 `apikey` 머리글만, 예전 JWT 방식(점이 두 개)은 `Authorization` 도 필요합니다. 키 모양을 보고 알아서 맞춥니다.
- 실패 이유는 `AuthError(reason, code)` 로 나눕니다. `reason` 은 학생에게 보일 한국어 문장, `code` 는 서버 로그용 짧은 이름(`exchange_failed`, `not_allowed`, `no_profile`, `db_error`)입니다.

## 4. 서명 쿠키: 이름·역할을 브라우저에 맡기되 고칠 수 없게

로그인이 끝나면 서버는 사용자 정보를 쿠키 `mt_session` 에 담아 브라우저에 줍니다. 이후 모든 요청에서 이 쿠키로 "누구인지" 를 압니다. DB 에 세션 표를 두지 않아도 됩니다.

문제는 **쿠키는 학생이 고칠 수 있다**는 것입니다. 쿠키에 `"role": "student"` 라고 적혀 있으면 `"admin"` 으로 바꿔 보내 볼 수 있습니다. 그래서 내용 뒤에 서명을 붙입니다.

```python
def sign(payload: dict, secret: str, ttl: int) -> str:
    body = dict(payload, exp=int(time.time()) + ttl)
    raw = _b64e(json.dumps(body, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
    sig = _b64e(hmac.new(secret.encode("utf-8"), raw.encode("ascii"), hashlib.sha256).digest())
    return raw + "." + sig


def verify(token: str | None, secret: str) -> dict | None:
    """서명과 만료를 확인하고 내용을 돌려준다. 이상하면 None."""
    if not token or not secret or token.count(".") != 1:
        return None
    raw, sig = token.split(".")
    want = _b64e(hmac.new(secret.encode("utf-8"), raw.encode("ascii"), hashlib.sha256).digest())
    if not hmac.compare_digest(sig, want):
        return None
    try:
        body = json.loads(_b64d(raw).decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return None
    if not isinstance(body, dict) or int(body.get("exp", 0)) < time.time():
        return None
    return body
```

쿠키는 `내용.서명` 모양입니다. 서명은 `APP_SECRET`(서버만 아는 24자 이상 비밀값)으로 내용을 HMAC-SHA256 한 값입니다. 실제로 시험해 본 결과입니다.

```
verify: {'uid': 'u1', 'name': '가학생', 'role': 'student', 'exp': 1796893961}
role 을 admin 으로 바꾼 쿠키: None
다른 APP_SECRET: None
만료: None
```

- 내용을 한 글자라도 바꾸면 서명이 맞지 않아 `None` 입니다. `APP_SECRET` 을 모르면 맞는 서명을 만들 수 없습니다.
- **내용은 암호화되지 않습니다.** base64 는 누구나 풀 수 있으므로, 쿠키에는 이름·역할·학급 표시만 넣고 비밀은 넣지 않습니다.
- `hmac.compare_digest` 는 두 글자를 비교하는 시간이 항상 같습니다. `==` 로 비교하면 앞 글자가 맞을수록 조금 오래 걸려, 그 차이로 서명을 한 글자씩 알아내는 공격이 이론적으로 가능합니다.
- 만료(`exp`)는 12시간(`SESSION_TTL`)입니다. 아침에 로그인하면 그날 수업 동안 유지됩니다.

쿠키를 읽는 쪽은 역할 값까지 확인합니다.

```python
def user_from_cookies(cookies: dict | None, secret: str) -> dict | None:
    body = verify((cookies or {}).get(SESSION_COOKIE), secret)
    if not body or not body.get("uid") or body.get("role") not in ("student", "teacher", "admin"):
        return None
    return {k: body.get(k) for k in ("uid", "email", "name", "role", "label")}
```

### APP_SECRET 을 다룰 때

- 서버를 켤 때 `APP_SECRET` 이 24자보다 짧으면 실행을 멈춥니다(`Config.problems()`).

  ```
  ['SUPABASE_URL', 'SUPABASE_SERVICE_KEY', 'APP_SECRET (24자 이상의 임의 문자열)']
  ```

- `APP_SECRET` 을 바꾸면 그전에 발급한 쿠키가 모두 무효가 되어 **모두 다시 로그인**해야 합니다. 비밀값이 새었다고 의심되면 바꾸는 것만으로 모든 로그인을 끊을 수 있습니다.
- 이 값은 HF Space 의 **Secret** 에 넣고, 코드·채팅·GitHub 에 적지 않습니다(12-4).

## 5. 쿠키 설정

```python
        resp.set_cookie(auth.SESSION_COOKIE, auth.sign(user, cfg.secret, auth.SESSION_TTL),
                        max_age=auth.SESSION_TTL, httponly=True, samesite="lax", secure=cfg.secure_cookie, path="/")
```

| 설정 | 뜻 |
|---|---|
| `httponly=True` | 페이지의 자바스크립트가 쿠키를 읽을 수 없음 |
| `samesite="lax"` | 다른 사이트에서 보낸 쓰기 요청(POST)에는 쿠키가 따라가지 않음(09-4 `same_site` 와 함께 이중 방어) |
| `secure` | 주소가 `https://` 일 때만 켬. 내 PC(`http://localhost`)에서는 끔 |

`secure` 를 주소에 따라 바꾸는 까닭은, 내 PC 시험에서 `secure=True` 로 두면 브라우저가 http 주소에 쿠키를 보내지 않아 로그인이 안 되기 때문입니다.

## 핵심 설명

- **PKCE 는 열쇠와 자물쇠.** 주소창으로 돌아온 `code` 를 누가 봐도, 서버만 가진 `verifier` 없이는 쓸 수 없습니다.
- **쿠키는 맡기되 서명으로 봉인.** 내용은 보여도 되는 것만 넣고, `APP_SECRET` 서명으로 고친 쿠키를 알아봅니다.
- **표준 라이브러리만으로.** 로그인 핵심은 웹 프레임워크와 무관한 순수 함수라, 프레임워크를 바꿔도 그대로 쓰고 테스트도 빠릅니다.

## 직접 해 보기

1. 아래를 실행해 쿠키 한 줄을 만들고, 점(`.`) 앞부분을 base64 로 풀어 내용이 그대로 보이는 것을 확인해 보세요. 그래서 쿠키에 무엇을 넣으면 안 될까요?

   ```powershell
   python -c "from app import auth; t=auth.sign({'uid':'u1','role':'student'}, 'x'*32, 60); print(t); print(auth._b64d(t.split('.')[0]))"
   ```

2. 같은 쿠키를 `'y'*32` 로 `verify` 하면 무엇이 나올지 예측하고 확인해 보세요.
3. 공용 태블릿에서 학생이 로그아웃하지 않고 자리를 떠나면 어떻게 될까요? `SESSION_TTL` 과 `/logout`(10-2)을 보고, 수업 운영에서 할 수 있는 대책을 적어 보세요.

## 2권에서 더 보기

- 2권 08-3 구글 로그인 설정(Google Cloud · Supabase Auth)
- 2권 08-4 내 PC 에서 로그인 시험
