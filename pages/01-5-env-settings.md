앱은 **환경변수**로 동작을 바꿉니다. 같은 코드가 내 PC 에서는 체험 모드로, 학교 서버(Hugging Face Space)에서는 구글 로그인과 Supabase 로 돌아가는 것도 환경변수 덕분입니다. 이 쪽은 실습과 배포에서 만나는 설정을 한곳에 모은 **참고표**입니다. 처음에는 훑어보기만 하고, 10~12장에서 로그인·배포를 할 때 다시 돌아와 쓰면 됩니다. 계정을 만드는 방법은 01-3 에 있습니다.

## 이 장에서 배울 것

- 설정을 넣는 곳(내 PC PowerShell 창, Hugging Face Space, Dockerfile, 각 서비스 대시보드)
- 환경변수마다 값의 모양, 넣는 곳, 코드에서 읽는 곳, 쓰임
- 비밀 값(Secret)과 공개해도 되는 값(Variable)의 구분

## 1. 설정 파일·설정 화면 목록

| 설정 위치 | 무엇을 정하나 | 언제 | 비밀 값이 들어가나 |
|---|---|---|---|
| 내 PC PowerShell 창 (`$env:이름 = "값"`) | 실습·운영 작업 때 쓰는 환경변수 | 06 적재, 08 명단, 로컬 로그인 시험(11-2) | 예 — **창을 닫으면 사라짐**(가장 안전) |
| Hugging Face Space → Settings → Variables and secrets | 학교 서버의 환경변수 | 배포(12-4) | 예 — Secret 칸에만 |
| `Dockerfile` (저장소 안) | 서버의 기본값: `HOST=0.0.0.0`, `PORT=7860`, `TUTOR_AUTH=on`, `DATA_SOURCE=supabase` | 이미 들어 있음 | 아니요 (GitHub 에 올라감) |
| `.env.example` (저장소 안) | 환경변수 **이름** 목록과 설명 | 참고용 | 아니요 — 값은 쓰지 않음 |
| `requirements.txt` | 파이썬 패키지와 버전 | 설치(01-2) | 아니요 |
| `configs/curriculum_units.yaml`, `configs/*_unit_map.csv` | 영역·단원, 성취기준 → 단원 대응 | 단원을 바꿀 때(6장) | 아니요 |
| Supabase 대시보드 → Project Settings → API Keys | 프로젝트 주소, publishable·secret 키 | 01-3, 12-1 | 예 — secret 키 |
| Supabase → Authentication → Sign In / Providers, URL Configuration | 구글 로그인, 돌아올 주소 | 10-1, 12-4 | 예 — 구글 Client secret |
| Supabase → Storage → `figures` 버킷 | 문항 그림 (공개 버킷) | 12-3 | 아니요 |
| Google Cloud Console → Clients | OAuth 클라이언트(복귀 주소 = Supabase) | 01-3, 10-1 | 예 — Client secret (Supabase 에만 입력) |
| AI Hub 마이페이지 | 데이터 내려받기용 API 키 | 03-1 | 예 |
| `.gitignore` (저장소 안) | GitHub 에 올리지 않을 것(명단·데이터·키 파일) | 이미 들어 있음 | 아니요 |

## 2. 환경변수 표

**넣는 곳** 칸의 "Variable"·"Secret" 은 Hugging Face Space 설정 화면의 두 칸을 말합니다. Secret 은 넣은 뒤 다시 볼 수 없고 로그에도 찍히지 않습니다.

### 운영 (학교 서버·운영 작업)

| 환경변수 | 값의 예 | 넣는 곳 | 코드에서 읽는 곳 | 쓰임 |
|---|---|---|---|---|
| `SUPABASE_URL` | `https://〈프로젝트〉.supabase.co` | Space Variable / 내 PC 창 | `app/auth.py`, `app/data_source.py`, `scripts/06·07·08·19` | Supabase 프로젝트 주소. DB·로그인·Storage 의 기준 |
| `SUPABASE_PUBLISHABLE_KEY` | `sb_publishable_…` | Space Variable / 내 PC 창 | `app/auth.py` | 구글 로그인 처리(Supabase 인증 API) |
| `SUPABASE_SERVICE_KEY` | `sb_secret_…` | **Space Secret** / 내 PC 창 | `app/auth.py`, `app/data_source.py`, `scripts/06·07·08` | 서버가 DB 를 읽고 쓰는 비밀 키. **절대 공개 금지** |
| `APP_SECRET` | 24자 이상 무작위 | **Space Secret** / 내 PC 창 | `app/auth.py`, `app/server.py`, `app/main.py` | 로그인 쿠키 서명. 바꾸면 모두 다시 로그인 |
| `BASE_URL` | `https://〈아이디〉-〈space이름〉.hf.space` (내 PC: `http://localhost:7860`) | Space Variable / 내 PC 창 | `app/auth.py`, `app/demo.py` | 이 앱의 주소. 로그인 복귀 주소와 같아야 함 |
| `STUDENT_POOL` | `draft` 또는 비움 | Space Variable / 내 PC 창 | `app/main.py` | `draft` 면 검수 전 문항도 학생에게 보임 |
| `FIGURE_BASE_URL` | `https://〈프로젝트〉.supabase.co/storage/v1/object/public/figures` | Space Variable | `app/images.py`, `scripts/19_check_storage.py` | 문항·해설 그림을 가져올 주소. 비우면 내 PC 폴더에서 찾음 |
| `SUPABASE_EBSI_COLUMNS` | `on` | Space Variable | `app/data_source.py` | db/005 를 실행한 DB 에서 그림 여러 장 열(`figure_paths`)도 읽기 |
| `REPORT_NOTIFY_URL` | `https://script.google.com/macros/s/…/exec` | Space Secret (선택) | `app/reports.py` | 오류 신고 메일 알림(Apps Script). 없으면 알림만 건너뜀 |
| `REPORT_NOTIFY_TOKEN` | 긴 무작위 문자열 | Space Secret (선택) | `app/reports.py` | 위 알림의 확인용 값(Apps Script 와 같은 값) |
| `NEIS_SCHOOL` | `X00:0000000` (시도교육청코드:학교코드) | Space Variable (선택) | `app/meal.py`, `app/neis_schedule.py` | 오늘 점심 카드·나이스 학사일정의 학교. 비우면 둘 다 꺼짐(15-7·15-8) |
| `NEIS_KEY` | 나이스 교육정보 개방포털 인증키 | Space Secret (선택) | `app/meal.py`, `app/school_calendar.py` | 학사일정 불러오기에 필수, 급식 카드는 없어도 됨 |
| `ALLOWED_NETWORKS` | `203.0.113.0/24, 198.51.100.7` | Space Secret (선택) | `app/network.py` | 학교 공인 IP. 있으면 학교 와이파이에서만 열림(13-4). 없으면 제한 꺼짐 |
| `TRUSTED_PROXY_HOPS` | `1` (기본) | Space Variable (선택) | `app/network.py` | 앱 앞의 프록시 수. `/admin/network` 의 '내 접속 IP' 로 확인 |

