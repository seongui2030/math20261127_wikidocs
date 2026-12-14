운영을 시작하고 나서 학교 쪽에서 두 가지 요청이 나왔습니다. 이 쪽은 그 요청을 받아 계획 → 결정 → 테스트 → 구현 → 운영 반영까지 하루 동안 진행한 기록입니다. 따라 하는 방법(화면·CSV 예시)은 2권 09-4·09-5 에 있습니다.

## 이 장에서 배울 것

- 기능 요청을 "계획 설명 → 사용자 결정 → 테스트 먼저 → 구현" 순서로 처리하는 실제 예
- 이미 있던 표(`calendar_exceptions`)를 넓혀 쓰는 설계
- 프록시 뒤에서 접속 IP 를 믿을 수 있게 얻는 법(`X-Forwarded-For` 위조 문제)
- 공인 IP 확인에서 생긴 실수와 확인 방법

## 다룰 소스코드

앱 저장소(`math20261127`) 기준 경로입니다.

- `db/010_calendar_network.sql` — 학사 일정 구분 열, 교사 외부 접속 허락 표
- `app/school_calendar.py` — `/admin/calendar` 화면, CSV 해석, 월별 집계
- `app/network.py` — 접속 IP 판정과 문지기(`NetworkGuard`)
- `app/admin_network.py` — `/admin/network` 화면(내 접속 IP, 교사 허락)
- `app/store.py`, `app/dashboards.py`, `app/server.py` — 저장·통계 표·연결
- `tests/test_school_calendar.py`(23개), `tests/test_network.py`(25개)

## 1. 요청

> ③ 학교마다 연중 행사 일정표가 있는데, 1·2학기 중간·기말고사 기간, 여름·겨울방학, 대체 휴일 등 학생이 등교하지 않는 날을 admin 대시보드에 CSV 로 올려서 통계에도 활용하게 해 줘.
>
> ④ 이 앱을 학교 와이파이 환경에서만 동작하게 설계해 줘. 외부에서는 앱이 실행되지 않도록.

## 2. 먼저 코드에서 확인한 것

프로젝트 지침(`AGENTS.md`)은 기능 요청을 받으면 **현재 코드 흐름을 먼저 확인하고, 계획을 설명하고, 승인을 받은 뒤 테스트부터** 쓰라고 정해 둡니다. 코드를 보니 ③의 절반은 이미 있었습니다.

- 001 에 `calendar_exceptions(exception_date, title)` 표가 있었고,
- `store.is_school_day()` 가 이 날짜를 빼고 연속일·미접속·달력을 계산했고,
- `stats.school_days_in_month()` 도 같은 날짜를 목표 달성률의 분모에서 빼고 있었습니다.

없던 것은 **올리는 화면**과 **구분(시험·방학…)** 이었습니다. 그래서 새 표를 만들지 않고, 기존 표에 `kind` 열 하나를 더하는 쪽으로 계획했습니다.

④는 처음부터 만들어야 했습니다. 로그인 문지기(`server.Guard`)는 쿠키만 보고 접속 위치는 보지 않았습니다.

## 3. 사용자에게 물은 것과 결정

계획을 설명하면서 사용자만 정할 수 있는 것을 물었습니다.

| 질문 | 결정 |
|---|---|
| 시험 기간은 '쉬는 날' 인가, 표시만 하나? | **표시하고, 앱을 쓰지 않는 날에도 포함** (목표 달성률 분모·연속일·미접속에서 뺌) |
| 교사·관리자도 학교 안에서만? | **관리자는 어디서나.** 교사는 필요할 때만 → 방식은 **관리자가 기한을 정해 허락** (교사 스스로 켜는 방식은 고르지 않음) |

시험 기간을 '쉬는 날' 로 치면 구분과 관계없이 모든 날을 `is_school_day` 에서 빼면 됩니다. 구분은 통계 화면에 '시험 4일' 처럼 **보여 주는 데만** 씁니다. 결과적으로 계산 코드(`is_school_day`, `school_days_in_month`)는 한 줄도 바꾸지 않았습니다.

## 4. DB: 010 한 파일

```sql
alter table calendar_exceptions add column if not exists kind text not null default 'holiday';
alter table calendar_exceptions drop constraint if exists calendar_exceptions_kind_check;
alter table calendar_exceptions add constraint calendar_exceptions_kind_check
  check (kind in ('holiday', 'vacation', 'exam', 'event'));

create table if not exists remote_access (
  email       text primary key references allowed_users(email) on delete cascade,
  until       timestamptz not null,                    -- 이 시각까지 학교 밖 접속 허락
  granted_by  uuid,                                    -- 허락한 관리자 id
  granted_at  timestamptz not null default now()
);
```

