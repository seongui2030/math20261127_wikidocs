코드를 고쳐 커밋했다고 학생 앱이 바뀌지는 않습니다. Space 에 코드를 **보내야** Space 가 `Dockerfile` 대로 다시 빌드하고 새 코드로 서버를 켭니다. 이 앱은 그 일을 `scripts\deploy_hf.ps1` 한 줄로 합니다. 이 쪽은 그 스크립트가 무엇을 왜 하는지, 그리고 배포 뒤 문제가 생겼을 때 **Logs** 에서 원인을 찾는 방법입니다.

## 이 장에서 배울 것

- 배포 전 점검: 테스트·커밋·비밀 값 검사
- `deploy_hf.ps1`: 커밋된 main 을 그림 없이, 기록 없는 커밋 하나로 Space 에 보내는 까닭
- 빌드 확인: `Uvicorn running on http://0.0.0.0:7860` → `/healthz`
- Logs 의 `[로그인 거절]`·`[조회 실패]`·`[기록 실패]`·`[그림 실패]` 등 진단 줄 읽기
- 배포한 것이 무엇인지 확인하고, 되돌리기

## 다룰 소스코드

앱 저장소(`math20261127`) 기준 경로입니다.

- `scripts/deploy_hf.ps1` — 배포 스크립트 전체(`git checkout --orphan hf-deploy`, `git push $Remote hf-deploy:main --force`)
- `app/images.py` 의 `_load_one` — `[그림 실패]` 로그
- `app/store.py`, `app/server.py`, `app/auth.py` — 나머지 진단 줄


## 1. 배포 전 점검

```powershell
cd D:\math20261127
.\.venv\Scripts\Activate.ps1
python -m unittest discover -s tests                 # 마지막 줄 OK (11-3)
git status --short                                   # data\, *.csv 가 없어야 함
git grep -n -E "sb_secret_[A-Za-z0-9_-]{30,}|eyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}|hf_[A-Za-z0-9]{30,}"   # 나오면 멈춤
git add … ; git commit -m "무엇을 왜 바꿨는지"
```

- **테스트 `OK` 가 아니면 배포하지 않습니다.** 학생이 점심시간에 쓰는 앱이라, 고장 난 채 올라가면 그 시간 전체를 잃습니다.
- **비밀 값 검사**는 키의 **모양**(긴 `sb_secret_…`, JWT, `hf_…` 토큰)을 찾습니다(01-3). Space 는 Public 이라 코드에 들어간 키는 곧 공개된 키입니다. 집필 때 실행하면 아무것도 나오지 않았습니다. 테스트의 가짜 키(`sb_secret_k` 등)는 짧아서 걸리지 않습니다(11-3 4절).
- **커밋까지 해야** 배포할 수 있습니다(2절).

## 2. `deploy_hf.ps1`

```powershell
# Deploy the current main branch to the Hugging Face Space as a snapshot (without binary files).
# Run from the project folder:  powershell -ExecutionPolicy Bypass -File scripts\deploy_hf.ps1
# Only the Space (remote "space") is force-updated. GitHub (origin) is never touched.
param([string]$Remote = "space")

$dirty = git status --porcelain
if ($dirty) {
    Write-Host "There are uncommitted changes. Commit them first (git add . ; git commit -m ...)."
    $dirty
    exit 1
}
$cur = git branch --show-current
if ($cur -ne "main") {
    Write-Host "Switch to main first: git checkout main"
    exit 1
}
if (git branch --list hf-deploy) { git branch -D hf-deploy | Out-Null }

git checkout --orphan hf-deploy | Out-Null
git rm --cached -q -r --ignore-unmatch -- "*.png" "*.jpg" "*.jpeg" "*.gif" "*.ico" "*.zip"
git commit -q -m ("deploy " + (Get-Date -Format "yyyy-MM-dd HH:mm"))
git push $Remote hf-deploy:main --force
$code = $LASTEXITCODE

git checkout -f main | Out-Null
git branch -D hf-deploy | Out-Null

if ($code -ne 0) { Write-Host "Push failed (exit $code)."; exit $code }
Write-Host "Done. Watch the build in the Space > Logs tab."
```

