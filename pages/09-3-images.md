AI Hub B 등급 문항(그래프·도형)과 EBSi 문항에는 그림이 있습니다. DB 에는 그림 파일 자체가 아니라 `aihub/b/…png`, `ebsi/h1/2025_10_hs1/q29_fig1.png` 같은 **상대 경로**만 들어 있습니다. `app/images.py` 는 이 경로로 그림을 찾아 화면에 넘깁니다. 85줄짜리 작은 파일이지만, 12-08 학생 신고 두 건을 거치며 두 번 고쳐졌습니다.

## 이 장에서 배울 것

- `FIGURE_BASE_URL` 이 있으면 Storage, 없으면 로컬 폴더
- 실패는 캐시하지 않고 성공만 기억
- 실패 이유를 Logs 에 남기기
- 여러 장을 세로로 이어 붙이기(`load_stack`)

## 1. 어디서 읽는가

```python
"""문제·해설 그림 불러오기. DB 에는 Storage 기준 상대 경로(예: ebsi/h1/2025_10_hs1/q29_fig1.png)만 들어 있다.

어디서 읽는지 (환경변수)
    FIGURE_BASE_URL     설정하면 이 주소 + 경로로 내려받음.
                        예: https://<프로젝트>.supabase.co/storage/v1/object/public/<버킷>
    (설정 안 하면)      내 PC: 'ebsi/h1/' 는 data/ebsi/figures/, 'aihub/b/' 는 data/aihub_normalized/figures/ 에서 찾음 (개발·시험용)
여러 장이면 세로로 이어 붙인 그림 한 장으로 돌려준다(화면에 Image 하나로 보이게). 못 읽으면 None — 그림이 없어도 풀이는 계속됨.
"""
```

| 환경 | `FIGURE_BASE_URL` | 그림 위치 |
|---|---|---|
| test(내 PC, 11장) | 비움 | `data/ebsi/figures/`, `data/aihub_normalized/figures/` |
| production(HF Space, 12장) | `https://<프로젝트>.supabase.co/storage/v1/object/public/figures` | Supabase Storage 의 `figures` 버킷(12-3) |

**DB 에는 상대 경로만** 둔 까닭은 그림을 옮겨도 DB 를 고치지 않기 위해서입니다. 버킷 주소가 바뀌어도 Space 변수 한 줄만 바꾸면 됩니다.

## 2. 읽기와 캐시

```python
UA = {"User-Agent": "math-tutor/1.0"}      # 기본 'Python-urllib' 은 CDN 이 막는 경우가 있어 이름을 붙임


def _base_url() -> str:
    """FIGURE_BASE_URL (Space 변수에 붙여 넣을 때 섞이는 앞뒤 공백·줄바꿈·끝의 / 는 지움. 공백이 남으면 Storage 가 400)"""
    return os.environ.get("FIGURE_BASE_URL", "").strip().rstrip("/")


@lru_cache(maxsize=512)
def _fetch(path: str):
    """그림 한 장. 못 읽으면 예외를 던진다 -> lru_cache 는 예외를 기억하지 않으므로 실패는 다음에 다시 시도된다.
    (전에는 실패한 None 까지 기억해서, Storage 업로드 전이나 일시 오류 때 한 번 실패한 그림이 Space 재시작 전까지 안 보였음)"""
    from PIL import Image
    base = _base_url()
    if base:
        req = urllib.request.Request(f"{base}/{path}", headers=UA)
        with urllib.request.urlopen(req, timeout=15) as r:
            return Image.open(io.BytesIO(r.read())).convert("RGB")
    for prefix, folder in LOCAL_MAP.items():
        if path.startswith(prefix):
            f = folder / path[len(prefix):]
            if f.is_file():
                return Image.open(f).convert("RGB")
    raise FileNotFoundError(path)
```

- `@lru_cache(maxsize=512)`: 한 번 읽은 그림은 **최근 512장까지 기억**합니다. 학생 여러 명이 같은 문제를 풀 때마다 Storage 에서 다시 내려받지 않게 하기 위함입니다.
- 읽지 못하면 `None` 을 돌려주지 않고 **예외를 던집니다.** 이것이 아래 고친 이야기의 핵심입니다.

## 3. 12-08 신고 ①: 한 번 실패한 그림이 계속 안 보였다

