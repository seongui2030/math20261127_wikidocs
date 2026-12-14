11장의 **test** 환경은 내 PC 하나에서 돌았습니다. 이 장은 학생이 실제로 쓰는 **production**(운영) 환경입니다. 앱은 Hugging Face Space 에서 돌고, 명단·풀이 기록·문항은 Supabase 데이터베이스에, 문항 그림은 Supabase Storage 에 있습니다. 내 PC 는 준비하고 올리는 곳이 됩니다.

## 이 장에서 배울 것

- Supabase 에 표와 권한 만들기(SQL 001~011)
- 문항 적재(06)와 퇴역(07)
- Storage 에 그림 올리고 확인하기
- Hugging Face Space 만들기·변수
- `deploy_hf.ps1` 로 배포하고 Logs 로 문제 찾기

## 다룰 소스코드

앱 저장소(`math20261127`) 기준 경로입니다.

- `DEPLOY.md` — 처음 배포할 때 쓴 안내(2절 변수 표, 4절 Redirect URL, 6절 학생에게 보일 문제)
- 각 쪽에서: `db/*.sql`, `scripts/06_load_supabase.py`, `scripts/07_retire_missing.py`, `scripts/19_check_storage.py`, `Dockerfile`, `scripts/deploy_hf.ps1`


## 1. 한눈에 보기

```text
 내 PC (준비하고 올리는 곳)                        인터넷 (학생이 쓰는 곳)
 ─────────────────────────                        ─────────────────────────
 db\001~011.sql ──(SQL Editor 에 붙여 넣기)──────▶ Supabase Database  표·권한·트리거        12-1
 data\…\*.jsonl ──(06 적재 · 07 퇴역)─────────────▶ Supabase Database  questions             12-2
 data\…\figures\*.png ──(Storage 화면에 올리기)───▶ Supabase Storage   figures 버킷          12-3
 Space Settings ──(Secrets·Variables 입력)───────▶ Hugging Face Space 환경변수              12-4
 git main ──(deploy_hf.ps1)───────────────────────▶ Hugging Face Space Docker 로 빌드·실행   12-5
                                                         │
                         학생 휴대폰 ──https──▶ Space(app.server) ──secret 키──▶ Supabase
```

- 학생 휴대폰은 **Space 하고만** 통신합니다. Supabase 에 직접 접속하지 않습니다. 그래서 정답·해설이 든 표와 학생 명단을 secret 키를 가진 서버만 읽게 할 수 있습니다(12-1 의 RLS).
- 화살표마다 **올리는 사람은 사람**입니다. SQL 실행, 문항 적재, 그림 업로드, Space 변수 입력, 배포 모두 관리자(선생님)가 직접 하고, AI 코딩 도구는 명령을 준비하고 설명만 했습니다(11장 첫 쪽의 작업 순서).

## 2. 순서와 그 까닭

| 순서 | 할 일 | 쪽 | 먼저 해야 하는 까닭 |
|---|---|---|---|
| 1 | SQL 001~011 실행 | 12-1 | 표가 있어야 명단·문항을 넣을 수 있음 |
| 2 | 허용 명단 올리기 | 10-3 | 명단을 넣기 **전에** 로그인하면 관리자도 거절됨(003) |
| 3 | 그림 올리기 | 12-3 | 문항보다 그림이 **먼저**. 반대면 "그림이 안 나와요" 신고 |
| 4 | 문항 적재 | 12-2 | `--dry-run` 으로 먼저 확인 |
| 5 | Space 만들기·변수 | 12-4 | Secret·Variable 이 있어야 서버가 켜짐(11-2 의 `[중단]`) |
| 6 | 배포·확인 | 12-5 | Logs 의 `Uvicorn running` → `/healthz` → 역할별 로그인 |
| 7 | Supabase 에 Space 주소 허용 | 12-4 | Redirect URL 이 없으면 로그인 뒤 돌아오지 못함 |

