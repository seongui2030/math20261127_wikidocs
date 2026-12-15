같은 코드가 내 PC 에서는 로그인 없이 파일의 문항으로 돌아가고, 배포 서버에서는 구글 로그인을 거쳐 DB 의 문항으로 돌아갑니다. 코드를 두 벌 두지 않고 **환경변수 몇 개로 동작을 바꾸는 방식**입니다. 이 쪽에서는 그 스위치들을 정리합니다.

## 이 장에서 배울 것

- 이 책에서 말하는 test 환경과 production 환경
- `DATA_SOURCE=local` 과 `supabase` 의 차이, 로컬 문항 파일 목록 `DEFAULT_LOCAL`
- `TUTOR_AUTH` 로 로그인 켜고 끄기
- `Dockerfile` 이 정하는 production 기본값
- 내 PC 에서 production 처럼 실행할 때 조심할 점

## 세 가지 실행 방식

| | ① 화면 시험 | ② 로그인 시험 | ③ 운영 |
|---|---|---|---|
| 어디서 | 내 PC | 내 PC | Hugging Face Space |
| 실행 | `python -m app.main` | `python -m app.server` | `Dockerfile` 의 `CMD` |
| 로그인 (`TUTOR_AUTH`) | 꺼짐 | 켜짐 (server.py 가 강제로 켬) | 켜짐 |
| 문항 출처 (`DATA_SOURCE`) | `local` 파일 | `local` (기본) 또는 `supabase` | `supabase` |
| 풀이 기록 | 남기지 않음 | **운영 DB 에 남음** | 운영 DB 에 남음 |
| 쓰는 때 | 화면·채점 확인, 새 문항 검토 | 로그인·대시보드 확인 | 학생 사용 |

이 책에서 **test 환경**은 ①과 ②, **production 환경**은 ③을 말합니다. 11장에서 ①②를, 12장에서 ③을 자세히 다룹니다.

## 스위치 1: DATA_SOURCE — 문항을 어디서 읽나

02 장 첫 쪽에서 본 `load_questions` 가 이 값을 보고 `load_local` 이나 `load_supabase` 를 부릅니다.

### load_local: 내 PC 의 파일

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


