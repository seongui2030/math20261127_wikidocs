데이터 설명서에 JSON 형식이 나와 있어도, **실제 파일을 직접 열어 보기 전에는 믿지 않는 것**이 좋습니다. 설명서와 실제 파일이 조금씩 다른 일이 흔하기 때문입니다. 이 쪽에서는 115줄짜리 작은 도구로 zip 을 풀지 않고 안을 들여다봅니다.

## 이 장에서 배울 것

- zip 안의 파일 목록과 확장자별 개수 보기
- 샘플 JSON 몇 개만 꺼내기
- 내용 없이 **키 구조만** 보기(`--schema`): 원문을 노출하지 않고 구조를 공유하는 방법
- 라벨 JSON 의 세 부분: `raw_data_info`, `source_data_info`, `learning_data_info`

## 1. 도구의 세 가지 쓰임

파일 맨 위 설명에 쓰임새가 모두 적혀 있습니다.

```python
"""AI Hub zip 파일 안을 들여다보는 점검 도구 (원본 zip 은 수정하지 않습니다).

예시 (저장소 루트 또는 아무 곳에서나, python 3.11 기준):

  # 1) 라벨링 zip 안에 무엇이 들어 있는지 목록 보기
  python scripts/peek_aihub_zip.py --root "D:/수학" --pattern "VL_08*"

  # 2) 샘플 JSON 2개를 samples_aihub 폴더로 꺼내기 (채팅에 올릴 파일)
  python scripts/peek_aihub_zip.py --root "D:/수학" --pattern "VL_08*" --extract 2

  # 3) 파일 자체는 올리고 싶지 않을 때: 키(항목 이름)와 값 길이만 출력 -> 그 텍스트를 붙여넣기
  python scripts/peek_aihub_zip.py --root "D:/수학" --pattern "VL_08*" --schema
"""
```

설명 중 "채팅에 올릴 파일", "그 텍스트를 붙여넣기"라는 표현이 눈에 띕니다. 이 도구는 **AI 코딩 도우미에게 데이터 구조를 알려 주려고** 만들었습니다. 도우미가 변환기를 정확히 짜려면 실제 JSON 의 모양을 알아야 합니다. 그런데 원본 파일을 통째로 대화창에 붙이면 문항 원문이 외부 서비스로 나갑니다. 그래서 3번처럼 **구조만** 뽑아 보여 주는 방법을 만들었습니다. 동료 교사나 개발자에게 도움을 청할 때도 똑같이 쓸 수 있습니다.

## 2. 코드 읽기

### zip 찾기

```python
def find_zips(root: Path, pattern: str) -> list[Path]:
    return sorted(p for p in root.rglob(f"{pattern}.zip") if p.is_file())
```

`--pattern "VL_08*"` 이면 `VL_08*.zip` 을 하위 폴더까지 찾습니다. 03-2 에서 본 것처럼 `.zip.part0` 은 찾지 못하므로, 라벨 zip 을 `.zip` 이름으로 복사한 폴더(`D:\AIHub_Data\labels_zip`)를 `--root` 로 줍니다.

### 값을 짧게 요약하기

```python
def describe_value(v: Any, max_len: int = 30) -> str:
    """값 자체는 앞부분만 보여 줍니다. (원문 전체를 노출하지 않기 위함)"""
    if isinstance(v, str):
        head = v[:max_len].replace("\n", "\\n")
        return f'str(len={len(v)}) "{head}{"..." if len(v) > max_len else ""}"'
    if isinstance(v, (int, float, bool)) or v is None:
        return f"{type(v).__name__} {v!r}"
    if isinstance(v, list):
        return f"list(len={len(v)})"
    if isinstance(v, dict):
        return f"dict(keys={len(v)})"
    return type(v).__name__
```

**핵심 설명**

- **글자는 앞 30자와 전체 길이만** 보여 줍니다. 구조를 이해하는 데는 "여기에 109자짜리 글이 있다"는 정보로 충분합니다.
- **목록과 사전은 개수만** 보여 줍니다. 안쪽은 다음 함수가 따라 들어갑니다.
- `replace("\n", "\\n")` 는 줄바꿈을 `\n` 글자로 바꿔, 출력 한 줄이 한 항목이 되게 합니다.

### 구조를 따라 내려가기

```python
def walk_schema(obj: Any, path: str = "$", depth: int = 0, max_depth: int = 6) -> list[str]:
    lines: list[str] = []
    if depth > max_depth:
        return lines
    if isinstance(obj, dict):
        for k, v in obj.items():
            lines.append(f"{path}.{k}: {describe_value(v)}")
            lines.extend(walk_schema(v, f"{path}.{k}", depth + 1, max_depth))
    elif isinstance(obj, list) and obj:
        lines.extend(walk_schema(obj[0], f"{path}[0]", depth + 1, max_depth))
    return lines
```

**핵심 설명**

