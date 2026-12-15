내려받은 폴더에는 이름이 비슷한 zip 이 64개 있습니다. 이 쪽에서는 파일 이름을 읽는 법을 익히고, 스크립트가 그 파일들을 어떻게 찾아 여는지 봅니다.

## 이 장에서 배울 것

- `TS_`·`VS_`(원천: 문항 이미지)와 `TL_`·`VL_`(라벨: JSON)의 차이
- 파일 이름의 번호: 01~04 초등 3~6학년, 05~07 중1~3, 08 고1
- 원천 이미지와 라벨 JSON 이 짝을 이루는 방법
- `.zip.part0` 이라는 이름과, 스크립트가 찾는 패턴의 차이
- 압축을 풀지 않고 zip 안의 파일을 읽는 코드

## 1. 파일 이름 읽기

```
TL_05.중학교_1학년_01.객관식.zip.part0
││ ││ │           │  │      └─ 확장자 (03-2 의 5절)
││ ││ │           │  └─ 문항 유형: 01.객관식 / 02.주관식
││ ││ │           └─ 학년
││ ││ └─ 학교급
││ └┴─ 학년 번호: 01~04 초등 3~6학년, 05~07 중1~3, 08 고1
│└─ S = Source(원천), L = Label(라벨)
└─ T = Training(학습용), V = Validation(검증용)
```

| 앞 글자 | 뜻 | 들어 있는 것 | 크기 (전체) |
|---|---|---|---|
| `TS_`, `VS_` | 원천데이터 | 문항 한 개를 찍은 이미지(PNG) | 약 850 MB |
| `TL_`, `VL_` | 라벨링데이터 | 그 이미지를 글자로 옮긴 JSON | 약 20 MB |

원천 이미지는 교재 한 문항을 통째로 찍은 그림입니다. 라벨 JSON 에는 그 그림을 사람이 글자와 수식(LaTeX)으로 옮긴 내용과, 그림 안에서 각 부분(문항, 정답, 해설 …)의 **위치(상자 좌표)** 가 들어 있습니다.

**핵심 설명: Training 과 Validation 을 어떻게 쓰는가**

AI 를 학습시킬 때는 Training 으로 학습하고 Validation 으로 성능을 잽니다. 우리는 AI 를 학습시키지 않고 **문항 자체**를 쓰므로 둘을 구분할 필요가 없습니다. 두 묶음을 모두 문항으로 씁니다. 다만 어느 묶음에서 왔는지는 기록해 둡니다(`split` 값). 같은 문항이 두 묶음에 중복으로 들어 있는지 확인할 때 필요하기 때문입니다. 실제로 확인해 보니 중복은 0개였습니다(4장 보고서의 `중복 source_ref 0개`).

**라벨 쪽이 훨씬 작습니다.** 들여다보기(03-3)와 전수 조사(03-4), 정규화(4장)는 모두 **라벨 zip(약 20 MB)만** 읽습니다. 원천 이미지 zip 은 그림 문항의 그림을 잘라 낼 때(5장)만 엽니다.

## 2. 원천과 라벨의 짝

zip 안을 보면 짝이 분명합니다.

```
VS_05.중학교_1학년_01.객관식.zip.part0  (원천)
   /S3_중등_1_020105.png
   /S3_중등_1_020058.png
   ...
VL_05.중학교_1학년_01.객관식.zip.part0  (라벨)
   /S3_중등_1_020105.json
   /S3_중등_1_020058.json
   ...
```

파일 이름(`S3_중등_1_020105`)이 같으면 같은 문항입니다. 이 이름은 라벨 JSON 안의 `source_data_info.source_data_name` 과도 같습니다. 이 책에서는 이 이름을 **`source_ref`** 라고 부르고, 문항의 영구 이름표로 씁니다(02-1 의 06 적재). DB 가 붙이는 번호는 다시 적재하면 바뀔 수 있지만, 이 이름은 원본에서 오므로 바뀌지 않습니다.

## 3. 스크립트가 라벨 zip 을 찾는 법

정규화 스크립트(04)는 폴더 하나만 받으면 그 아래의 라벨 zip 을 모두 찾아 읽습니다.

```python
PATTERNS = ("TL_*.zip", "VL_*.zip", "TL_*.zip.part0", "VL_*.zip.part0")   # AI Hub 다운로드는 .zip.part0 이름(통째 zip)
```