DEFAULT_LOCAL = default_local()
```

```python
def load_local(path: Path | None = None, mode: str = "teacher") -> list[dict]:
    """LOCAL_QUESTIONS 는 파일 하나 또는 쉼표로 여러 개 (예: AI Hub + EBSi 고1·고2 를 함께 시험)"""
    spec = str(path or os.environ.get("LOCAL_QUESTIONS") or DEFAULT_LOCAL)
    out = []
    for one in [s.strip() for s in spec.split(",") if s.strip()]:
        p = Path(one)
        if not p.is_absolute() and not p.exists():
            p = ROOT / one
        if not p.exists():
            raise FileNotFoundError(f"문항 파일이 없습니다: {p}")
        with p.open(encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    r = _finish(json.loads(line))
                    if _visible(r, mode):
                        out.append(r)
    return out
```

**핵심 설명**

- **`DEFAULT_LOCAL` 은 DB 에 넣는 파일과 같은 목록입니다.** AI Hub A(보정본)·B, 초등 A·B, EBSi 고1~고3 입니다. 그래서 ①에서 본 문항과 ③의 문항이 같습니다. 초등을 추가할 때 여기에 두 파일을 더한 것도 그 때문입니다(7-5).
- **보정본이 있으면 보정본을 씁니다.** `aihub_A_fixed.jsonl` 이 있으면 그것을, 없으면 `aihub_A.jsonl` 을 씁니다. 파이프라인을 어디까지 실행했든 앱이 뜹니다.
- **없는 파일은 목록에서 뺍니다.** `if p == a or p.exists()` 부분입니다. EBSi 를 아직 만들지 않은 독자도 AI Hub 문항만으로 앱을 띄울 수 있습니다. 단, 기본 A 파일만은 꼭 있어야 하므로 예외로 두었습니다. 그 파일마저 없으면 `문항 파일이 없습니다` 라고 분명히 알려 줍니다.
- **실제 데이터가 하나도 없으면 예시 문항으로 돌아갑니다.** `if not a.exists():` 부분입니다. 실습 압축파일에는 `data/` 가 없고 `practice_data/norm/` 에 AI Hub 와 구조가 같은 예시 문항이 들어 있어서, 받자마자 `python -m app.main` 을 띄울 수 있습니다. 교사 연수용으로 나중에 더한 줄이라, 실제 데이터가 있는 학교 PC 에서는 그대로 위의 목록을 씁니다.
- **`LOCAL_QUESTIONS` 로 목록을 바꿀 수 있습니다.** 새로 만든 파일 하나만 검토하고 싶을 때 씁니다.

  ```powershell
  $env:LOCAL_QUESTIONS = "data\aihub_elementary\elementary_A_fixed.jsonl"
  python -m app.main
  ```

### load_supabase: 운영 DB

```python
def load_supabase(mode: str = "teacher", page: int = 1000) -> list[dict]:
    url = os.environ.get("SUPABASE_URL", "").rstrip("/")
    key = os.environ.get("SUPABASE_SERVICE_KEY", "")
    if not url or not key:
        raise RuntimeError("SUPABASE_URL 과 SUPABASE_SERVICE_KEY 환경변수가 필요합니다.")
    headers = {"apikey": key}
    if key.startswith("eyJ"):                       # 예전 방식(JWT) 키만 Authorization 도 필요
        headers["Authorization"] = f"Bearer {key}"
    if mode == "teacher":
        flt = "status=in.(draft,published)"
    else:
        flt = "status=eq.published&rights_status=eq.cleared"
    rows, start = [], 0
    while True:
        cols = COLUMNS + (EBSI_COLUMNS if os.environ.get("SUPABASE_EBSI_COLUMNS") == "on" else "")
        q = f"{url}/rest/v1/questions?select={urllib.parse.quote(cols, safe=',')}&{flt}&order=id"
        req = urllib.request.Request(q, headers=dict(headers, Range=f"{start}-{start + page - 1}",
                                                     **{"Range-Unit": "items"}))
        with urllib.request.urlopen(req, timeout=60) as resp:
            batch = json.loads(resp.read().decode("utf-8"))
        rows += [_finish(r) for r in batch]
        if len(batch) < page:
            return rows
        start += page
```

**핵심 설명**

- **표준 라이브러리(`urllib`)만 씁니다.** Supabase 전용 파이썬 패키지를 쓰지 않아 `requirements.txt` 가 짧고, 패키지 버전이 바뀌어 깨질 일이 없습니다.
- **공개 필터를 DB 에 맡깁니다.** `status=eq.published&rights_status=eq.cleared` 는 Supabase REST 의 조건 문법입니다. 01-1 의 `_visible` 과 같은 규칙을 DB 쪽에서 적용해, 학생용 문항만 받아옵니다. **퇴역(`retired`) 문항은 어느 모드에서도 오지 않습니다.**
- **1000행씩 끊어 받습니다.** 문항이 1만 개가 넘으므로 `Range` 머리글로 1000개씩 나눠 받습니다. `order=id` 로 순서를 고정한 것은 `Store.get_all` 과 같은 이유입니다(02-2).
- **옛 키와 새 키를 모두 받습니다.** 옛 JWT 키(`eyJ…`)는 `Authorization` 머리글이 더 필요합니다. Supabase 가 키 방식을 바꾸는 중에 만든 앱이라 둘 다 처리했습니다.
- **`SUPABASE_EBSI_COLUMNS=on`** 은 EBSi 그림 열을 함께 읽는 스위치입니다. 그 열은 `db/005` SQL 을 실행한 DB 에만 있습니다. SQL 을 아직 실행하지 않은 DB 에서 그 열을 요청하면 오류가 나므로, 실행한 뒤에 켜도록 나눴습니다.

## 스위치 2: TUTOR_AUTH — 로그인 켜고 끄기

`main.py` 는 시작할 때 환경변수 두 개를 읽습니다.

```python
AUTH_ON = os.environ.get("TUTOR_AUTH") == "on"
SECRET = os.environ.get("APP_SECRET", "")
STUDENT_SEES_DRAFT = os.environ.get("STUDENT_POOL") == "draft"
...
STORE = None
if AUTH_ON:                                              # 정식 실행에서만 Supabase 에 풀이 기록을 남김
    from app.store import Store  # noqa: E402
    from app import demo  # noqa: E402
    if demo.enabled():
        demo.refuse_on_production()                     # 운영 키가 있는 서버에서는 체험 모드 거부
    STORE = demo.store() if demo.enabled() else Store(auth.Config.from_env())   # 체험 모드는 가상 학교 DB(app/demo.py)
```

**핵심 설명**

- **로그인이 꺼져 있으면 기록 저장소도 만들지 않습니다.** `STORE = None` 이면 02-2 에서 본 `STORE.log_answer` 호출이 건너뛰어집니다. ① 화면 시험에서 아무리 풀어도 운영 DB 에 흔적이 남지 않습니다.
- **로그인이 꺼져 있으면 교사 시험 모드입니다.** 누가 쓰는지 모르므로 검수 전 문항까지 모두 보여 주고, 단원 카드에 난이도별 문항 수도 표시합니다. 문항을 검토하기 좋은 모드입니다.
- **체험 모드(`DEMO=on`)는 Supabase 대신 가상 학교 DB 에 기록합니다.** 운영 키가 들어 있는 창에서는 `refuse_on_production()` 이 체험 모드를 거부해, 가상 기록이 운영 DB 에 섞이지 않게 합니다(11장, 2권 02장).
- **`python -m app.server` 는 로그인을 강제로 켭니다.** 01-1 의 `create_app` 에 있던 `os.environ["TUTOR_AUTH"] = "on"` 줄입니다. 서버로 실행했는데 로그인이 꺼지는 실수를 막습니다.
- **`STUDENT_POOL=draft`** 는 학생에게도 검수 전 문항을 보여 주는 스위치입니다. 모든 문항을 하나하나 검수해 공개하기 전에 학생 사용을 시작해야 할 때 씁니다. 이 앱도 실제로 이 값을 켜고 운영을 시작했습니다. 그 대신 오류 신고 기능(13-1)으로 학생이 발견한 오류를 빠르게 고치는 방식을 택했습니다.

## 스위치 3: Dockerfile — production 의 기본값

```dockerfile
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 \
    HOST=0.0.0.0 PORT=7860 TUTOR_AUTH=on DATA_SOURCE=supabase
...
CMD ["python", "-m", "app.server"]
```

**핵심 설명**

- **운영 서버의 기본값을 이미지 안에 적어 둡니다.** `DATA_SOURCE=supabase`, `TUTOR_AUTH=on` 입니다. Space 설정 화면에서 빠뜨려도 운영 서버가 로그인 없이 열리거나 빈 파일을 찾는 일이 없습니다.
- **`HOST=0.0.0.0`** 은 바깥에서 오는 접속을 받겠다는 뜻입니다. 내 PC 의 기본값은 `127.0.0.1` 로, 내 PC 에서만 접속할 수 있습니다. 같은 와이파이의 다른 기기가 몰래 접속하지 못하게 내 PC 에서는 좁게, 서버에서는 넓게 엽니다.
- **`PORT=7860`** 은 Hugging Face Space 가 기대하는 포트입니다.
- 비밀 값(`SUPABASE_SERVICE_KEY`, `APP_SECRET`)은 여기에 **적지 않습니다.** `Dockerfile` 은 GitHub 에 올라가기 때문입니다. 비밀 값은 Space 의 Secrets 에 넣습니다(12-4).

## 조심할 점: ② 로그인 시험은 운영 DB 를 씁니다

② 방식은 내 PC 에서 돌지만, 로그인과 풀이 기록은 **진짜 Supabase** 에 갑니다. Supabase 프로젝트를 test 용과 production 용으로 따로 만들지 않았기 때문입니다. 교사 한 명이 관리하기에는 프로젝트 하나가 단순하지만, 다음을 지킵니다.

- 내 PC 에서 로그인 시험을 할 때는 **교사 계정이나 시험용 학생 계정**으로 합니다. 교사·관리자의 풀이는 기록되지 않습니다(02-2).
- 시험용 학생 계정을 명단에 넣었다면, 학급 통계에 섞이지 않도록 별도 학급으로 두거나 시험 뒤 비활성화합니다(10-3).
- DB 구조를 바꾸는 SQL 은 내 PC 에서 시험한다는 개념이 없습니다. 실행하는 순간 운영에 반영됩니다. 그래서 SQL 은 새 파일로만 추가하고(01-4), 실행 전에 내용을 다시 읽습니다.

학교 규모가 커지거나 여러 교사가 함께 쓰게 되면 test 용 Supabase 프로젝트를 따로 두는 것을 권합니다. 이때도 코드는 그대로 두고 **환경변수 값만 바꾸면** 됩니다. 이것이 스위치를 환경변수로 만든 가장 큰 이유입니다.

## 직접 해 보기

같은 코드를 두 가지 출처로 실행해 문항 수를 비교해 봅니다.

```powershell
cd D:\math20261127
python -c "from app.data_source import load_questions as L; print('local', len(L('teacher', 'local')), len(L('student', 'local')))"
```

필자의 PC 에서는 이렇게 나왔습니다.

```
local 12788 0
```

1권 실습 압축파일(12-15 판)에는 `data/` 가 없어 예시 문항으로 돌아가므로 `local 130 0` 이 나옵니다(위 `default_local`).

학생용이 0개인 것이 정상입니다. 파이프라인이 만든 문항은 모두 `draft` 이고, 공개(`published`)와 권리 확인(`cleared`)은 DB 에서 교사가 정하기 때문입니다. 파일에는 그 정보가 없습니다. 그래서 공개 전에는 `STUDENT_POOL=draft` 를 켜야 학생에게 문제가 나옵니다.

Supabase 에 문항을 적재한 뒤(12-2)에는 환경변수를 설정하고 같은 숫자가 나오는지 확인합니다.

```powershell
$env:SUPABASE_URL = "https://〈프로젝트〉.supabase.co"
$env:SUPABASE_SERVICE_KEY = "〈secret 키〉"
python -c "from app.data_source import load_questions as L; print('supabase', len(L('teacher', 'supabase')))"
```

두 숫자가 다르면 DB 가 로컬 보정본보다 뒤처졌다는 신호입니다. 파일을 고친 뒤 06 을 실행하지 않은 경우입니다. 실제로 겪은 사례는 15-3 에서 다룹니다.
