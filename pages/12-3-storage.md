그림이 있는 문항은 DB 의 `questions` 표에 그림 **경로**만 적혀 있고, 그림 파일은 Supabase **Storage** 의 `figures` 버킷에 따로 있습니다(15-9 의 5절). 이 쪽은 그 버킷을 만들고 그림을 올린 뒤, **올린 그림이 공개 주소로 열리는지** 확인하는 절차입니다. 앱이 그림을 받아 화면에 보이는 코드(`app/images.py`)와 실제 신고로 고친 과정은 09-3 에 있습니다.

## 이 장에서 배울 것

- `figures` 버킷 만들기(Public)와 경로 규칙: `aihub/b/…`, `ebsi/h1/…`
- `FIGURE_BASE_URL` 형식: `…/storage/v1/object/public/figures`
- 읽기 전용 도구로 공개 주소가 열리는지 확인하기
- 응답 코드(200·400·403·404)로 원인 가리기

## 다룰 소스코드

앱 저장소(`math20261127`) 기준 경로입니다.

- `scripts/19_check_storage.py` 의 `head`, `main` — 읽기 전용 확인 도구
- `app/images.py` 의 `_base_url`, `_fetch` — 주소 앞뒤 공백 제거, 내 PC 의 그림 폴더로 대신 읽기


## 1. 왜 문항보다 그림이 먼저인가

12장 첫 쪽의 순서표에서 그림 올리기(3)는 문항 적재(4)보다 앞입니다. 문항을 먼저 적재하면 학생 화면에 `figure_path` 가 있는 문항이 나오는데, Storage 에는 아직 파일이 없어 **그림 자리가 빈 채로** 문제가 나옵니다. 이 앱은 그림을 못 읽어도 풀이는 계속되게 만들었기 때문에(09-3) 화면이 깨지지는 않지만, 학생은 그림 없이 풀 수 없는 문제를 받게 되고 "그림이 안 나와요" 신고가 들어옵니다. 12-08 에 실제로 받은 같은 증상의 신고는 원인이 달랐습니다(주소에 섞인 공백, 한 번 실패한 그림을 기억해 두던 캐시 — 09-3). 그 캐시 때문에, 예전에는 그림을 늦게 올리면 **Space 를 다시 켤 때까지** 그 그림이 계속 안 보였습니다. 지금은 고쳤지만, 순서를 지키면 이런 일 자체가 생기지 않습니다.

## 2. 버킷과 경로 규칙

### 2-1. 버킷 만들기

Supabase → **Storage → New bucket** → 이름 `figures`, **Public bucket** 켜기 → Create.

- **Public** 이어야 앱이 키 없이 주소만으로 그림을 받습니다. Private 이면 모든 요청에 서명이 필요해 앱 코드가 달라집니다.
- 공개해도 되는 까닭: 그림은 문제의 일부를 자른 것이라 **학생 정보가 없습니다.** 다만 AI Hub·EBSi 이용 조건 때문에 이 주소를 다른 곳에 퍼뜨리지는 않습니다.
- 학생 명단·풀이 기록 같은 개인정보는 Storage 에 두지 않습니다. 그것은 RLS 로 잠근 DB 표에만 있습니다(12-1).

### 2-2. 경로 규칙

문항 파일의 그림 경로와 Storage 의 경로가 **글자 하나까지** 같아야 합니다.

| 출처 | 문항의 경로(예) | 내 PC 의 파일 | 올리는 곳(버킷 안) |
|---|---|---|---|
| AI Hub 그림 문항 | `aihub/b/m1_000630_1.png` | `data\aihub_normalized\figures\m1_000630_1.png` | `aihub/b/` 폴더에 파일들 |
| EBSi 모의고사 | `ebsi/h1/2025_10_hs1/q29_fig1.png` | `data\ebsi\figures\2025_10_hs1\q29_fig1.png` | `ebsi/h1/` 폴더에 **회차 폴더째** |

- Storage 화면에서 `aihub` → `b` 폴더를 만들고 그 안에 PNG 들을, `ebsi` → `h1` 폴더를 만들고 그 안에 회차 폴더들을 끌어다 놓습니다.
- 경로의 `/` 는 폴더처럼 보이지만 실제로는 **이름의 일부**입니다(15-9 의 5-1). `aihub/b/` 를 빼먹고 버킷 맨 위에 올리면 파일은 있어도 경로가 달라 "없음" 이 됩니다.
- **대소문자도 다르면 다른 파일**입니다. Windows 탐색기는 `.PNG` 와 `.png` 를 같게 보지만 Storage 는 다르게 봅니다(2권 10-10 의 4단계).

### 2-3. `FIGURE_BASE_URL`

앱은 `FIGURE_BASE_URL + "/" + 경로` 로 그림을 받습니다.

```text
https://〈프로젝트〉.supabase.co/storage/v1/object/public/figures/aihub/b/m1_000630_1.png
└──────────────────── FIGURE_BASE_URL ─────────────────────────┘ └───── figure_path ─────┘
```