- **자기 자신을 다시 부르는 함수(재귀)** 입니다. 사전을 만나면 키마다 한 줄을 쓰고, 그 값 안으로 다시 들어갑니다.
- **목록은 첫 항목만** 들어갑니다. 같은 모양의 항목이 수십 개 반복되므로 하나만 보면 됩니다. 경로에 `[0]` 이 붙는 이유입니다.
- **`$.a.b[0].c`** 같은 경로 표기는 JSONPath 라는 관례를 따랐습니다. 출력 한 줄만 보고도 그 값이 JSON 의 어디에 있는지 알 수 있고, 그대로 파이썬 코드 `data["a"]["b"][0]["c"]` 로 옮기기 쉽습니다.
- `max_depth` 는 혹시 아주 깊은 구조를 만나도 끝없이 내려가지 않게 하는 안전장치입니다.

### JSON 하나 읽기

```python
def read_json_member(zf: zipfile.ZipFile, info: zipfile.ZipInfo) -> Any:
    raw = zf.read(info)
    for enc in ("utf-8-sig", "utf-8", "cp949"):
        try:
            return json.loads(raw.decode(enc))
        except Exception:
            continue
    raise ValueError(f"JSON 해석 실패: {info.filename}")
```

03-2 의 `read_json` 과 같은 방식입니다. `zf.read(info)` 가 zip 안의 파일 하나를 **압축을 풀어 메모리로** 읽습니다. 디스크에 풀린 파일이 생기지 않습니다.

## 3. 실제로 실행해 보기

```powershell
cd D:\math20261127
python scripts\peek_aihub_zip.py --root "D:\AIHub_Data\labels_zip" --pattern "VL_05*객관식" --schema
```

실제 출력입니다. 문항 글이 나오는 한 줄은 이 책에서 가렸습니다.

```
======================================================================
VL_05.중학교_1학년_01.객관식.zip  (315 KB)
  파일 224개 | 확장자별: {'.json': 224}
   - /S3_중등_1_020085.json  (10.5 KB)
   - /S3_중등_1_020036.json  (10.9 KB)
   - /S3_중등_1_020040.json  (4.3 KB)
   - /S3_중등_1_020043.json  (8.4 KB)
   - /S3_중등_1_020038.json  (4.4 KB)
   ... 외 219개

  [구조] /S3_중등_1_020085.json
    $.raw_data_info: dict(keys=9)
    $.raw_data_info.raw_data_name: str(len=36) "1c4fc156-c7b9-4e1b-9d23-e4ad68..."
    $.raw_data_info.date: str(len=10) "2024-11-14"
    $.raw_data_info.publisher: str(len=5) "2차 저작"
    $.raw_data_info.publication_year: str(len=10) "2020-08-01"
    $.raw_data_info.school: str(len=3) "중학교"
    $.raw_data_info.grade: str(len=3) "1학년"
    $.raw_data_info.semester: str(len=3) "2학기"
    $.raw_data_info.subject: str(len=2) "수학"
    $.raw_data_info.revision_year: str(len=4) "2015"
    $.source_data_info: dict(keys=6)
    $.source_data_info.source_data_name: str(len=14) "S3_중등_1_020085"
    $.source_data_info.2009_achievement_standard: list(len=1)
    $.source_data_info.2015_achievement_standard: list(len=1)
    $.source_data_info.2022_achievement_standard: list(len=1)
    $.source_data_info.level_of_difficulty: str(len=1) "중"
    $.source_data_info.types_of_problems: str(len=3) "객관식"
    $.learning_data_info: list(len=5)
    $.learning_data_info[0].class_num: int 2
    $.learning_data_info[0].class_name: str(len=7) "문항(텍스트)"
    $.learning_data_info[0].class_info_list: list(len=2)
    $.learning_data_info[0].class_info_list[0].Type: str(len=12) "Bounding_Box"
    $.learning_data_info[0].class_info_list[0].Type_value: list(len=1)
    $.learning_data_info[0].class_info_list[0].text_description: str(len=109) "(이 책에서는 가림)"

[완료]
```

## 4. 라벨 JSON 의 세 부분

출력을 정리하면 라벨 JSON 은 세 부분으로 되어 있습니다.

| 부분 | 내용 | 이 앱에서 쓰는 곳 |
|---|---|---|
| `raw_data_info` | 원본 정보: 학교급, 학년, 학기, 출판사, 교육과정 연도 | 학년 코드(`m1` 등), 초등 학기 구분(7장) |
| `source_data_info` | 문항 정보: 이름, 성취기준(2009·2015·2022), 난이도, 유형 | `source_ref`, 단원 매핑(6장), 난이도, 객관식/주관식 |
| `learning_data_info` | 문항 이미지 안의 부분들: 문항·정답·오답·해설의 글과 위치 | 지문, 보기, 정답, 해설, 그림 위치 |