한 줄씩 봅니다.

| 단계 | 줄 | 까닭 |
|---|---|---|
| ① 커밋 안 된 변경이 있으면 멈춤 | `git status --porcelain` | Space 에 간 코드 = git 에 기록된 코드. "배포한 게 뭐였지?" 를 커밋으로 답할 수 있게 |
| ② main 이 아니면 멈춤 | `git branch --show-current` | 시험 중인 가지를 실수로 배포하지 않게 |
| ③ 기록 없는 새 가지 | `git checkout --orphan hf-deploy` | 아래 2-1 |
| ④ 그림·zip 을 뺌 | `git rm --cached … "*.png" …` | Space 의 git 은 바이너리 파일을 일반 커밋으로 받지 않음. 앱 그림은 Storage 에서 읽으니 필요 없음 |
| ⑤ 커밋 하나 | `git commit -m "deploy 날짜 시각"` | Space 쪽 기록에는 배포 시각만 남음 |
| ⑥ Space 에만 강제로 | `git push space hf-deploy:main --force` | Space 의 main 을 이 커밋 하나로 **바꿔치기**. GitHub(`origin`)는 건드리지 않음 |
| ⑦ 돌아와 정리 | `git checkout -f main`, `git branch -D hf-deploy` | 내 저장소는 배포 전과 똑같은 상태 |

### 2-1. 왜 기록 없는 가지(`--orphan`)인가

저장소에는 처음부터 PNG 같은 그림 파일이 몇 개 커밋되어 있습니다(설계 그림·안내물). 보통 가지에서 `git rm --cached` 로 그림을 빼고 커밋해도, **예전 커밋들에는 그림이 그대로** 있습니다. `git push` 는 가지의 기록 전체를 보내므로, 예전 커밋 속 그림 때문에 Space 가 push 를 거절합니다.

`--orphan` 은 **기록이 하나도 없는** 가지를 만들고, 지금 파일들만 담습니다. 그림을 뺀 뒤 커밋하면 기록 전체가 커밋 하나뿐이라 그림이 어디에도 없습니다. 집필 때(12-11) 확인한 숫자입니다.

```text
PS> git rev-list --count main            # 내 저장소의 기록
50
PS> git rev-list --count space/main      # Space 의 기록
1
PS> git log space/main --format="%h %s" -1
52cf5cb deploy 2026-12-11 10:58
PS> git ls-files | Measure-Object -Line                                   # main 의 파일 159개
PS> git ls-tree -r --name-only space/main | Measure-Object -Line          # Space 의 파일 152개 (그림 등 7개 빠짐)
```

그래서 `--force` 가 필요합니다. Space 의 main 은 매번 **커밋 하나로 새로 바뀌므로**, 이전 배포와 이어지지 않습니다. 이것은 Space 원격에만 하는 일이고, 기록을 지키는 곳은 GitHub 입니다.

### 2-2. 실행

```powershell
powershell -ExecutionPolicy Bypass -File scripts\deploy_hf.ps1
```

- 처음 한 번은 원격을 등록해야 합니다: `git remote add space https://huggingface.co/spaces/〈아이디〉/〈space이름〉`.
- 비밀번호를 물으면 Hugging Face 의 **Write 토큰**을 넣습니다(Settings → Access Tokens). 토큰도 채팅·파일에 적지 않습니다.
- `-ExecutionPolicy Bypass` 는 이 스크립트 하나만 실행을 허락합니다. PC 전체의 실행 정책을 바꾸지 않습니다.
- **GitHub 에 push 하는 것과는 별개**입니다. `git push origin main` 은 기록 보관이고, 학생 앱을 바꾸는 것은 `deploy_hf.ps1` 입니다.

## 3. 빌드 확인

Space → **Logs**. 빌드(Build)가 끝나고 컨테이너(Container) 쪽에 다음 줄이 나오면 서버가 켜진 것입니다(첫 빌드 몇 분, 그 뒤로는 1~2분).

```text
INFO:     Uvicorn running on http://0.0.0.0:7860 (Press CTRL+C to quit)
```

