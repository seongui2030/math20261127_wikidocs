**Hugging Face Space** 는 머신러닝 데모를 올리는 무료 웹 호스팅입니다. 이 앱은 Space 의 **Docker** 방식을 써서, 내 PC 에서 11-2 로 확인한 `python -m app.server` 를 그대로 인터넷에 띄웁니다. 이 쪽은 Space 를 만들고, 키와 설정을 넣고, Supabase 에 새 주소를 허용하는 절차입니다. 코드를 보내는 배포는 12-5 입니다.

## 이 장에서 배울 것

- Docker Space 만들기와 공개 범위(Public 인 까닭)
- Secret 과 Variable 의 차이, 무엇을 어디에 넣나
- `Dockerfile` 이 하는 일: `app` 과 `configs` 만 복사
- Supabase URL Configuration 에 Space 주소 허용

## 다룰 소스코드

앱 저장소(`math20261127`) 기준 경로입니다.

- `Dockerfile` — 실행 이미지(`useradd`, `COPY --chown=user app`, `CMD … app.server`)
- `README.md` 의 머리 부분 — Space 설정(`sdk: docker`, `app_port: 7860`)
- `DEPLOY.md` — 2절 변수 표, 4절 Redirect URL, 5절 접속 확인


## 1. Space 만들기

https://huggingface.co/new-space 에서:

| 항목 | 고를 것 | 까닭 |
|---|---|---|
| Space name | 예: `math-tutor` | 주소가 `https://〈아이디〉-math-tutor.hf.space` 가 됨 |
| SDK | **Docker → Blank** | 우리 `Dockerfile` 로 직접 빌드 |
| Hardware | **CPU basic(무료)** | 문항 고르기·채점은 가벼운 계산 |
| Visibility | **Public** | Private 이면 학생이 Hugging Face 계정이 있어야 열림 |

**Public 이어도 괜찮은 까닭**: 공개되는 것은 Space 저장소의 **프로그램 코드**뿐입니다. 학생 명단·풀이 기록·문항은 Supabase 에, 키는 Secret 에 있고, 앱은 허용 명단으로 로그인한 사람만 들어갑니다(10장). 반대로 말하면 **코드에 키나 학생 정보를 절대 넣지 않아야** Public 으로 둘 수 있습니다(12-5 의 배포 전 검사).

### 1-1. 저장소 첫 머리: Space 설정

Space 는 저장소의 `README.md` 맨 위(`---` 사이)를 설정으로 읽습니다.

```yaml
---
title: Math AI Tutor
colorFrom: indigo
colorTo: blue
sdk: docker
app_port: 7860
pinned: false
---
```

`sdk: docker` 는 `Dockerfile` 로 빌드하라는 뜻이고, `app_port: 7860` 은 컨테이너 안에서 앱이 기다리는 포트입니다. 이 포트와 `Dockerfile` 의 `PORT=7860` 이 같아야 Space 가 앱을 찾습니다.


## 2. `Dockerfile`: 무엇을 어떻게 실행하나

```dockerfile
FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 \
    HOST=0.0.0.0 PORT=7860 TUTOR_AUTH=on DATA_SOURCE=supabase

# 허깅페이스 Space 는 일반 사용자(uid 1000)로 실행합니다
RUN useradd -m -u 1000 user
USER user
ENV PATH="/home/user/.local/bin:$PATH"
WORKDIR /home/user/app

COPY --chown=user requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && pip install --no-cache-dir -r requirements.txt

COPY --chown=user app ./app
COPY --chown=user configs ./configs

EXPOSE 7860
CMD ["python", "-m", "app.server"]
```

| 줄 | 하는 일 |
|---|---|
| `FROM python:3.11-slim` | 파이썬 3.11 이 든 작은 리눅스에서 시작 (내 PC 는 3.12 여도 됨) |
| `PYTHONUNBUFFERED=1` | `print` 가 바로 Logs 에 나오게 (`[로그인 거절]` 등을 즉시 봄) |
| `HOST=0.0.0.0` | 컨테이너 밖(Space 의 프록시)에서 들어오는 접속을 받음. 내 PC 기본 `127.0.0.1` 과 다름(11-2 3-3) |
| `DATA_SOURCE=supabase` | 문항을 **DB 에서** 읽음. 내 PC 기본은 `local`(파일) |
| `TUTOR_AUTH=on` | 로그인 모드. `create_app` 도 켜지만(11-2 3-2) 이미지에도 적어 둠 |
| `useradd … USER user` | 관리자(root)가 아닌 일반 사용자로 실행. Space 의 규칙이자, 앱이 뚫려도 할 수 있는 일을 줄임 |
| `COPY requirements.txt` 먼저, `pip install` | 코드만 바뀌면 설치 단계를 다시 하지 않음(Docker 층 캐시) → 빌드가 빨라짐 |
| `COPY app`, `COPY configs` | **이 두 폴더만** 이미지에 넣음 |
| `CMD … app.server` | 11-2 와 같은 명령으로 시작 |