`learning_data_info` 는 목록이고, 항목마다 `class_name` 이 붙어 있습니다. 이 zip 의 224문항 전체에서 `class_name` 을 세어 보았습니다.

| class_name | 개수 | 뜻 |
|---|---|---|
| 문항(텍스트) | 224 | 지문 글 |
| 오답(텍스트) | 222 | 객관식의 틀린 보기들 |
| 해설(텍스트) | 213 | 풀이 글 |
| 문항(이미지) | 202 | 지문 안의 그림·수식 상자 |
| 정답(텍스트) | 182 | 정답(객관식이면 정답 보기) |
| 정답(이미지) | 42 | 수식이나 그림으로 된 정답 |
| 해설(이미지) | 36 | 풀이 안의 그림·수식 |
| 오답(이미지) | 2 | 그림으로 된 틀린 보기 |

난이도는 `중` 189, `하` 32, `상` 3 이었습니다.

**핵심 설명: 구조에서 읽어 낸 것들**

- **정답과 오답이 따로 저장됩니다.** 객관식 보기 ①~⑤ 가 순서대로 들어 있는 것이 아니라 "정답 보기"와 "오답 보기"로 나뉘어 있습니다. 화면에 ①~⑤ 로 보여 주려면 순서를 다시 맞춰야 합니다. 4장 정규화에서 가장 손이 많이 간 부분입니다.
- **"이미지" 상자도 글을 가지고 있습니다.** `문항(이미지)` 라고 해서 그림만 있는 것은 아닙니다. 상자 안에 수식(`formula`)이 LaTeX 로 옮겨져 있는 경우가 많습니다. 그래서 "이미지 상자가 있다 = 그림이 필요하다"로 판단하면 안 됩니다. 이 구분이 03-4 조사의 핵심 과제가 되었습니다.
- **`Type_value` 는 상자의 좌표입니다.** `[[1.91, 5.05, 1204.41, 65.05]]` 는 원천 이미지에서 그 부분의 위치(왼쪽 위 x, y, 오른쪽 아래 x, y)입니다. 그림 문항에서 그림만 잘라 낼 때 이 좌표를 씁니다(5-3).
- **성취기준이 세 교육과정으로 모두 들어 있습니다.** 이 문항은 2015 기준 `[9수05-01]`, 2022 기준 `[9수04-02]` 였습니다. 이 앱은 2022 개정 교육과정을 따르므로 2022 코드로 단원을 정합니다(6-2).
- **`revision_year` 는 2015** 입니다. 원본 교재는 2015 개정 교육과정 교재라는 뜻입니다. 2022 성취기준은 데이터를 만들면서 대응시켜 넣은 값입니다. 그래서 일부 문항은 2022 단원과 딱 맞지 않을 수 있고, 이를 `신뢰도 낮음` 으로 따로 표시했습니다(4장 보고서의 292개).
- **`class_num` 은 상자 개수와 다를 수 있습니다.** 이름만 보면 `class_info_list` 의 개수 같지만, 전수 조사에서 4만 5,572개 중 1,247개가 달랐습니다(03-4). 그래서 코드는 `class_num` 을 믿지 않고 목록을 직접 셉니다.

이 마지막 두 가지는 설명서만 읽어서는 알 수 없고, 실제 파일을 열어 보고서야 알게 된 것입니다.

## 5. 샘플 꺼내기와 주의할 점

구조를 본 다음에는 실제 JSON 몇 개를 꺼내 VS Code 로 열어 봅니다.

```powershell
python scripts\peek_aihub_zip.py --root "D:\AIHub_Data\labels_zip" --pattern "VL_05*객관식" --extract 2
```

꺼낸 파일은 `samples_aihub\VL_05.중학교_1학년_01.객관식\` 에 저장됩니다. VS Code 에서 JSON 파일을 열고 `Shift+Alt+F` 를 누르면 보기 좋게 줄이 맞춰집니다.

- `samples_aihub/` 폴더는 `.gitignore` 에 들어 있어 GitHub 에 올라가지 않습니다(01-4). 원문이 들어 있기 때문입니다.
- `--schema` 출력에도 글 앞 30자가 들어 있습니다. 공개된 곳에 붙일 때는 이 책처럼 그 부분을 가립니다.

## 직접 해 보기

1. 03-2 의 명령으로 라벨 zip 을 `.zip` 이름으로 복사합니다.
2. 고1 주관식 라벨의 구조를 봅니다. 중1 객관식과 무엇이 다른지 비교합니다(힌트: 오답 상자가 있을까요?).

```powershell
python scripts\peek_aihub_zip.py --root "D:\AIHub_Data\labels_zip" --pattern "VL_08*주관식" --schema
```

3. 초등 3학년 객관식(`VL_01*객관식`)의 `raw_data_info.semester` 값을 확인합니다. 초등은 같은 성취기준이 1학기와 2학기에 나뉘어 나오는 경우가 있어, 7장에서 이 값을 단원 구분에 씁니다.