`0.0.0.0` 은 `Dockerfile` 의 `HOST` 입니다(12-4). 이어서 확인합니다.

| 확인 | 기대 |
|---|---|
| `https://〈주소〉.hf.space/healthz` | `ok` |
| 관리자 계정 로그인 | 영역·단원 카드, 관리자 화면 |
| 시험용 학생 계정 | 문제 풀이, 그림 문항에 그림 |
| 휴대폰 | 같은 주소에서 로그인·풀이 |

### 3-1. 배포한 것이 내 커밋과 같은지

Space 의 커밋 이름은 "deploy 날짜" 뿐이라, 어느 코드인지 내용으로 비교합니다.

```powershell
git fetch space
git diff --stat space/main main -- app configs Dockerfile requirements.txt
```

아무것도 나오지 않으면 Space 가 지금 main 의 `app`·`configs`·`Dockerfile`·`requirements.txt` 와 같습니다. 이 앱은 기능을 배포할 때마다 이 명령으로 "배포됐는지" 를 확인했습니다(PROJECT_STATUS.md 의 "차이 0").

## 4. Logs 로 문제 찾기

앱은 문제가 생기면 **대괄호로 시작하는 한 줄**을 남깁니다. 이메일·키는 적지 않고, 원인을 가릴 정보만 적습니다. Logs 에서 `[` 로 찾으면 됩니다.

| 줄 | 나오는 곳 | 뜻 | 할 일 |
|---|---|---|---|
| `[중단] 환경변수가 필요합니다: …` | `server.create_app` | Secret/Variable 이름이 틀리거나 빠짐 → 서버가 안 켜짐 | 12-4 3절 표와 이름을 글자까지 비교 |
| `[로그인 거절] 사유=…` | `server.fail` | 로그인 실패, 사유별 원인 | 11-2 6절 표 |
| `[조회 실패] 표=… 상태=… 코드=… 내용=…` | `store.get` | 그 표를 못 읽음 | 상태 400·코드 `42P01`(표 없음)·`42703`(열 없음)이면 SQL 미실행(12-1), 401·403 이면 키 |
| `[실행 실패] 함수=… 상태=…` | `store` (rpc) | SQL 함수 호출 실패 | 그 함수를 만드는 SQL(009 등) 실행 여부 |
| `[기록 실패] answer_log 저장에 실패했어요. …` | `main` | 풀이 기록이 저장되지 않음 | 004 실행 여부, Supabase 가 일시 중지됐는지 |
| `[그림 실패] 경로: 오류 \| Storage 응답 \| 주소 …` | `images._load_one` | 그림을 못 받음 | 400+`not_found` 면 파일 없음(12-3), 주소에 공백이 보이면 `FIGURE_BASE_URL` |
| `[오류 신고] 숨긴 문항 N개를 학생 출제에서 뺐어요.` | `server.create_app` | 정상(신고로 숨긴 문항을 읽음) | — |
| `[접속 제한] 켜짐: 학교 주소 N개, 프록시 N단` | `server.create_app` | 정상(학교 와이파이 제한이 켜짐) | 켤 생각이 없었다면 `ALLOWED_NETWORKS` 확인(13-4) |
| `[알림 실패] 오류 신고 메일을 보내지 못했어요. …` | `reports` | 신고는 저장됐고 메일만 실패 | `REPORT_NOTIFY_URL`·`TOKEN` |
| `[접속 제한] 교사 외부 접속 허락을 조회하지 못해 막았어요.` | `network` | 학교 밖 접속 허락(`remote_access`)을 못 읽어 안전하게 막음 | 010 실행 여부, Supabase 일시 중지 |
| `[급식 실패] 오류이름 내용` | `meal` | 나이스 급식을 못 받아 점심 카드만 숨김(10분 뒤 다시 시도) | `NEIS_SCHOOL`·`NEIS_KEY`, 나이스 점검 시간 |

### 4-1. 예: `[그림 실패]` 줄 읽기

`_load_one` 이 남기는 줄입니다.