`FIGURE_BASE_URL` 은 **버킷 이름 `figures` 로 끝납니다.** Space 의 Variable 로 넣습니다(12-4).

```python
def _base_url() -> str:
    """FIGURE_BASE_URL (Space 변수에 붙여 넣을 때 섞이는 앞뒤 공백·줄바꿈·끝의 / 는 지움. 공백이 남으면 Storage 가 400)"""
    return os.environ.get("FIGURE_BASE_URL", "").strip().rstrip("/")
```

값 끝에 `/` 를 붙이거나, 복사하면서 공백·줄바꿈이 섞여도 코드가 지웁니다. 이 한 줄은 실제 사고에서 나왔습니다. Space 변수에 붙여 넣을 때 섞인 공백·줄바꿈 때문에 그림 요청이 400 으로 실패한 것으로 보고 고쳤고, 고친 뒤 그림이 보였습니다(09-3 4절·15-1, 테스트 `test_base_url_whitespace_is_stripped`).

### 2-4. `FIGURE_BASE_URL` 이 없을 때: 내 PC 폴더에서

```python
LOCAL_MAP = {"ebsi/h1/": ROOT / "data" / "ebsi" / "figures",
             "aihub/b/": ROOT / "data" / "aihub_normalized" / "figures"}     # AI Hub B 그림 문항 (22_aihub_b_figures.py)
...
    for prefix, folder in LOCAL_MAP.items():
        if path.startswith(prefix):
            f = folder / path[len(prefix):]
            if f.is_file():
                return Image.open(f).convert("RGB")
    raise FileNotFoundError(path)
```

`FIGURE_BASE_URL` 을 넣지 않으면 앱은 경로 앞부분(`aihub/b/`, `ebsi/h1/`)을 내 PC 의 그림 폴더로 바꿔 읽습니다. 그래서 11-1·11-2 의 test 환경에서는 Storage 없이도 그림이 보입니다. 거꾸로 말하면, **내 PC 에서 그림이 보인다고 Storage 에 올라간 것은 아닙니다.** 운영 전에 3절의 확인을 따로 합니다.


## 3. 올린 그림이 열리는지 확인: `19_check_storage.py`

수천 장을 끌어다 놓다 보면 몇 장, 또는 폴더 하나를 빠뜨리기 쉽습니다. 화면으로는 찾기 어려우므로 **내 PC 의 그림 목록과 공개 주소를 하나씩 맞춰 보는** 도구를 씁니다. 아무것도 쓰지 않고 읽기만 합니다.

```python
def head(url: str) -> int:
    req = urllib.request.Request(url, method="HEAD")
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception:
        return -1
```

- **`HEAD` 요청**: 파일 내용은 받지 않고 "있는지(응답 코드)" 만 묻습니다. 1,371장을 확인해도 내려받는 양이 거의 없습니다.
- 오류도 예외로 터뜨리지 않고 **응답 코드로 돌려줍니다.** 어느 파일이 어떤 이유로 안 열리는지 끝까지 모아서 보여 주기 위해서입니다.

```python
    files = sorted(p for p in a.dir.glob(f"*_hs{a.grade}/*.png"))
    ...
    rels = [f"ebsi/h{a.grade}/{p.parent.name}/{p.name}" for p in files]
    print(f"확인할 파일 {len(rels)}개 (회차 폴더 {len({p.parent.name for p in files})}개)")
    with ThreadPoolExecutor(max_workers=16) as ex:
        codes = list(ex.map(lambda r: head(f"{base}/{r}"), rels))
    bad = [(r, c) for r, c in zip(rels, codes) if c != 200]
```

- 내 PC 의 `data\ebsi\figures\*_hs1\*.png` 에서 **Storage 경로를 만들어** 그대로 묻습니다. 2-2 의 경로 규칙이 코드에 들어 있는 셈입니다.
- **`ThreadPoolExecutor(max_workers=16)`**: 16개씩 동시에 물어봅니다. 한 장에 0.1초씩 1,371장을 차례로 물으면 2분이 넘지만, 동시에 물으면 수 초면 끝납니다.
- 200 이 아닌 것은 **회차 폴더별로 묶어** 보여 줍니다. 폴더 하나를 통째로 빠뜨렸는지, 몇 장만 빠졌는지 한눈에 보입니다.

### 3-1. 실행과 결과 읽기

```powershell
$env:SUPABASE_URL = "https://〈프로젝트〉.supabase.co"      # 06 적재 때 넣은 값 그대로
python scripts\19_check_storage.py --grade 1
```

`SUPABASE_URL` 만 있으면 `…/storage/v1/object/public/figures` 를 붙여 씁니다. `FIGURE_BASE_URL` 이 있으면 그것을 먼저 씁니다. 둘 다 없으면 멈춥니다.

```text
[중단] 환경변수 SUPABASE_URL (또는 FIGURE_BASE_URL) 을 먼저 설정하세요.
```