### 서버 기본값 (보통 바꾸지 않음)

| 환경변수 | 값 | 넣는 곳 | 코드에서 읽는 곳 | 쓰임 |
|---|---|---|---|---|
| `DATA_SOURCE` | `supabase` (서버) / `local` (내 PC 기본) | `Dockerfile` | `app/data_source.py` | 문항을 DB 에서 읽을지, 내 PC 파일에서 읽을지 |
| `TUTOR_AUTH` | `on` | `Dockerfile` (서버 실행 시 자동) | `app/main.py`, `app/server.py` | 로그인 모드로 화면 만들기 |
| `HOST` | `0.0.0.0` (서버) / `127.0.0.1` (내 PC 기본) | `Dockerfile` | `app/server.py`, `app/main.py` | 접속을 받을 주소 |
| `PORT` | `7860` | `Dockerfile` / 내 PC 창 | `app/server.py`, `app/main.py` | 포트 번호 |
| `CONCURRENCY` | `30` (기본) | Space Variable (선택) | `app/main.py` | 동시에 처리할 풀이 요청 수 |

### 실습·체험 (내 PC)

| 환경변수 | 값의 예 | 넣는 곳 | 코드에서 읽는 곳 | 쓰임 |
|---|---|---|---|---|
| `DEMO` | `on` | 내 PC 창 (`scripts\demo.ps1` 이 대신 넣음, 2권 2장) | `app/demo.py`, `app/dashboards.py` | 체험 모드. **운영 키가 있으면 거부**(안전장치) |
| `DEMO_DB` | `practice_data\demo_school\db.json` | 내 PC 창 (선택) | `app/demo.py` | 다른 가상 학교 파일을 쓸 때 |
| `LOCAL_QUESTIONS` | `practice_data\norm\aihub_A_fixed.jsonl,…` | 내 PC 창 (선택) | `app/data_source.py`, `app/demo.py` | 내 PC 에서 읽을 문항 파일(쉼표로 여러 개) |
| `TEACHER_PASSWORD` | 아무 비밀번호 | 내 PC 창 (선택) | `app/main.py` | `python -m app.main` 을 비밀번호로 잠글 때(개발용) |
| `AIHUB_APIKEY` | AI Hub API 키 | Git Bash 창 (`export`) | `aihubshell` (AI Hub 제공 스크립트) | AI Hub 데이터 내려받기(03-1) |

## 3. 넣는 방법

내 PC (PowerShell, 그 창에서만 유효):

```powershell
$env:SUPABASE_URL = "https://〈프로젝트〉.supabase.co"
Get-ChildItem Env:SUPABASE*            # 들어 있는지 확인 (값이 화면에 보이므로 화면 공유 중에는 쓰지 않기)
Remove-Item Env:SUPABASE_URL           # 이 창에서 지우기
```

Hugging Face Space: Settings → Variables and secrets → **New variable** 또는 **New secret** → 이름과 값 → 저장 → Space 가 다시 시작되며 반영됩니다.

## 핵심 설명

- **비밀 값은 두 곳에만 둡니다**: 내 PC 의 PowerShell 창(창을 닫으면 사라짐)과 Space 의 Secret. 코드·`.env` 파일·GitHub·채팅·스크린숏에는 두지 않습니다.
- 환경변수 이름은 모두 `app/auth.py` 의 `Config.from_env()` 와 각 파일 맨 위 설명에 적혀 있습니다. 설정이 빠지면 서버가 `[중단] 환경변수가 필요합니다: …` 로 무엇이 빠졌는지 알려 주며 멈춥니다(01-3).
- 운영 키가 들어 있는 창에서는 체험 모드가 켜지지 않습니다. 운영 작업 창과 체험 창을 나눠 쓰세요.
- 체험 모드(`DEMO`)와 가상 학교는 교사 연수용으로 나중에 더한 기능입니다. 자세한 실습은 「수학 비서 2권」에 있습니다.
