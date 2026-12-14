가장 간단한 실행입니다. 로그인도 DB 도 없이, 내 PC 의 문항 파일로 풀이 화면만 띄웁니다. 채점 규칙(08장)이나 화면 글자(09-2)를 고친 뒤 눈으로 확인할 때 씁니다.

## 이 장에서 배울 것

- `DATA_SOURCE=local` 과 기본 문항 파일
- 로그인 없는 교사 시험 모드
- `LOCAL_QUESTIONS` 로 문항 파일 바꾸기

## 1. 실행

앱 저장소 폴더에서 가상환경을 켠 뒤 실행합니다.

```powershell
cd D:\math20261127                    # 앱 저장소 폴더 (01-2)
.\.venv\Scripts\Activate.ps1
python -m app.main
```

```
* Running on local URL:  http://127.0.0.1:7860
* To create a public link, set `share=True` in `launch()`.
```

브라우저에서 주소를 열면 "이름 또는 별명" 칸이 있는 인사 화면이 나옵니다. 이름을 넣고 '들어가기' 를 누르면 영역 카드부터 시작합니다. 끝낼 때는 터미널에서 `Ctrl+C` 입니다.

(집필 때 다른 프로그램과 겹치지 않게 `$env:PORT="7899"` 를 주고 실행해, `http://127.0.0.1:7899` 에서 응답 200 을 확인했습니다.)

## 2. 파일 맨 위의 실행 안내

```python
"""수학 AI 튜터 — 카드형 화면 (Gradio). 휴대폰·패드에서도 쓰기 좋게 큰 카드 버튼으로 진행합니다.

두 가지로 실행할 수 있습니다.
  python -m app.server   로그인(구글)이 붙은 정식 실행. 학생·교사·관리자 역할에 따라 보이는 문제가 다름
  python -m app.main     로그인 없이 내 PC 에서 화면만 시험하는 개발용 (교사 시험 모드)

흐름: (개발용만: 이름 입력) → 영역 카드 → 단원 카드 → 난이도 카드 → 문제 풀이 → 결과

환경변수 (모두 선택):
    DATA_SOURCE=local|supabase   기본 local (DB 와 같은 적재 파일: AI Hub 보정본 + EBSi 고1·고2·고3)
    LOCAL_QUESTIONS=<jsonl 경로>
    SUPABASE_URL, SUPABASE_SERVICE_KEY   DATA_SOURCE=supabase 일 때 (서버에서만, HF Secrets 권장)
    STUDENT_POOL=draft           학생에게도 검수 전(draft) 문항을 보여 줌 (기본: 이용 허락 확인된 published 만)
    TEACHER_PASSWORD             (개발용) 설정하면 아이디 teacher + 이 비밀번호로 열림
    HOST, PORT                   (개발용) 기본 127.0.0.1, 비우면 빈 포트 자동
"""
```

**모든 환경 변수가 "선택"** 입니다. 아무것도 넣지 않아도 실행됩니다. 처음 따라 하는 사람이 설정 때문에 막히지 않게 하려는 것입니다.

## 3. 교사 시험 모드

```python
def is_teacher(c) -> bool:
    """개발용(로그인 없음)은 교사 시험 모드. 정식 실행에서는 교사·관리자만."""
    return (not AUTH_ON) or (c or {}).get("role") in ("teacher", "admin")
```

로그인이 없으면(`AUTH_ON` 이 거짓) 누구나 **교사**로 봅니다. 그래서 이렇게 보입니다.

- 검수 전(draft) 문항까지 모두 나옵니다(교사용 Pool, 08-3).
- 단원 카드에 `하 n·중 n·상 n` 문항 수가 붙고, 문제 제목 아래에 `ID: …` 가 보입니다(09-1).
- 결과 화면에 '교사용 표시'(문항 부족 등)가 나옵니다(09-2).
- 풀이 기록은 `data/sessions/` 파일에만 남고 DB 에는 가지 않습니다.

