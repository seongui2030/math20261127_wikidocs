이 책의 모든 작업은 Windows PC 한 대에서 했습니다. 필요한 프로그램은 세 가지뿐입니다.

| 프로그램 | 하는 일 | 이 책에서 쓴 버전 |
|---|---|---|
| Python | 데이터 처리 스크립트와 앱 실행 | 내 PC 3.12, 배포 서버 3.11 |
| VS Code | 코드·데이터 파일 편집, 터미널 | 최신판 |
| Git | 변경 기록, GitHub·Hugging Face 로 올리기 | 2.5x |

## 이 장에서 배울 것

- Python 설치와 가상환경 만들기
- VS Code 와 Python 확장 설정
- Git 설치와 처음 설정
- `requirements.txt` 로 패키지를 설치하고 버전을 고정하는 이유
- 내 PC 와 배포 서버의 Python 버전 맞추기

## 1. Python 설치

python.org 에서 Windows 설치 파일을 받습니다. 설치 첫 화면에서 **"Add python.exe to PATH"** 에 꼭 체크합니다. 이것을 빠뜨리면 PowerShell 에서 `python` 명령을 찾지 못합니다.

설치가 끝나면 PowerShell 을 **새로** 열고 확인합니다.

```powershell
python --version        # Python 3.12.1 처럼 나오면 성공
pip --version
```

`python` 을 입력했는데 Microsoft Store 가 열리면, Windows 의 '앱 실행 별칭'이 가로챈 것입니다. 설정 → 앱 → 고급 앱 설정 → 앱 실행 별칭에서 `python.exe` 두 개를 끄면 됩니다.

### 어떤 버전을 설치할까

배포 서버는 Python **3.11** 을 씁니다. 이 버전은 저장소의 `Dockerfile` 첫 줄에 정해져 있습니다.

```dockerfile
FROM python:3.11-slim
```

필자의 PC 에는 3.12 가 깔려 있었지만 문제가 없었습니다. 이 앱이 쓰는 패키지가 두 버전을 모두 지원하기 때문입니다. 처음 설치한다면 **3.11 이나 3.12** 를 권합니다. 너무 새 버전(예: 막 나온 3.x)은 일부 패키지가 아직 설치 파일을 내지 않아 설치가 실패할 수 있습니다.

## 2. VS Code 설치와 확장

code.visualstudio.com 에서 받아 설치합니다. 설치 중 **"PATH 에 추가"** 와 **"Code(으)로 열기 작업을 탐색기 메뉴에 추가"** 에 체크해 두면 편합니다. 폴더를 오른쪽 클릭해 바로 열 수 있습니다.

설치한 뒤 왼쪽의 확장(Extensions) 메뉴에서 다음을 설치합니다.

| 확장 | 쓰는 곳 |
|---|---|
| Python (Microsoft) | 코드 실행, 오류 표시, 가상환경 선택 |
| Korean Language Pack | 메뉴를 한국어로 (선택) |
| Rainbow CSV | 단원 대응표(`configs/*.csv`)를 열 맞춰 보기 (선택) |