```python
def iter_label_files(root: Path, limit: int | None, school: str | None = None):
    """root 아래 라벨 zip 안의 JSON 을 하나씩. school(예: '초등학교')을 주면 zip 이름에 그 글자가 든 것만 읽는다."""
    n = 0
    zips = sorted({p for pat in PATTERNS for p in root.rglob(pat)})
    if school:
        zips = [z for z in zips if school in z.name]
    for zpath in zips:
        split = "training" if zpath.name.upper().startswith("TL_") else "validation"
        with zipfile.ZipFile(zpath) as zf:
            for info in zf.infolist():
                if info.is_dir() or not info.filename.lower().endswith(".json"):
                    continue
                data = read_json(zf.read(info))
                yield data, {"split": split, "zip": zpath.name, "json": info.filename}
                n += 1
                if limit and n >= limit:
                    return
```

**핵심 설명**

- **`root.rglob(pat)`** 는 하위 폴더까지 모두 뒤집니다. 그래서 `--root` 에 `1.데이터` 폴더를 주든 그 위 폴더를 주든 됩니다. `Training\02.라벨링데이터` 같은 깊은 구조를 코드에 적어 두지 않아도 됩니다.
- **`TL_`, `VL_` 로 시작하는 것만** 찾으므로 원천 zip(`TS_`, `VS_`)은 자연스럽게 빠집니다. 850 MB 를 읽지 않습니다.
- **집합(`{...}`)으로 모읍니다.** 패턴 네 개가 같은 파일을 두 번 찾더라도 한 번만 읽습니다.
- **`yield` 로 하나씩 돌려줍니다.** 1만 8천 개의 JSON 을 한꺼번에 메모리에 올리지 않고, 하나 읽고 처리하고 다음 것을 읽습니다.
- **`limit`** 은 맛보기용입니다. `--limit 500` 으로 앞의 500개만 처리해 보고, 결과가 괜찮으면 전체를 돌립니다. 전체 처리는 몇 분이 걸리지만 500개는 몇 초입니다.
- **`school`** 은 초등을 추가할 때 넣었습니다(7장). `--school 초등학교` 를 주면 zip 이름에 '초등학교'가 든 것만 읽어, 이미 처리한 중·고등 결과를 건드리지 않고 초등만 따로 만들 수 있습니다.
- **어느 zip 의 어느 파일에서 왔는지**를 함께 돌려줍니다. 문항에 이상이 있으면 원본을 바로 찾아갈 수 있습니다.

### JSON 을 읽을 때 글자 인코딩 대비

```python
def read_json(raw: bytes) -> dict | None:
    for enc in ("utf-8-sig", "utf-8", "cp949"):
        try:
            return json.loads(raw.decode(enc))
        except Exception:
            continue
    return None
```

**핵심 설명**

- 공공 데이터는 파일마다 저장 방식이 다를 수 있습니다. 맨 앞에 BOM(보이지 않는 표시 글자)이 붙은 UTF-8, 그냥 UTF-8, 옛 한글 인코딩(cp949)을 차례로 시도합니다.
- **`utf-8-sig` 를 먼저** 시도하는 것이 요령입니다. BOM 이 붙은 파일을 그냥 `utf-8` 로 읽으면 첫 글자가 이상해져 JSON 해석이 실패합니다. `utf-8-sig` 는 BOM 이 없어도 잘 읽으므로 먼저 써도 손해가 없습니다.
- 세 가지가 모두 실패하면 `None` 을 돌려주고, 부르는 쪽이 "해석 실패"로 셉니다. 한 파일 때문에 전체 처리가 멈추지 않게 합니다. 실제 조사 결과 해석 실패는 0개였습니다(03-4).

## 4. 원천 이미지 zip 을 여는 법

그림 문항의 그림을 자르는 22번 스크립트는 원천 zip 을 엽니다.

```python
RAW = Path("D:/AIHub_Data/download/30.수학_교과_문제_풀이과정_데이터/3.개방데이터/1.데이터")
...
def open_zip(name: str, cache: dict):
    if name not in cache:
        split = "Training" if name.startswith("TS_") else "Validation"
        hits = glob.glob(str(RAW / split / "01.원천데이터" / f"{name}*"))
        cache[name] = zipfile.ZipFile(hits[0]) if hits else None
    return cache[name]
```

**핵심 설명**

- **`cache`** 에 한 번 연 zip 을 보관합니다. 그림 문항 수천 개가 같은 zip 몇 개에 들어 있으므로, 문항마다 zip 을 새로 열면 매우 느립니다.
- **`f"{name}*"`** 처럼 이름 뒤에 `*` 를 붙여 찾습니다. 같은 zip 이 `.zip` 으로 저장되어 있든 `.zip.part0` 으로 저장되어 있든 찾습니다.
- **`RAW` 의 기본값은 필자의 PC 경로입니다.** 이 스크립트를 처음 쓸 때는 한 PC 에서만 돌릴 생각이라 경로를 코드에 고정해 두었습니다. 나중에 교사 연수용 실습 압축파일을 만들면서 `--raw`(원천 zip 이 있는 `1.데이터` 폴더)와 `--fig-dir`(잘라 낸 그림을 둘 폴더) 인자를 더했습니다. 다른 PC 에서는 `--raw "〈1.데이터 폴더〉"` 를 주면 됩니다(05-3). 독자가 만든다면 처음부터 인자로 받기를 권합니다.