- `default 'holiday'`: 010 전에 들어 있던 날(추석·한글날 등)은 자동으로 '휴일' 이 됩니다.
- `remote_access.email` 이 명단(`allowed_users`)을 참조하고 `on delete cascade` 입니다. 학년도 전환(13-2)의 파기 함수를 고치지 않아도, 명단에서 교사가 지워지면 허락도 함께 지워집니다.
- 앱은 010 을 실행하기 전에도 멈추지 않습니다. `calendar_rows()` 는 `kind` 열을 못 읽으면 `title` 만 읽어 모두 '휴일' 로 돌려주고, 화면은 "010 SQL 을 실행해 주세요" 라고 안내합니다.

```python
    def calendar_rows(self) -> list[dict]:
        """[{exception_date, title, kind}] 날짜순. 010 전(kind 열 없음)이면 모두 holiday 로 본다."""
        try:
            rows = self.get_all("calendar_exceptions?select=exception_date,title,kind&order=exception_date.asc")
        except StoreError:
            rows = self.get_all("calendar_exceptions?select=exception_date,title&order=exception_date.asc")
        return [{"exception_date": str(r["exception_date"])[:10], "title": r.get("title") or "",
                 "kind": r.get("kind") or "holiday"} for r in rows]
```

## 5. ③ 학사 일정 화면

명단 업로드(13-2)와 같은 **미리보기 → 저장** 두 단계로 만들었습니다. CSV 는 `시작일,종료일,구분,이름` 이고, 한 줄의 기간을 날짜마다 한 행으로 펼쳐 저장합니다.

```python
        d = start
        while d <= end:
            by[d.isoformat()] = {"exception_date": d.isoformat(), "kind": kind, "title": title or KIND_KO[kind]}
            d += timedelta(days=1)
```

- 같은 날이 두 줄에 나오면 사전(`by`)에 나중에 넣은 값이 남으므로 **아래 줄이 이깁니다.** 겨울방학 기간 안에 성탄절을 따로 적는 경우입니다.
- 틀린 줄이 하나라도 있으면 행 번호와 이유를 모두 보여 주고 **아무것도 저장하지 않습니다.** 일부만 들어가면 어디까지 들어갔는지 알기 어렵기 때문입니다.
- 엑셀 기본 저장(CP949)도 받도록 명단과 같은 `roster.decode_csv()` 를 그대로 썼습니다.

통계 화면(`/admin/stats`)에는 달마다 '앱을 쓰는 날' 과 구분별 날 수를 보여 주는 표를 더했습니다. 토·일은 원래 빠지는 날이라 평일만 셉니다.

```python
def month_summary(rows: list[dict], months: list[str]) -> dict[str, dict[str, int]]:
    """{'2026-10': {'exam': 4, ...}} — 달마다 앱을 쓰지 않는 평일 수를 구분별로 (토·일은 원래 쉬는 날이라 세지 않음)."""
    out: dict[str, dict[str, int]] = {m: {} for m in months}
    for r in rows:
        m = r["exception_date"][:7]
        if m in out and date.fromisoformat(r["exception_date"]).weekday() < 5:
            out[m][r["kind"]] = out[m].get(r["kind"], 0) + 1
    return out
```

## 6. ④ 학교 와이파이 제한

### 설계

- 학교 공인 IP 를 Space 비밀 `ALLOWED_NETWORKS` 에 적습니다. 비어 있으면 기능이 꺼져 예전과 똑같이 동작합니다.
- 로그인 문지기(`Guard`) 옆에 문지기를 하나 더 둡니다(`NetworkGuard`). 로그인이 필요한 경로(`/app`, `/me`, `/teacher`, `/admin`)에서 쿠키의 역할과 접속 IP 를 보고 막습니다.
- 로그인 화면은 막지 않습니다. 관리자는 학교 밖에서도 로그인해야 하는데, 로그인하기 전에는 누가 관리자인지 알 수 없기 때문입니다.

### 개발 중에 찾은 문제: 맨 왼쪽 주소는 위조할 수 있다

Hugging Face 에서는 앱 앞에 프록시가 있어, 학생의 주소를 `X-Forwarded-For` 목록으로 받습니다. 서버 실행 코드(`app/server.py`)에는 이미 이런 설정이 있었습니다.

```python
    uvicorn.run(create_app(), ..., proxy_headers=True, forwarded_allow_ips="*")
```

https 주소를 바르게 알아보려고 넣은 설정입니다. 그런데 설치된 uvicorn 0.54 의 소스를 열어 보니, 모든 프록시를 믿는(`"*"`) 경우에는 목록의 **맨 왼쪽** 값을 접속 주소로 씁니다.

```python
        if self.always_trust:
            return _parse_host_port(x_forwarded_for_hosts[0])
```

맨 왼쪽은 브라우저가 처음 보낸 값이라 **누구나 마음대로 적을 수 있습니다.** 이 값을 믿고 IP 제한을 만들면, 집에서 학교 주소를 적어 보내는 것만으로 통과됩니다. 그래서 uvicorn 이 정한 주소는 쓰지 않고, 프록시가 **오른쪽 끝에 덧붙인 값**을 직접 고르도록 했습니다.