같은 PC 의 다른 사람이 화면을 열지 못하게 하려면 비밀번호를 걸 수 있습니다.

```python
if __name__ == "__main__":
    pw = os.environ.get("TEACHER_PASSWORD")
    demo.launch(auth=("teacher", pw) if pw else None,
                server_name=os.environ.get("HOST", "127.0.0.1"),
                server_port=int(os.environ["PORT"]) if os.environ.get("PORT") else None, **LAUNCH_CSS)
```

```powershell
$env:TEACHER_PASSWORD = "아무 비밀번호"
python -m app.main
```

Gradio 의 기본 로그인 창이 뜨고, 아이디 `teacher` 와 이 비밀번호로 들어갑니다. **개발용일 뿐**이고, 학생이 쓰는 정식 실행은 구글 로그인(10장)입니다.

`HOST` 의 기본값이 `127.0.0.1` 이라서, 같은 와이파이의 다른 기기에서는 이 화면을 열 수 없습니다. 태블릿으로 화면을 확인하고 싶어 `HOST=0.0.0.0` 으로 바꾼다면, 같은 네트워크의 누구나 열 수 있다는 점을 생각하고 `TEACHER_PASSWORD` 를 함께 거는 것이 안전합니다.

## 4. 어떤 문항 파일을 읽는가

```python
def default_local(root: Path = ROOT) -> str:
    """기본 문항 파일 목록(쉼표). 실제 적재 파일(data/)이 있으면 그것을, 없으면 연수용 예시 문항(practice_data/norm)을 쓴다.
    둘 다 없으면 실제 A 파일 경로를 돌려줘 '문항 파일이 없습니다' 오류가 분명히 나게 한다."""
    aihub = root / "data" / "aihub_normalized"
    a = aihub / "aihub_A_fixed.jsonl" if (aihub / "aihub_A_fixed.jsonl").exists() else aihub / "aihub_A.jsonl"
    if not a.exists():
        practice = [root / "practice_data" / "norm" / f for f in ("aihub_A_fixed.jsonl", "aihub_B_sel.jsonl")]
        if practice[0].exists():
            return ",".join(str(p) for p in practice if p.exists())
    elem = root / "data" / "aihub_elementary"            # 초등 3~6학년 (21·22 --strict 결과)
    return ",".join(str(p) for p in [a, aihub / "aihub_B_sel.jsonl",
                                     elem / "elementary_A_fixed.jsonl", elem / "elementary_B_sel.jsonl",
                                     *(root / "data" / "ebsi" / "load" / f"ebsi_h{g}.jsonl" for g in (1, 2, 3))]
                    if p == a or p.exists())
```

찾는 순서는 이렇습니다.

| 순서 | 파일 | 언제 |
|---|---|---|
| 1 | `data/aihub_normalized/aihub_A_fixed.jsonl` (없으면 `aihub_A.jsonl`) + B + 초등 A·B + EBSi 고1~고3 | 04~22 장을 따라 적재 파일을 만든 PC |
| 2 | `practice_data/norm/aihub_A_fixed.jsonl` + `aihub_B_sel.jsonl` | 실습 압축파일을 막 푼 PC(2권). 원본 데이터 없이 예시 문항으로 |
| 3 | (없음) → "문항 파일이 없습니다: …" 오류 | 둘 다 없을 때. 조용히 빈 화면이 뜨는 대신 무엇이 없는지 알려 줌 |

- **DB 에 올리는 파일과 같은 파일**을 읽습니다. 그래서 로컬에서 본 문항과 배포 뒤 DB 에서 읽은 문항이 같습니다(06·12-2).
- 있는 파일만 이어 붙입니다. EBSi 를 아직 만들지 않았으면 AI Hub 문항만으로 뜹니다.
- 집필 때 이 PC 에서는 7개 파일, 교사용 12,788문항을 읽었습니다(08-3).

### 다른 파일로 시험하기: LOCAL_QUESTIONS