학생들이 "그림이 안 보여요" 라고 신고한 문항이 8개였습니다(AI Hub B 5개, EBSi 3개). 확인해 보니 DB 의 그림 경로는 맞았고, Storage 의 공개 주소도 브라우저에서 열렸습니다. 그런데 앱에서는 보이지 않았습니다.

원인은 캐시였습니다. 고치기 전 코드는 이런 모양이었습니다.

```python
@lru_cache(maxsize=512)
def _load_one(path: str):
    ...
    try:
        ...
        if base:
            with urllib.request.urlopen(f"{base}/{path}", timeout=15) as r:
                return Image.open(io.BytesIO(r.read())).convert("RGB")
        ...
    except Exception:
        return None
```

`lru_cache` 는 함수가 **돌려준 값**을 기억합니다. 실패해서 돌려준 `None` 도 기억합니다. 그래서 Storage 에 그림을 올리기 전이나 잠깐 네트워크가 끊겼을 때 한 번 실패한 그림은, Space 를 다시 시작할 때까지 계속 `None` 이었습니다.

고친 방법은 함수를 둘로 나누는 것입니다.

| 함수 | 캐시 | 실패하면 |
|---|---|---|
| `_fetch` | 있음 | **예외를 던짐** → `lru_cache` 는 예외를 기억하지 않음 |
| `_load_one` | 없음 | 예외를 잡아 로그를 남기고 `None` |

성공한 그림만 기억되고, 실패한 그림은 다음 학생이 열 때 다시 시도됩니다. 기본 이름(`Python-urllib`)을 막는 CDN 이 있어 `User-Agent` 도 붙였습니다.

## 4. 12-08 신고 ②: Storage 가 400 을 돌려줬다

캐시를 고쳐 배포했는데도 HF Space 에서는 그림이 보이지 않았습니다. 그래서 실패 이유를 Logs 에 자세히 남기게 했습니다.

```python
def _load_one(path: str):
    path = (path or "").strip().lstrip("/")
    if not path or ".." in path:
        return None
    try:
        return _fetch(path)
    except Exception as e:
        # HF Logs 에서 원인 확인용. 공개 주소(키·토큰 없음)와 Storage 가 돌려준 이유(본문 앞부분)를 함께 남긴다.
        # Supabase Storage 는 파일·버킷이 없을 때 404 가 아니라 400 + {"error":"not_found"} 를 돌려준다.
        why = ""
        if isinstance(e, urllib.error.HTTPError):
            try:
                why = " | " + e.read(300).decode("utf-8", "replace").replace("\n", " ")
            except Exception:
                pass
        base = _base_url()
        url = f" | 주소 {base}/{path}" if base else ""
        print(f"[그림 실패] {path}: {type(e).__name__} {e}{why}{url}")
        return None
```

첫 수정 뒤 Logs 에는 `[그림 실패] aihub/b/m3_013134_1.png: HTTPError 400` 만 찍혔습니다. DB 의 그림 경로는 정상이었고 같은 공개 주소는 브라우저에서 열렸으므로, 앱이 만든 주소만 달랐다는 뜻입니다. 앱이 주소에 붙이는 것은 Space 변수 `FIGURE_BASE_URL` 하나뿐이라, 값을 붙여 넣을 때 **앞뒤 공백이나 줄바꿈이 함께 들어간** 것으로 보았습니다. 그래서 `_base_url()` 에서 `.strip()` 으로 앞뒤 공백을 지우고, 위처럼 실패 로그에 요청 주소와 Storage 응답 본문을 함께 남기게 했습니다(두 가지를 한 커밋 `0442417` 에서). 고쳐서 배포한 뒤 HF 에서 그림이 보이는 것을 확인했습니다. 이 과정은 15-1 에서 자세히 따라갑니다.

이 일에서 배운 점:

- **Storage 는 파일이 없어도 404 가 아니라 400 을 돌려줍니다.** 400 만 보면 "요청이 잘못됐다" 로 읽히기 쉬우므로, 본문(`{"error":"not_found"}`)을 함께 남겨야 원인이 보입니다.
- **로그에는 공개 주소만** 남깁니다. 그림 버킷은 공개 버킷이라 주소에 키나 토큰이 없습니다. 비밀 값이 들어가는 주소였다면 로그에 남기면 안 됩니다.
- 붙여 넣은 설정값의 공백은 흔한 실수입니다. 코드에서 한 번 지워 주면 같은 실수가 다시 문제를 일으키지 않습니다.

