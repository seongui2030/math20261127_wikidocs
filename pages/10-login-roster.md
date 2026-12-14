학교 앱은 "아무나" 들어오면 안 됩니다. 우리 학교 학생과 교사만, 그것도 각자 맞는 화면만 봐야 합니다. 이 장은 구글 계정 로그인, 로그인 상태를 기억하는 쿠키, 그리고 "들어올 수 있는 사람 목록"(허용 명단)을 다룹니다.

## 이 장에서 배울 것

- 구글 로그인(OAuth PKCE)을 Supabase 인증으로 처리
- 서명된 세션 쿠키와 보호 경로
- 허용 명단에 있는 계정만 로그인시키기
- 학생·교사 CSV 명단 올리기

## 전체 그림

```
학생 ── /login ── "Google로 로그인" ──▶ /login/start
                                          │  ① PKCE 비밀값 만들기 → 해시만 들고 Supabase 로
                                          ▼
                              Supabase ──▶ 구글 계정 고르기
                                          │  ② 처음 가입이면 DB 트리거가 허용 명단 확인 (없으면 거절)
                                          ▼
학생 ◀── /app ◀── 서명 쿠키 발급 ◀── /auth/callback?code=…
                                          ③ code + 비밀값으로 사용자 확인 → 명단·역할 다시 확인
```

| 단계 | 누가 | 파일 |
|---|---|---|
| ① 로그인 시작 | 우리 서버 | `app/server.py` `login_start`, `app/auth.py` `make_pkce`·`authorize_url` |
| 구글 로그인 | 구글 + Supabase Auth | (Supabase 설정, 12장) |
| ② 첫 가입 확인 | Supabase DB 트리거 | `db/003_roster.sql` `handle_new_user` |
| ③ 로그인 마무리 | 우리 서버 | `app/server.py` `callback`, `app/auth.py` `login_user` |
| 이후 모든 요청 | 우리 서버 | `app/server.py` `Guard`, `app/auth.py` `user_from_cookies` |

## 다룰 소스코드

앱 저장소(`math20261127`) 기준 경로입니다.

- `app/auth.py` — 로그인 핵심 로직(웹 프레임워크와 무관한 순수 함수)
- `app/server.py` — 로그인 주소, 보호 문지기(`Guard`), 앱 조립(`create_app`)
- `db/003_roster.sql` — 허용 명단 표와 가입 트리거
- `app/roster.py`, `scripts/08_import_roster.py` — 명단 CSV 검증과 올리기

## 로그인 마무리: login_user

이 장의 핵심 함수 하나를 먼저 봅니다.

```python
def login_user(cfg: Config, code: str, verifier: str, http=http_json) -> dict:
    """code 를 사용자로 바꾸고, 허용 명단·역할을 확인해 세션에 담을 정보를 돌려준다."""
    user = exchange_code(cfg, code, verifier, http)
    email = str(user["email"]).strip().lower()
    quoted = urllib.parse.quote(email, safe="")
    allowed = _rest_get(cfg, f"allowed_users?email=eq.{quoted}&active=eq.true&select=email,role,grade,class_no,student_no", http)
    if not allowed:
        raise AuthError("허용 명단에 없는 계정이에요. 선생님께 등록을 요청해 주세요.", "not_allowed")
    prof = _rest_get(cfg, f"profiles?id=eq.{urllib.parse.quote(str(user['id']), safe='')}&select=id,name,role", http)
    if not prof:
        raise AuthError("계정 정보를 찾지 못했어요. 선생님께 알려 주세요.", "no_profile")
    p = prof[0]
    role = p.get("role") or allowed[0]["role"]
    return {"uid": str(user["id"]), "email": email, "name": p.get("name") or email.split("@")[0], "role": role,
            "label": class_label(allowed[0], role)}
```

1. 구글 로그인 결과(`code`)를 Supabase 에 내밀어 **누구인지** 확인합니다(10-1).
2. 그 이메일이 **허용 명단에 있고 활성**인지 확인합니다. 이메일은 소문자로 맞춥니다.
3. 프로필에서 이름과 역할을 읽어, 쿠키에 담을 정보(이름·역할·학급 표시)를 돌려줍니다.

명단 확인은 **두 번** 합니다. 처음 가입할 때 DB 트리거(②)가 한 번, 로그인할 때마다 이 함수(③)가 또 한 번입니다. 이미 가입한 학생을 명단에서 비활성(`active=false`)으로 바꾸면, 트리거는 다시 돌지 않지만 ③ 에서 막힙니다. 전학 간 학생이나 졸업생을 막는 방법이 이것입니다(13-2 학년도 전환).

`http=http_json` 처럼 HTTP 호출 함수를 인자로 받는 것도 눈여겨볼 점입니다. 테스트에서는 가짜 함수를 넘겨 Supabase 없이 "명단에 없음", "프로필 없음" 같은 경우를 모두 확인합니다(`tests/test_auth.py`).

## 이 장의 구성

- [10-1. 구글 OAuth(PKCE)와 세션 쿠키](10-1-oauth.md)
- [10-2. 서버와 보호 경로](10-2-guard.md)
- [10-3. 허용 명단 올리기](10-3-roster.md)

## 핵심 설명

- **구글 계정은 "누구인지", 허용 명단은 "들어와도 되는지".** 구글 로그인은 누구나 할 수 있으므로, 학교가 올린 명단이 실제 출입증입니다.
- **브라우저에는 토큰을 남기지 않습니다.** 구글·Supabase 토큰은 서버가 한 번 쓰고 버리고, 브라우저에는 이름·역할만 담은 서명 쿠키를 둡니다.
- **확인은 겹으로.** DB 트리거와 서버가 각각 명단을 확인하고, 모든 화면 함수가 역할을 다시 확인합니다(09-4).

## 2권에서 더 보기

- 2권 08-2 명단 만들기, 08-3 구글 로그인 설정, 08-4 내 PC 에서 로그인 시험
