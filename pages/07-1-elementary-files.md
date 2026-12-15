새 데이터를 다룰 때 가장 먼저 할 일은 **코드를 고치기 전에 데이터를 보는 것**입니다. 이 쪽에서는 초등 파일이 어디에 어떤 이름으로 있는지, 라벨 JSON 에 무엇이 들어 있는지, 그리고 전수 조사로 무엇을 알게 되었는지 정리합니다.

## 이 장에서 배울 것

- 초등 파일 이름 규칙과 `.zip.part0`
- 라벨 JSON 에서 단원을 정하는 데 쓸 세 값: 학년·학기·2022 성취기준
- 전수 조사 스크립트로 문항 수·난이도·그림 비율 알아보기

## 파일 이름 규칙

AI Hub '수학 교과 문제 풀이과정 데이터'를 내려받으면 다음과 같은 폴더가 생깁니다.

```
30.수학_교과_문제_풀이과정_데이터/3.개방데이터/1.데이터/
├─ Training/
│  ├─ 01.원천데이터/   TS_01.초등학교_3학년_01.객관식.zip.part0   ← 문제 이미지(PNG)
│  └─ 02.라벨링데이터/ TL_01.초등학교_3학년_01.객관식.zip.part0   ← 라벨(JSON)
└─ Validation/
   ├─ 01.원천데이터/   VS_…
   └─ 02.라벨링데이터/ VL_…
```

| 앞 글자 | 뜻 |
|---|---|
| `TS_` / `VS_` | Training / Validation 의 **원천**(Source): 문제 이미지 |
| `TL_` / `VL_` | Training / Validation 의 **라벨**(Label): 문제 글자·정답·해설·그림 위치 |
| `01`~`04` | 초등학교 3~6학년 (`05`~`07` 중학교, `08` 고등학교 1학년) |
| `01.객관식` / `02.주관식` | 문제 유형 |

이름이 `.zip.part0` 으로 끝나지만, 열어 보면 **나뉘지 않은 온전한 zip** 입니다. 파이썬 `zipfile` 로 그대로 열립니다. 그런데 기존 정규화 스크립트는 `TL_*.zip` 만 찾았기 때문에 이 파일들을 보지 못했습니다. 07-3 에서 이 부분을 고칩니다.

## 라벨 JSON 한 개 들여다보기

라벨 zip 안의 JSON 하나를 열면 다음과 같습니다(줄임).

```json
{
  "raw_data_info": {
    "school": "초등학교", "grade": "3학년", "semester": "2학기",
    "subject": "수학", "revision_year": "2015"
  },
  "source_data_info": {
    "source_data_name": "S3_초등_3_008544",
    "2015_achievement_standard": ["[4수01-05] 곱하는 수가 한 자리 수 또는 두 자리 수인 곱셈의 …"],
    "2022_achievement_standard": ["[4수01-04] 곱하는 수가 한 자리 수 또는 두 자리 수인 곱셈의 …"],
    "level_of_difficulty": "하",
    "types_of_problems": "객관식"
  },
  "learning_data_info": [
    {"class_name": "문항(텍스트)", "class_info_list": [{"text_description": "계산 결과가 큰 것부터 …"}]},
    {"class_name": "오답(텍스트)", "class_info_list": [ … ]},
    {"class_name": "해설(텍스트)", "class_info_list": [ … ]},
    {"class_name": "문항(이미지)", "class_info_list": [{"Type_value": [[102.0, …]], … }]}
  ]
}
```

여기서 눈여겨볼 것은 세 가지입니다.

- **`grade`, `semester`**: 학년과 학기가 따로 있습니다. 초등 단원은 학기마다 다르므로 이 값이 꼭 필요합니다.
- **`2022_achievement_standard`**: 2022 개정 교육과정 성취기준 코드(`4수01-04`)가 붙어 있습니다. 원본 문제는 2015 개정 교과서에서 나왔지만(`revision_year: 2015`) 2022 코드가 함께 있어, 2022 기준으로 정리할 수 있습니다.
- **`문항(이미지)`**: 문제에 그림이 있다는 뜻이고, `Type_value` 는 원천 이미지에서 그 그림이 있는 사각형 좌표입니다. 07-5 에서 이 좌표로 그림을 잘라 냅니다.

## 전수 조사: 코드를 고치기 전에 숫자부터

라벨 zip 8개(학년 4 × 유형 2)를 Training·Validation 모두 훑어, 학년·학기·난이도·그림 여부·성취기준 코드를 세었습니다. 압축을 풀 필요 없이 zip 안의 JSON 을 바로 읽습니다.