## 5. `.zip.part0` 은 무엇인가

AI Hub 에서 받은 파일은 이름이 `.zip.part0` 으로 끝납니다. 보통 `part0`, `part1`, … 은 큰 파일을 여러 조각으로 나눈 것을 뜻합니다. 그래서 처음에는 "조각을 합쳐야 하나?" 하고 망설였습니다. 확인해 보니 이 데이터는 **조각이 `part0` 하나뿐이고, 그 자체로 완전한 zip** 이었습니다.

```powershell
python -c "import zipfile, sys; print(zipfile.is_zipfile(sys.argv[1]))" "〈경로〉\VL_05.중학교_1학년_01.객관식.zip.part0"
# True
```

파이썬의 `zipfile` 은 확장자를 보지 않고 파일 내용으로 zip 인지 판단합니다. 그래서 이름을 바꾸지 않아도 그대로 열립니다.

**문제는 파일을 찾는 단계입니다.** 처음 만든 도구들은 `*.zip` 패턴으로 파일을 찾았습니다. 필자가 처음 작업한 폴더(`D:\수학`)의 파일은 이름이 `.zip` 이었습니다. 그런데 초등을 추가하려고 새로 받은 폴더의 파일은 `.zip.part0` 이었습니다. 그러자 도구가 "일치하는 zip 이 없습니다"라고 했습니다.

| 도구 | 찾는 패턴 | `.zip.part0` 를 찾는가 |
|---|---|---|
| `04_normalize_aihub.py` | `TL_*.zip`, `TL_*.zip.part0` 등 4개 | 예 (초등 추가 때 패턴을 더함) |
| `22_aihub_b_figures.py` | `{이름}*` | 예 |
| `peek_aihub_zip.py` | `{패턴}.zip` | **아니요** |
| `survey_aihub_labels_v3.py` | `TL_*.zip`, `VL_*.zip` | **아니요** |

04 는 `PATTERNS` 에 `.zip.part0` 두 줄을 더해 해결했습니다. 들여다보기와 전수 조사 도구는 처음 한 번 쓰고 끝나는 도구라 고치지 않았습니다. 이 두 도구를 쓸 때는 **라벨 zip 만 `.zip` 이름으로 복사한 폴더**를 따로 만들어 줍니다. 라벨 zip 은 20 MB 정도라 복사해도 부담이 없습니다. 원본 폴더의 이름을 바꾸지 않는 이유는 `download` 를 읽기 전용으로 두기로 했기 때문입니다(03-1).

```powershell
$D = "D:\AIHub_Data\download\30.수학_교과_문제_풀이과정_데이터\3.개방데이터\1.데이터"
$L = "D:\AIHub_Data\labels_zip"
New-Item -ItemType Directory -Force $L | Out-Null
Get-ChildItem $D -Recurse -File -Include "TL_*.zip.part0", "VL_*.zip.part0" |
    ForEach-Object { Copy-Item $_.FullName (Join-Path $L ($_.Name -replace '\.part0$', '')) }
(Get-ChildItem $L).Count     # 32
```

**교훈**: 외부 데이터의 파일 이름은 바뀔 수 있습니다. 파일을 찾는 패턴을 너무 좁게 잡지 말고, 아무것도 찾지 못했을 때는 조용히 넘어가지 말고 **분명히 알려 주게** 만듭니다. `peek_aihub_zip.py` 는 `[알림] 일치하는 zip 이 없습니다` 를 출력해 주었기 때문에 원인을 바로 찾을 수 있었습니다.

## 직접 해 보기

라벨 zip 과 원천 zip 이 짝을 이루는지 확인해 봅니다. 같은 학년·유형의 두 zip 에서 앞의 파일 이름 세 개를 비교합니다.

```powershell
$D = "D:\AIHub_Data\download\30.수학_교과_문제_풀이과정_데이터\3.개방데이터\1.데이터"
python -c "import zipfile, sys; [print([i.filename for i in zipfile.ZipFile(p).infolist()[:3]]) for p in sys.argv[1:]]" `
    (Get-ChildItem "$D\Validation\02.라벨링데이터\VL_05*객관식*").FullName `
    (Get-ChildItem "$D\Validation\01.원천데이터\VS_05*객관식*").FullName
```

`.json` 과 `.png` 의 이름 부분이 같은 문항 번호(`S3_중등_1_…`)로 나오면 짝이 맞는 것입니다. zip 안의 순서가 서로 다를 수는 있으니, 이름이 바로 같은 줄에 나오지 않아도 걱정하지 않아도 됩니다.