VS Code 의 터미널(`Ctrl` + `` ` ``)은 기본이 PowerShell 입니다. 이 책의 명령은 모두 이 터미널에 그대로 붙여 넣으면 됩니다.

> **AI 코딩 도우미를 쓴다면**: 필자는 VS Code 에 AI 코딩 도우미를 붙여 이 앱을 만들었습니다. 이때 01-4 에서 볼 `AGENTS.md` 처럼 **작업 규칙 파일**을 저장소에 두면, 도우미가 매번 같은 순서(계획 설명 → 승인 → 테스트 먼저)로 일합니다.

## 3. Git 설치와 처음 설정

git-scm.com 에서 Windows 판을 받아 기본 옵션으로 설치합니다. 설치 뒤 한 번만 이름과 이메일을 정합니다. 이 값은 커밋 기록에 남습니다.

```powershell
git --version
git config --global user.name  "〈이름〉"
git config --global user.email "〈이메일〉"
git config --global core.quotepath false     # 한글 파일 이름이 \354\264\210 처럼 깨지지 않게
```

마지막 줄은 한국어 사용자에게 특히 중요합니다. 이 저장소에는 `docs/초등_단원목록_2022.md` 같은 한글 파일 이름이 있습니다. 이 설정이 없으면 `git status` 에서 파일 이름이 숫자 덩어리로 보입니다.

## 4. 가상환경 만들기

가상환경은 **이 프로젝트 전용 패키지 상자**입니다. 다른 프로젝트에서 gradio 의 다른 버전을 쓰더라도 서로 섞이지 않습니다.

```powershell
cd D:\math20261127
python -m venv .venv
.\.venv\Scripts\Activate.ps1          # 줄 앞에 (.venv) 가 붙으면 성공
```

`Activate.ps1` 에서 "스크립트를 실행할 수 없습니다" 오류가 나면, 현재 사용자에 한해 실행을 허용합니다.

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

`.venv` 폴더는 저장소의 `.gitignore` 에 이미 들어 있어 GitHub 에 올라가지 않습니다.

```gitignore
# ── 파이썬 ──
__pycache__/
*.pyc
.pytest_cache/
.venv/
venv/
```

VS Code 에서는 `Ctrl+Shift+P` → "Python: Select Interpreter" → `.venv` 를 고르면, 이후 새 터미널이 자동으로 가상환경을 켭니다.

## 5. 패키지 설치: requirements.txt

앱이 쓰는 패키지는 단 여섯 개입니다.

```text
# 수학 AI 튜터 — 내 PC 에서 시험한 버전으로 고정 (허깅페이스 Docker 가 이 파일로 설치합니다)
gradio==6.32.0
fastapi==0.165.0
starlette==1.10.0
uvicorn==0.54.0
PyYAML==6.0.4
sympy==1.14.0
```

```powershell
python -m pip install --upgrade pip   # 옛 pip 는 한글 주석 때문에 설치가 멈춤 (01-2)
pip install -r requirements.txt
```

**핵심 설명**

| 패키지 | 이 앱에서 하는 일 | 나오는 장 |
|---|---|---|
| `gradio` | 학생 풀이 화면(카드, 입력칸, 수식 표시) | 9장 |
| `fastapi`, `starlette` | 로그인·대시보드 경로를 처리하는 웹 서버 뼈대 | 10장 |
| `uvicorn` | 서버를 실제로 띄우는 실행기 | 11장, 12장 |
| `PyYAML` | 단원 체계 파일 `configs/curriculum_units.yaml` 읽기 | 6장 |
| `sympy` | 주관식 답이 수학적으로 같은지 비교 ($2\sqrt{3}$ 과 $\sqrt{12}$) | 8장 |

- **왜 `==` 로 고정하는가.** 처음에는 `gradio>=5` 처럼 적었습니다. 그러자 배포할 때마다 그 시점의 최신판이 설치되었습니다. Gradio 는 큰 버전이 바뀔 때 함수 인자가 자주 바뀌는 편이라, 내 PC 에서 되던 화면이 배포 서버에서 깨질 수 있습니다. 그래서 내 PC 에서 테스트를 통과한 버전을 그대로 적었습니다. 맨 위 주석이 그 이유를 적은 것입니다.
- 고정할 버전은 다음 명령으로 확인합니다.

  ```powershell
  pip freeze | findstr /i "gradio fastapi uvicorn starlette pyyaml sympy"
  ```

- **데이터 처리 스크립트에 필요한 패키지는 따로입니다.** EBSi PDF 를 다루는 14장은 PDF 도구 `pdfplumber` 를 씁니다. 그림을 자르는 5장·14장은 이미지 도구 `Pillow` 를 씁니다. 이런 도구는 배포 서버에 필요 없으므로 `requirements.txt` 에 넣지 않았습니다. 서버 이미지를 작게 유지하기 위해서입니다. 이 도구를 쓰는 코드는 대부분 그 패키지를 함수 안에서 불러옵니다(앱의 `app/images.py`, `10`·`12`·`15`·`18`·`22` 번 스크립트). 그래서 설치하지 않아도 앱과 다른 기능은 그대로 쓸 수 있습니다. 다만 `13_ebsi_solution.py`·`14_ebsi_review.py` 는 파일 맨 위에서 `pdfplumber` 를 불러오므로, 설치하지 않고 실행하면 바로 `ModuleNotFoundError` 로 멈춥니다.

  ```powershell
  pip install pdfplumber pillow      # 5장·14장을 따라 할 때만
  ```

## 6. 배포 서버와 같은 환경: Dockerfile 미리 보기

배포 서버(Hugging Face Space)는 저장소의 `Dockerfile` 을 읽어 서버를 만듭니다. 12장에서 자세히 다루지만, 개발 도구를 고르는 지금도 한 번 봐 둘 만합니다.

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

**핵심 설명**

- **`requirements.txt` 를 먼저 복사하고 설치한 뒤 코드를 복사합니다.** Docker 는 단계별 결과를 저장해 둡니다(캐시). 코드만 고친 배포에서는 패키지 설치 단계를 다시 하지 않아 빌드가 빨라집니다.
- **`app` 과 `configs` 두 폴더만 복사합니다.** `data/`, `scripts/`, `tests/` 는 서버에 올라가지 않습니다. 배포 서버는 문항을 파일이 아니라 데이터베이스(`DATA_SOURCE=supabase`)에서 읽기 때문입니다.
- **`PYTHONUNBUFFERED=1`** 은 `print` 한 내용이 즉시 로그에 나오게 합니다. 이것이 없으면 Space 의 Logs 탭에서 오류 메시지가 늦게 보이거나 아예 안 보일 수 있습니다. 실제로 그림 400 오류를 찾을 때 이 로그가 결정적이었습니다(15-1).
- 내 PC 에서는 `python -m app.main`(로그인 없는 화면)이나 `python -m app.server`(로그인 포함 서버)로 실행합니다. 배포 서버는 마지막 줄의 `app.server` 를 실행합니다.

## 직접 해 보기

다음 명령이 모두 오류 없이 끝나면 준비가 된 것입니다. 저장소 받기는 01-4 에서 합니다.

```powershell
python --version
git --version
code --version
cd D:\math20261127
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip   # 옛 pip 는 한글 주석 때문에 설치가 멈춤 (01-2)
pip install -r requirements.txt
python -c "import gradio, sympy, yaml; print(gradio.__version__, sympy.__version__)"
```

마지막 줄이 `6.32.0 1.14.0` 을 출력하면 성공입니다.