집필 때는 실제 Storage 에 손대지 않으려고, 내 PC 에 Storage 와 같은 경로 구조로 파일을 두고 간단한 웹 서버(`python -m http.server`)를 띄워 시험했습니다. 일부러 회차 폴더 하나(`2024_06_hs1`)와 다른 회차의 두 장을 빼 두었습니다.

```text
PS> $env:FIGURE_BASE_URL = "http://localhost:7865/storage/v1/object/public/figures"
PS> python scripts\19_check_storage.py --grade 1
확인할 파일 1371개 (회차 폴더 28개)
정상 1325개 / 문제 46개
  2024_06_hs1: 44개 없음/열리지 않음 (예: ebsi/h1/2024_06_hs1/q01.png, 응답 404)
  2025_10_hs1: 2개 없음/열리지 않음 (예: ebsi/h1/2025_10_hs1/q01.png, 응답 404)
  응답 400/404 = 파일이 없음(업로드 누락·경로 다름), 403 = 버킷이 Public 이 아님
```

빠뜨린 폴더 하나(44장)와 두 장을 정확히 찾았습니다. 모두 올리면 마지막 줄이 이렇게 바뀝니다.

```text
모두 정상입니다. FIGURE_BASE_URL = https://〈프로젝트〉.supabase.co/storage/v1/object/public/figures
```

이 줄의 주소를 그대로 Space 의 `FIGURE_BASE_URL` 에 넣으면 됩니다.

### 3-2. 응답 코드로 원인 가리기

| 응답 | 뜻 | 할 일 |
|---|---|---|
| 200 | 열림 | — |
| **400** | Supabase Storage 에서 **파일이 없음** (`{"error":"not_found"}`) | 빠진 파일 올리기, 경로(폴더·대소문자) 확인 |
| 404 | 일반 웹 서버에서 파일이 없음(위 시험 서버) | 같음 |
| 403 | 버킷이 Public 이 아님 | 버킷 설정에서 Public 켜기 |
| -1 | 연결 자체가 안 됨 | 주소(`SUPABASE_URL`) 오타, 인터넷 연결 |

Supabase Storage 는 파일이 없을 때 404 가 아니라 **400** 을 돌려줍니다. "요청이 잘못됐다" 로 읽기 쉬워서 처음에 원인 찾기가 늦어졌습니다. 그래서 도구의 안내와 앱의 `[그림 실패]` 로그(12-5)가 "400 = 파일이 없음" 이라고 적어 둡니다.

### 3-3. AI Hub 그림(`aihub/b/`)은

`19_check_storage.py` 는 EBSi 그림의 폴더 구조(`*_hsN/`)에 맞춰 만들었습니다. AI Hub 그림 문항은 **문항 파일에 적힌 경로를 읽어** 같은 방식으로 확인합니다. 그 도구(`check_figs.py`)와 실행 결과는 2권 08-5 에 있습니다. 원리는 같습니다: 목록을 만들고 → `HEAD` 로 묻고 → 200 이 아닌 것을 모아 보여 줌.


## 4. 마지막 확인: 화면에서

도구가 "모두 정상" 이어도, 배포 뒤 학생 계정으로 그림 문항 하나를 직접 열어 봅니다(12-5). 그림이 안 보이면 Space 의 Logs 에서 `[그림 실패]` 줄을 찾습니다. 그 줄에 요청한 **주소 전체**와 Storage 가 돌려준 **이유**가 함께 남습니다(09-3).

## 핵심 설명

- **그림 먼저, 문항 나중.** 반대 순서면 학생이 그림 없는 그림 문항을 받습니다.
- **경로가 곧 약속.** 문항의 `figure_path` 와 Storage 경로가 폴더·대소문자까지 같아야 합니다. `FIGURE_BASE_URL` 은 버킷 이름으로 끝납니다.
- **내 PC 에서 보인다 ≠ 올라갔다.** `FIGURE_BASE_URL` 이 없으면 앱은 내 PC 폴더에서 읽습니다. Storage 는 따로 확인합니다.
- **확인은 읽기 전용 도구로.** `HEAD` 요청을 동시에 보내 수천 장을 수 초에 확인하고, 빠진 것을 폴더별로 묶어 보여 줍니다.
- **400 은 "없음".** Supabase Storage 의 400 은 대개 파일이 없다는 뜻입니다.

## 직접 해 보기

1. `figures` 버킷을 만들고 그림 몇 장만 올린 뒤 `19_check_storage.py` 를 실행해, 빠진 것이 폴더별로 묶여 나오는지 봅니다.
2. 버킷의 Public 을 잠깐 끄고 다시 실행해 응답 코드가 어떻게 바뀌는지 3-2 의 표와 비교합니다(확인 뒤 다시 켜기).
3. 브라우저 주소창에 3-1 의 "예" 주소를 직접 넣어, Storage 가 돌려주는 본문(`not_found`)을 눈으로 봅니다.

## 2권에서 더 보기

- 2권 08-5 "문항과 그림 올리기": 버킷 만들기 화면, `check_figs.py` 로 AI Hub 그림 확인.
- 2권 10-10 4단계: 버킷·객체·경로, 대소문자 차이를 손으로 해 보기.