```python
        base = _base_url()
        url = f" | 주소 {base}/{path}" if base else ""
        print(f"[그림 실패] {path}: {type(e).__name__} {e}{why}{url}")
```

한 줄에 세 가지가 있습니다: **어느 그림**(`path`), **무슨 오류**(`HTTPError 400` 과 Storage 가 돌려준 본문 앞부분 `why`), **실제로 요청한 주소**(`url`). 12-08 에는 이 주소 끝을 보고 `FIGURE_BASE_URL` 에 줄바꿈이 섞인 것을 찾았습니다(09-3). 그림 버킷은 공개 버킷이라 주소에 키가 없으므로 로그에 남겨도 됩니다. 키가 들어가는 주소였다면 남기지 않습니다.

### 4-2. Logs 를 볼 때의 순서

1. 맨 아래에서 위로: 가장 최근 시작(`Uvicorn running`)을 찾습니다. 그 **위** 의 줄은 예전 서버의 것입니다.
2. `[중단]` 이 있으면 서버가 켜지지 않은 것입니다. 나머지보다 먼저 고칩니다.
3. 학생이 신고한 시각 근처의 `[` 줄을 봅니다. 같은 줄이 반복되면 한 번 고쳐 모두 해결되는 원인입니다.

## 5. 되돌리기

새 배포에 문제가 있으면, 고치는 동안 **앞의 커밋으로 다시 배포**합니다.

```powershell
git log --oneline -5                       # 되돌아갈 커밋 고르기
git revert --no-edit HEAD                  # 마지막 커밋을 취소하는 새 커밋
python -m unittest discover -s tests       # OK 확인
powershell -ExecutionPolicy Bypass -File scripts\deploy_hf.ps1
```

`git revert` 는 기록을 지우지 않고 "취소" 커밋을 하나 더합니다. 배포 스크립트는 지금 main 의 상태를 그대로 보내므로, 되돌린 main 을 다시 배포하면 Space 도 되돌아갑니다. 배포 뒤 확인표와 되돌리기를 실제 기능 하나로 따라간 기록이 15-7 장면 11 에 있습니다.

환경변수만 바꾼 경우(예: `ALLOWED_NETWORKS`)는 코드를 되돌릴 필요 없이 **그 값을 지우고 Restart** 하면 됩니다.

## 핵심 설명

- **배포 = 커밋된 main 의 사진 한 장.** 커밋 안 된 변경이 있거나 main 이 아니면 멈춥니다. Space 에 간 코드는 언제나 git 의 한 커밋과 같습니다.
- **기록 없이, 그림 없이.** `--orphan` 으로 커밋 하나만 만들어, 예전 커밋 속 그림 때문에 push 가 거절되는 문제를 피합니다. 앱 그림은 Storage 에 있습니다.
- **Space 만 강제로, GitHub 는 그대로.** 기록 보관은 GitHub, 실행은 Space.
- **확인은 내용으로.** `git diff --stat space/main main -- app …` 이 비어 있으면 배포 완료.
- **Logs 는 `[` 로 찾는다.** 앱의 진단 줄은 어느 곳에서, 무엇이, 왜 실패했는지를 한 줄로 남기고, 키·이메일은 남기지 않습니다.

## 직접 해 보기

1. 작은 문구 하나를 고쳐 테스트 → 커밋 → `deploy_hf.ps1` → Logs 의 `Uvicorn running` → `/healthz` 순서로 배포해 봅니다.
2. 3-1 의 `git diff --stat` 으로 배포가 끝났는지 확인합니다.
3. 커밋하지 않은 변경을 남겨 둔 채 `deploy_hf.ps1` 을 실행해, ① 단계에서 멈추는 것을 확인합니다.
4. Logs 에서 `[` 로 검색해 지금 운영 중인 앱에 어떤 진단 줄이 있는지 4절 표로 분류해 봅니다.

## 2권에서 더 보기

- 2권 08-6 4~7절: `deploy_hf.ps1` 실행, Logs 와 healthz, 학생처럼 들어가 보기, 배포한 뒤에 바꾸는 법.
- 2권 10-8 7단계: 오늘 점심 카드를 배포하고 확인표·되돌리기까지.