`path` 쪽도 `strip().lstrip("/")` 로 다듬고, `..` 이 들어간 경로는 요청하지 않습니다. DB 값이 잘못되어도 로컬 폴더 밖의 파일을 읽으려 하지 않게 하는 안전장치입니다.

## 5. 여러 장을 한 장으로: load_stack

```python
def load_stack(paths) -> object | None:
    """경로 목록 -> 세로로 이어 붙인 PIL 이미지 하나 (없으면 None)"""
    from PIL import Image
    ims = [im for im in (_load_one(p) for p in (paths or [])) if im is not None]
    if not ims:
        return None
    if len(ims) == 1:
        return ims[0]
    w = max(i.width for i in ims)
    h = sum(i.height for i in ims) + 16 * (len(ims) - 1)
    out = Image.new("RGB", (w, h), "white")
    y = 0
    for i in ims:
        out.paste(i, (0, y))
        y += i.height + 16
    return out
```

EBSi 문항은 그림이 두세 장인 경우가 있습니다. 화면의 `gr.Image` 는 하나라서, 여러 장을 16픽셀 간격으로 세로로 이어 붙여 한 장으로 넘깁니다. 일부만 읽혀도 읽힌 그림은 보여 주고, 하나도 없으면 `None` → 화면에서 그림 칸을 숨깁니다(09-1 `render_question`).

## 6. 테스트

`tests/test_images.py` 는 네트워크 없이 가짜 응답(`FakeResp`)으로 확인합니다.

| 테스트 | 확인하는 것 |
|---|---|
| `test_failure_is_not_cached` | 한 번 실패한 뒤 다시 부르면 **다시 요청**하고, 이번에 성공하면 그림이 나옴 |
| `test_success_is_cached_and_sends_user_agent` | 성공한 그림은 두 번째에 요청하지 않음, `User-Agent` 를 보냄 |
| `test_base_url_whitespace_is_stripped` | 변수 앞뒤 공백·줄바꿈·끝의 `/` 가 지워진 주소로 요청 |
| `test_http_error_logs_reason_from_body` | 400 응답 본문의 `not_found` 가 로그에 남음 |
| `test_bad_path_returns_none_without_request` | 빈 경로·`..` 경로는 요청하지 않음 |

```powershell
python -m unittest tests.test_images
```

```
[그림 실패] aihub/b/a.png: OSError 일시적인 네트워크 오류 | 주소 https://example.test/storage/figures/aihub/b/a.png
...
OK
```

(위 `[그림 실패]` 줄은 테스트가 일부러 실패를 만들어 찍힌 로그입니다.)

## 핵심 설명

- **캐시는 성공만.** 실패를 기억하는 캐시는 "잠깐의 실패" 를 "계속되는 실패" 로 바꿉니다. 실패는 예외로 던져 캐시를 피했습니다.
- **로그는 원인을 보이게.** 상태 코드만이 아니라 응답 본문과 실제 요청 주소를 남겨야, 배포 환경에서 원인을 찾을 수 있습니다.
- **그림이 없어도 풀이는 계속.** 그림을 못 읽으면 그림 칸만 숨기고 문제는 그대로 냅니다. 학생은 🚩 신고로 알릴 수 있습니다(09-5).

## 직접 해 보기

1. 로컬에서 `FIGURE_BASE_URL` 을 비운 채 B 그림 문항을 풀어 보고, `data/aihub_normalized/figures/` 의 파일 이름 하나를 잠시 바꿔 Logs(터미널)에 `[그림 실패]` 줄이 찍히는지 확인해 보세요. 확인한 뒤 이름을 되돌리면, 앱을 다시 시작하지 않아도 그림이 다시 보여야 합니다(실패는 캐시되지 않으므로).
2. Space 변수에 `FIGURE_BASE_URL` 을 넣을 때 끝에 `/` 를 붙였다면 어떻게 될까요? `_base_url()` 을 보고 답해 보세요.
3. `load_stack` 의 16픽셀 간격을 바꾸고 싶다면 고칠 곳이 몇 군데인지 세어 보세요. 한 곳만 고치도록 상수로 빼려면 어떻게 하면 될까요?

## 2권에서 더 보기

- 2권 08-5 문항과 그림 올리기
- 2권 10-2 문제 해결 표: 그림이 안 보일 때(`[그림 실패]`)