```python
def client_ip(headers, peer: str | None, hops: int = 1) -> str | None:
    """믿을 수 있는 접속 IP. 프록시가 없으면(내 PC) 직접 연결한 주소. 모르면 None(= 학교 밖으로 본다)."""
    chain = forwarded_chain(headers)
    if not chain:
        return peer
    return chain[-hops] if len(chain) >= hops else None
```

Hugging Face 앞에 프록시가 몇 겹인지는 문서로 확인할 수 없었습니다. 그래서 `TRUSTED_PROXY_HOPS`(기본 1)로 바꿀 수 있게 하고, 관리자 화면에 프록시 경로 전체를 보여 주어 학교에서 직접 맞추게 했습니다.

### 안전한 쪽으로 실패하기

| 상황 | 동작 |
|---|---|
| `ALLOWED_NETWORKS` 를 읽지 못함(오타) | 학생·교사 막음, 관리자는 들어와 고칠 수 있음 |
| 프록시 경로가 hops 보다 짧음 | 학교 밖으로 봄 |
| 교사 허락을 DB 에서 못 읽음 | 막음(실패는 기억하지 않음) |

교사 허락은 Gradio 화면이 보내는 많은 요청마다 DB 를 묻지 않도록 60초 동안 기억합니다. 관리자가 허락·취소하면 그 기억을 바로 지웁니다.

## 7. 테스트 먼저

승인을 받은 뒤 테스트 두 파일을 먼저 썼고, 구현 전에 실행해 실패(모듈 없음)를 확인했습니다. 구현 중에 테스트가 잡아 준 것은 세 가지입니다.

- 웹소켓 요청에서 Starlette 의 `Request(scope)` 가 `scope["type"] == "http"` 를 요구해 오류 → 쿠키는 `HTTPConnection(scope)` 로 읽도록 고침.
- `Store.send()` 에 본문 인자를 빠뜨린 DELETE 두 곳.
- 관리자 화면에서 `IPv4Network` 객체를 글자로 바꾸지 않고 `html.escape` 에 넘긴 곳.

```
python -m unittest discover -s tests
Ran 433 tests ... OK
```

새 테스트 48개를 포함해 학교 저장소 433개가 통과했고, 실습 압축파일을 다시 만들어(파일 162개) 풀어서 424개가 통과했습니다. 체험 모드 서버를 `ALLOWED_NETWORKS=203.0.113.0/24` 로 띄워 학생·교사·관리자 × 학교 안·밖을 확인했습니다(학생·교사 밖 403, 관리자 200).

같은 날 문서도 고쳤습니다. 연수 문서와 2권은 "SQL 001~009" 를 "001~010" 으로 바꿨습니다.

## 8. 운영 반영과 공인 IP 확인

운영 반영은 사용자가 합니다: Supabase 에 010 실행 → 커밋·`deploy_hf.ps1` → Space 비밀 `ALLOWED_NETWORKS` → 학교 와이파이에서 `/admin/network` 가 '학교 안' 인지 확인.

공인 IP 를 처음 확인했을 때, 휴대폰으로 `ipinfo.io` 를 열어 나온 주소는 **이동통신사(LTE) 대역**이었습니다. 휴대폰이 학교 와이파이가 아니라 모바일 데이터로 접속하고 있었던 것입니다. 이 주소를 넣었다면 같은 통신사를 쓰는 전국의 휴대폰이 '학교 안' 으로 보였을 것입니다. 확인 방법을 이렇게 정리했습니다.

1. 휴대폰 **모바일 데이터를 끄고**(VPN·비공개 릴레이도 끔) 학교 와이파이에 연결한다.
2. `https://ipinfo.io/json` 의 `org` 가 학교 회선인지 본다(이동통신망이면 다시).
3. 최종 확인은 배포된 앱의 `/admin/network` '내 접속 IP' 로 한다. 앱이 실제로 보는 주소이기 때문이다.

마침 기말고사 기간이라 학교 와이파이가 꺼져 있어, 실제 설정은 시험이 끝난 뒤로 미뤘습니다.

## 핵심 설명

- **있는 것을 넓힌다.** 쉬는 날 계산은 이미 한 곳(`is_school_day`)에 모여 있었으므로, 구분 열 하나와 올리는 화면만 더해 통계·연속일·미접속이 한꺼번에 바뀌었습니다.
- **보안 기능은 믿는 값부터 의심한다.** 접속 IP 처럼 "누가 적은 값인가" 가 중요한 정보는 라이브러리 기본값을 그대로 믿지 말고 소스를 확인합니다.
- **사람이 정할 것은 묻는다.** 시험 기간을 어떻게 셀지, 교사에게 얼마나 열어 줄지는 학교 정책이라 코드가 정하지 않았습니다.