### 2-1. `app` 과 `configs` 만 복사하는 까닭

저장소에는 `data\`(문항 원본·그림), `scripts\`(적재 도구), `tests\`, `docs\` 도 있지만 이미지에 넣지 않습니다.

- **문항은 DB 에서** 읽고(`DATA_SOURCE=supabase`), **그림은 Storage 에서** 받습니다(`FIGURE_BASE_URL`). 서버에 파일로 둘 필요가 없습니다.
- `data\` 는 `.gitignore` 로 GitHub·Space 에 아예 올라가지 않습니다. AI Hub·EBSi 원본을 공개 저장소에 두면 이용 조건 위반입니다.
- 이미지가 작을수록 빌드와 재시작이 빠릅니다.

`configs\` 는 단원·영역 이름 같은 **설정**(YAML)이라 함께 넣습니다.

### 2-2. 패키지 버전 고정

```text
# 수학 AI 튜터 — 내 PC 에서 시험한 버전으로 고정 (허깅페이스 Docker 가 이 파일로 설치합니다)
gradio==6.32.0
fastapi==0.165.0
starlette==1.10.0
uvicorn==0.54.0
PyYAML==6.0.4
sympy==1.14.0
```

`==` 로 고정하면 Space 가 빌드할 때마다 **내 PC 에서 테스트한 것과 같은 버전**을 설치합니다. `>=` 로 두면 어느 날 새 버전이 나와 Space 만 갑자기 달라질 수 있습니다. 그림을 다루는 Pillow 는 gradio 가 함께 설치하므로 따로 적지 않았습니다.


## 3. Secret 과 Variable

Space → **Settings → Variables and secrets**. 두 칸은 이렇게 다릅니다.

| | Secret | Variable |
|---|---|---|
| 넣은 뒤 다시 보기 | **안 됨**(값이 가려짐) | 됨 |
| 저장소를 복제(Duplicate)한 사람에게 | 넘어가지 않음 | 넘어감 |
| 넣을 것 | 알려지면 안 되는 값 | 알려져도 되는 설정 |

앱 코드는 둘을 구별하지 않습니다. 둘 다 컨테이너 안의 **환경변수**가 되어 `os.environ.get(…)` 으로 읽힙니다. 11-2 에서 PowerShell 창에 넣던 값을 여기에 넣는 것입니다.

| 종류 | 이름 | 값 |
|---|---|---|
| Secret | `SUPABASE_SERVICE_KEY` | Supabase 의 secret key (`sb_secret_…`) |
| Secret | `APP_SECRET` | **새로** 만든 24자 이상 무작위 문자열 |
| Variable | `SUPABASE_URL` | `https://〈프로젝트〉.supabase.co` |
| Variable | `SUPABASE_PUBLISHABLE_KEY` | `sb_publishable_…` |
| Variable | `BASE_URL` | `https://〈아이디〉-〈space이름〉.hf.space` (끝에 `/` 없이) |
| Variable | `FIGURE_BASE_URL` | `https://〈프로젝트〉.supabase.co/storage/v1/object/public/figures` (12-3) |
| Variable | `SUPABASE_EBSI_COLUMNS` | `on` (005 를 실행했고 그림 여러 장 문항이 있을 때) |
| Variable | `STUDENT_POOL` | `draft` 또는 비움 (12-2 5절) |
| Variable (선택) | `NEIS_SCHOOL` | `시도교육청코드:학교코드` (오늘 점심 카드·나이스 학사일정, 15-7·15-8) |
| Secret (선택) | `NEIS_KEY` | 나이스 교육정보 개방포털 인증키 (학사일정 불러오기에 필수) |
| Secret (선택) | `ALLOWED_NETWORKS` | 학교 공인 IP (학교 와이파이에서만 열기, 13-4) |
| Variable (선택) | `TRUSTED_PROXY_HOPS` | 앱 앞의 프록시 수 (기본 1, 13-4) |
| Secret (선택) | `REPORT_NOTIFY_URL`, `REPORT_NOTIFY_TOKEN` | 오류 신고 메일 알림 |

무작위 문자열은 이렇게 만듭니다.

```powershell
python -c "import secrets; print(secrets.token_urlsafe(40))"
```