```python
import zipfile, glob, json, re, collections

B = "D:/AIHub_Data/download/30.수학_교과_문제_풀이과정_데이터/3.개방데이터/1.데이터/"
sem, fig, codes = collections.Counter(), collections.Counter(), collections.Counter()
for split, pre in (("Training", "TL"), ("Validation", "VL")):
    for p in sorted(glob.glob(B + f"{split}/02.라벨링데이터/{pre}_0[1-4].초등학교_*")):
        z = zipfile.ZipFile(p)
        for n in z.namelist():
            if not n.endswith(".json"):
                continue
            d = json.loads(z.read(n).decode("utf-8-sig"))
            r, s = d["raw_data_info"], d["source_data_info"]
            g, se = r["grade"], r["semester"]
            sem[(g, se)] += 1
            classes = {c["class_name"] for c in d["learning_data_info"]}
            fig[(g, "문항(이미지)" in classes)] += 1
            for c in s.get("2022_achievement_standard") or []:
                m = re.match(r"\[(\d수\d\d-\d\d)\]", c.strip())
                if m:
                    codes[(g, se, m.group(1))] += 1

print(sum(sem.values()), "문항 |", len({c for _, _, c in codes}), "종 코드 |", len(codes), "개 조합")
print({g: f"{fig[(g, True)] / (fig[(g, True)] + fig[(g, False)]):.0%}" for g in sorted({g for g, _ in fig})})
for k in sorted(codes):
    if k[2] == "4수01-04":
        print(k, codes[k])
```

실행하면 이렇게 나옵니다. 아래 표의 객관식·주관식과 난이도는 같은 방법으로 `source_data_info` 의 `types_of_problems`·`level_of_difficulty` 를 세어 더했습니다.

```
8052 문항 | 89 종 코드 | 109 개 조합
{'3학년': '61%', '4학년': '83%', '5학년': '83%', '6학년': '79%'}
('3학년', '1학기', '4수01-04') 234
('3학년', '2학기', '4수01-04') 213
('4학년', '1학기', '4수01-04') 49
```

**핵심 설명**

- `glob` 패턴 `{pre}_0[1-4].초등학교_*` 가 `.zip.part0` 까지 잡습니다. 이름 끝을 `*` 로 열어 둔 덕분입니다.
- JSON 은 BOM(맨 앞의 보이지 않는 글자)이 붙은 경우가 있어 `utf-8-sig` 로 읽습니다.
- 성취기준 문자열에서 `[4수01-04]` 같은 코드만 정규식으로 뽑아 (학년, 학기, 코드) 묶음으로 셉니다. 이 묶음이 07-2 대응표의 열쇠가 됩니다.

## 조사 결과

| 학년 | 문항 | 객관식 / 주관식 | 난이도 하·중·상 | 그림 필요 |
|---|---|---|---|---|
| 3학년 | 1,853 | 1,359 / 494 | 1,657 · 189 · 7 | 61% |
| 4학년 | 1,873 | 1,374 / 499 | 1,621 · 252 · **0** | 83% |
| 5학년 | 2,060 | 1,266 / 794 | 1,701 · 346 · 13 | 83% |
| 6학년 | 2,266 | 1,352 / 914 | 1,699 · 489 · 78 | 79% |

이 표에서 세 가지 결정이 나왔습니다.

1. **그림 문항을 빼면 안 된다.** 77%가 그림 문항이라, 빼면 단원 카드 대부분이 비어 버립니다. 그림을 잘라 붙이는 과정(22번 스크립트)을 초등에도 씁니다.
2. **'상' 난이도는 거의 없다.** 4학년은 0개입니다. 앱은 문항이 있는 난이도 카드만 보여 주므로(08장 `usable_levels`) 코드를 바꿀 필요는 없지만, 선생님께 미리 알려 둘 점입니다.
3. **성취기준 코드는 89종, (학년, 학기, 코드) 조합은 109개**입니다. 같은 코드가 여러 학기에 나온다는 뜻이고, 이것이 07-2 의 출발점입니다.

예를 들어 `4수01-04`(곱셈)는 이렇게 세 학기에 나옵니다.

```
('3학년', '1학기', '4수01-04') 234  곱하는 수가 한 자리 수 또는 두 자리 수인 곱셈의 …
('3학년', '2학기', '4수01-04') 213  곱하는 수가 한 자리 수 또는 두 자리 수인 곱셈의 …
('4학년', '1학기', '4수01-04')  49  곱하는 수가 한 자리 수 또는 두 자리 수인 곱셈의 …
```

## 직접 해 보기

1. 위 조사 코드를 `survey_elementary.py` 로 저장하고, `B` 경로를 내 PC 의 AI Hub 폴더로 바꿔 실행합니다.
2. 결과에서 `fig` 를 출력해 학년별 그림 비율을 확인합니다.
3. `codes` 에서 같은 코드가 몇 학기에 나오는지 세어 보세요. (`collections.Counter(k[2] for k in codes)`)