```python
def load_local(path: Path | None = None, mode: str = "teacher") -> list[dict]:
    """LOCAL_QUESTIONS 는 파일 하나 또는 쉼표로 여러 개 (예: AI Hub + EBSi 고1·고2 를 함께 시험)"""
    spec = str(path or os.environ.get("LOCAL_QUESTIONS") or DEFAULT_LOCAL)
    ...
```

```powershell
$env:LOCAL_QUESTIONS = "data\ebsi\load\ebsi_h1.jsonl"
python -m app.main
Remove-Item Env:LOCAL_QUESTIONS        # 끝나면 지우기
```

EBSi 고1 문항만 띄워 그림과 수식을 집중해서 확인하는 식으로 씁니다. 상대 경로는 저장소 폴더 기준으로 찾습니다. 같은 PowerShell 창에 이 값이 남아 있으면 다음 실행도 이 파일만 읽으므로, 끝나면 지웁니다.

### DB 문항으로 시험하기: DATA_SOURCE=supabase

```python
def load_questions(mode: str = "teacher", source: str | None = None) -> list[dict]:
    source = source or os.environ.get("DATA_SOURCE", "local")
    return load_supabase(mode) if source == "supabase" else load_local(mode=mode)
```

`DATA_SOURCE=supabase` 와 `SUPABASE_URL`, `SUPABASE_SERVICE_KEY` 를 주면 로컬 화면이 DB 의 문항을 읽습니다. 적재(12-2)가 제대로 되었는지 배포 전에 확인할 때 씁니다. 서버 비밀 키를 쓰므로 **이 창에만** 넣고, 파일에 저장하지 않습니다(11-2).

## 5. 검수 전 문항과 공개 조건

```python
def _visible(row: dict, mode: str) -> bool:
    status = row.get("status", "draft")
    if mode == "teacher":
        return status in ("draft", "published")
    return status == "published" and row.get("rights_status") == "cleared"
```

| 모드 | 보이는 문항 |
|---|---|
| 교사(`teacher`) | `draft`(검수 전) + `published` |
| 학생(`student`) | `published` 이고 이용 허락이 확인된(`rights_status = cleared`) 문항만 |

로컬 개발용(`python -m app.main`)은 늘 교사 모드라 검수 전 문항도 보입니다. 학생에게 무엇이 보일지 확인하려면 체험 모드(2권 02장)에서 학생 계정으로 들어갑니다. 운영에서는 `STUDENT_POOL=draft` 로 학생에게도 검수 전 문항을 보여 주고 있습니다(12-4).

## 핵심 설명

- **설정 없이도 뜬다.** 환경 변수는 모두 선택이고, 문항 파일은 정해진 순서로 찾으며, 없으면 무엇이 없는지 알려 줍니다.
- **DB 와 같은 파일을 읽는다.** 로컬에서 확인한 문항이 그대로 DB 에 올라가므로, 로컬 확인이 곧 배포 전 확인입니다.
- **개발용은 교사 모드.** 검수 전 문항·문항 ID·교사용 표시가 보이는 화면으로 오류를 찾고, 학생 화면 확인은 체험 모드로 합니다.

## 직접 해 보기

1. `python -m app.main` 으로 띄워 단원 카드 하나를 열고, 카드의 문항 수와 난이도 화면 제목의 문항 수가 같은지 확인해 보세요.
2. `LOCAL_QUESTIONS` 에 없는 파일 이름을 넣고 실행하면 어떤 오류가 나는지 확인해 보세요. 확인한 뒤 `Remove-Item Env:LOCAL_QUESTIONS` 로 지웁니다.
3. 4절의 표에서 2번(예시 문항)으로 뜨는 상황을 만들려면 어떤 폴더가 없어야 하는지 `default_local` 코드로 설명해 보세요.

## 2권에서 더 보기

- 2권 01-2 압축파일 풀고 가상환경 만들기
- 2권 02-1 체험 모드 실행