내 PC 에서 로그인까지 시험(11-2)을 마쳤다면 1·2 는 이미 끝난 상태입니다.

## 3. 비밀 값은 어디에

| 값 | 내 PC (11-2) | Space | 공개 여부 |
|---|---|---|---|
| `SUPABASE_SERVICE_KEY` | PowerShell 창 | **Secret** | 절대 공개 안 됨 |
| `APP_SECRET` | PowerShell 창 | **Secret** (내 PC 와 달라도 됨) | 절대 공개 안 됨 |
| `NEIS_KEY` (선택) | PowerShell 창 | **Secret** | 공개 안 됨 |
| `ALLOWED_NETWORKS` (선택) | — | **Secret** | 학교 IP 라서 공개 안 함 |
| `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY` | PowerShell 창 | Variable | 공개돼도 됨 |
| `BASE_URL`, `FIGURE_BASE_URL`, `STUDENT_POOL`, `NEIS_SCHOOL` | PowerShell 창 | Variable | 공개돼도 됨 |

Space 를 **Public** 으로 만들어도 공개되는 것은 프로그램 코드뿐입니다. 명단·풀이 기록·키는 Supabase 와 Secret 에만 있습니다(12-4).

## 4. `DEPLOY.md` 와 이 장의 관계

`DEPLOY.md` 는 첫 운영(11월 말)을 앞두고 쓴 안내입니다. 변수 표(2절), Supabase 주소 허용(4절), 학생에게 보일 문제(6절), 월요일 아침 체크리스트(7절)는 지금도 그대로 씁니다. 다만 그 뒤에 바뀐 두 가지는 이 장을 따릅니다.

| `DEPLOY.md` | 지금 | 쪽 |
|---|---|---|
| `git push space main` 으로 보내기 | `scripts\deploy_hf.ps1` 로 보내기(그림 파일 없이 커밋 하나로) | 12-5 |
| `Ran 76 tests` | `Ran 482 tests` (12-11) | 11-3 |

문서가 코드보다 늦게 따라오는 일은 흔합니다. 그래서 이 책은 **문서보다 코드와 실제 실행 결과**를 기준으로 썼습니다.

## 이 장의 구성

- [12-1. Supabase SQL 001~011 실행하기](12-1-supabase-sql.md)
- [12-2. 문항 적재와 퇴역: 06·07](12-2-load-questions.md)
- [12-3. Storage 에 그림 올리기](12-3-storage.md)
- [12-4. Hugging Face Space 만들기와 변수](12-4-hf-space.md)
- [12-5. deploy_hf.ps1 로 배포하고 Logs 로 문제 찾기](12-5-deploy-logs.md)

## 핵심 설명

- **test 와 production 은 같은 코드, 다른 환경변수.** 내 PC 에서 11-2 로 확인한 `app.server` 가 Space 에서 그대로 돕니다. 달라지는 것은 `BASE_URL` 등 환경변수와, 그 값을 넣는 곳(PowerShell 창 ↔ Space Settings)뿐입니다.
- **학생은 서버하고만.** 학생 기기는 Supabase 에 직접 닿지 않으므로, DB 의 모든 표를 secret 키를 가진 서버만 읽게 잠글 수 있습니다.
- **순서가 곧 안전장치.** 표 → 명단 → 그림 → 문항 → Space → 배포. 앞 단계를 빼먹으면 뒤 단계가 실패하거나, 학생에게 빈 그림이 보입니다.
- **외부에 쓰는 일은 사람이.** Supabase·Storage·Space·GitHub 에 쓰는 작업은 관리자가 직접 하고, 그 전에 `--dry-run`·읽기 전용 확인 도구로 결과를 먼저 봅니다.

## 2권에서 더 보기

- 2권 08장 "내 학교에 배포하기": 같은 순서를 화면 단위로 따라 합니다(08-1 SQL, 08-2 명단, 08-3 구글, 08-4 내 PC 로그인, 08-5 문항·그림, 08-6 Space).