- **`APP_SECRET` 은 내 PC 것과 달라도 됩니다.** 로그인 쿠키에 서명하는 값이라, 서버마다 달라야 오히려 안전합니다. 바꾸면 그 서버의 모든 사람이 다시 로그인합니다.
- **`ALLOWED_NETWORKS` 를 Secret 에 넣는 까닭**: 키는 아니지만 학교의 공인 IP 라서, 공개 저장소를 복제한 사람에게 넘어가지 않게 합니다.
- 전체 환경변수 표(서버 기본값, 체험 모드 포함)는 01-5 에 있습니다.

값을 넣거나 바꾸면 Space 가 **다시 시작**되면서 적용됩니다. 앱은 시작할 때 환경변수를 읽기 때문입니다. 저장한 뒤에도 Logs 에 새 시작 기록이 없으면 Settings → **Restart** 를 누릅니다.


## 4. Supabase 에 Space 주소 허용

Supabase → **Authentication → URL Configuration**.

| 칸 | 넣을 값 |
|---|---|
| Site URL | `https://〈아이디〉-〈space이름〉.hf.space` |
| Redirect URLs (추가) | `https://〈아이디〉-〈space이름〉.hf.space/**` |

- 11-2 에서 넣은 `http://localhost:7860/auth/callback` 은 **지우지 않습니다.** 내 PC 에서 계속 시험할 수 있어야 합니다.
- `/**` 는 그 주소 아래 모든 경로를 허용한다는 뜻입니다. 앱이 실제로 쓰는 것은 `/auth/callback` 하나입니다.
- 구글 클라우드 설정은 바꿀 것이 없습니다. 구글은 늘 **Supabase 주소**로 돌려보내고, Supabase 가 다시 우리 앱(`redirect_to`)으로 보냅니다(10-1).

이 단계를 빼먹으면 로그인 뒤 우리 앱이 아니라 Site URL 이나 엉뚱한 주소로 가 버립니다(11-2 6절).


## 5. 열 때는 `.hf.space` 주소로 직접

Space 페이지(`huggingface.co/spaces/…`)는 앱을 **액자(iframe)** 안에 보여 줍니다. 그 안에서는 구글이 로그인 화면을 막고, 브라우저가 로그인 쿠키를 막습니다. 그래서 학생에게는 반드시 **`https://〈아이디〉-〈space이름〉.hf.space`** 주소를 알려 줍니다(태블릿 홈 화면에 추가 권장). 액자 안에서 열렸을 때를 대비해, 로그인 버튼은 누르면 액자를 벗어나 전체 창으로 이동합니다.

```python
        return page('<h1>\U0001F9EE 수학 AI 튜터</h1><p>안녕! 학교에서 등록한<br><b>구글 계정</b>으로 들어와.</p>'
                    '<a class="btn" target="_top" href="/login/start">Google로 로그인</a>'
```

`target="_top"` 이 "액자를 벗어나 맨 위 창에서 열기" 입니다(10-2).

## 핵심 설명

- **같은 명령, 다른 곳.** Space 는 `Dockerfile` 대로 `python -m app.server` 를 실행합니다. 내 PC 의 11-2 와 다른 것은 `HOST`·`DATA_SOURCE` 기본값과 환경변수를 넣는 곳뿐입니다.
- **코드만 공개, 데이터와 키는 따로.** `Dockerfile` 은 `app`·`configs` 만 담고, 문항은 DB, 그림은 Storage, 키는 Secret 에 있습니다. 그래서 Public Space 로 둘 수 있습니다.
- **Secret 은 다시 볼 수 없다.** 키는 비밀번호 관리자에 따로 보관하고, 바꿀 때는 새로 넣습니다.
- **버전을 고정한다.** `requirements.txt` 의 `==` 로 내 PC 에서 테스트한 버전이 그대로 설치됩니다.
- **주소 세 곳을 맞춘다.** `BASE_URL`(Space 변수) = 학생이 여는 주소 = Supabase Redirect URL.

## 직접 해 보기

1. Space 를 만들고 3절의 필수 값 5개(`SUPABASE_SERVICE_KEY`, `APP_SECRET`, `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY`, `BASE_URL`)를 넣습니다.
2. `BASE_URL` 을 일부러 비운 채 배포(12-5)하면 무슨 일이 생길지 예상해 봅니다. (힌트: `from_env` 의 기본값은? 그 주소로 로그인이 돌아가면?)
3. 4절의 Redirect URLs 를 넣기 전과 뒤에 로그인해 보고, 돌아가는 주소가 어떻게 다른지 비교합니다.

## 2권에서 더 보기

- 2권 08-6 "Hugging Face Space 배포": Space 만들기 화면과 변수 입력, 첫 배포까지.
