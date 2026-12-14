## 이 장에서 배울 것

- AI Hub 데이터 이용 신청과 승인
- 내려받은 폴더 구조: `3.개방데이터/1.데이터/{Training,Validation}/{01.원천데이터,02.라벨링데이터}`
- 내려받을 위치 정하기와 원본을 보관하는 원칙
- 이용 조건과, 앱에서 학생 공개 전 점검을 코드로 지키는 방법(`rights_status`)

## 1. 이용 신청

AI Hub(aihub.or.kr)에 로그인한 뒤 데이터 화면을 찾아갑니다.

| 순서 | 누를 곳 |
|---|---|
| 1 | https://aihub.or.kr 접속, 로그인 |
| 2 | 위쪽 메뉴 **AI 데이터찾기** |
| 3 | 분야 **교육** 선택 → **조회** |
| 4 | 목록에서 **"수학 교과 문제 풀이과정 데이터"** |
| 5 | 데이터 화면 아래쪽 **파일 목록(API다운로드)** |
| 6 | **AI허브 shell다운로드** → `aihubshell` 내려받기 (2절에서 사용) |

```
aihub.or.kr > AI 데이터찾기 > 교육 > 조회 > "수학 교과 문제 풀이과정 데이터"
            > 파일 목록(API다운로드) > AI허브 shell다운로드 > aihubshell
```

사이트 개편으로 메뉴 이름이 조금 바뀔 수 있습니다. 데이터 이름으로 검색해도 찾을 수 있습니다. 데이터 소개 화면에서 다음을 꼭 읽습니다.

- **데이터 구성**: 어떤 학년, 어떤 문항 유형이 들어 있는지
- **라벨링 형식**: JSON 의 항목 설명(03-3 에서 실제 파일과 비교합니다)
- **이용 조건**: 재배포 가능 여부, 출처 표시 방법

[다운로드] 버튼을 누르면 이용 신청서가 나옵니다. 이용 목적을 구체적으로 적고 신청하면, 승인 뒤 같은 화면에서 내려받을 수 있습니다. 승인까지 시간이 걸릴 수 있으므로 01-3 에서 권했듯이 가장 먼저 신청합니다.

## 2. 내려받기

AI Hub 는 큰 데이터를 전용 내려받기 프로그램이나 브라우저로 받게 합니다. 화면에서 **전체를 받거나 필요한 파일만 골라** 받을 수 있습니다. 처음에는 전체를 받기를 권합니다. 870 MB 정도이고, 나중에 "그림 문항도 쓰자", "초등도 넣자"고 결정했을 때 다시 신청할 필요가 없습니다.

필자는 내려받은 파일을 다음 위치에 두었습니다.

```
D:\AIHub_Data\
├─ download\       ← 내려받은 그대로 (절대 고치지 않음)
│   └─ 30.수학_교과_문제_풀이과정_데이터\
│       └─ 3.개방데이터\
│           └─ 1.데이터\
│               ├─ Training\
│               │   ├─ 01.원천데이터\    TS_*.zip.part0  (문항 이미지)
│               │   └─ 02.라벨링데이터\  TL_*.zip.part0  (JSON)
│               └─ Validation\
│                   ├─ 01.원천데이터\    VS_*.zip.part0
│                   └─ 02.라벨링데이터\  VL_*.zip.part0
└─ unzipped\       ← 눈으로 확인하려고 몇 개만 풀어 본 곳
```

**핵심 설명**

- **앱 저장소 밖에 둡니다.** 원본은 저장소의 `data/` 가 아니라 별도 폴더(`D:\AIHub_Data`)에 둡니다. 저장소를 지우거나 새로 받아도 원본은 남습니다. `.gitignore` 에 `*.zip` 이 있지만, 애초에 저장소 밖에 두면 실수할 여지가 없습니다.
- **`download` 는 읽기 전용으로 다룹니다.** 이 책의 스크립트는 zip 을 풀지 않고 안의 파일을 직접 읽습니다(03-2). 원본 zip 은 처음 받은 그대로 둡니다. 원본이 그대로 있으면, 처리 과정에 문제가 생겨도 언제든 처음부터 다시 만들 수 있습니다.
- **`unzipped` 는 눈으로 보는 용도입니다.** 원천 이미지가 어떻게 생겼는지 보려고 `TS_08_고1_객관식` 하나만 풀어 보았습니다. 모든 zip 을 풀면 파일이 수십만 개가 되어 탐색기도 느려집니다.
- **경로에 한글이 있어도 됩니다.** AI Hub 가 만든 폴더 이름(`30.수학_교과_문제_풀이과정_데이터`)은 한글이지만 바꾸지 않았습니다. 이 책의 스크립트는 경로를 파이썬의 `Path` 로 다루므로 한글 경로를 잘 처리합니다. 01-4 에서 말한 "한글 없는 경로"는 앱 저장소 폴더에 대한 권장입니다.

## 2-1. aihubshell 로 내려받고 압축 풀기

웹 화면에서 하나씩 받는 대신, AI Hub 가 제공하는 **aihubshell** 로 한 번에 받을 수 있습니다. 내려받은 `aihubshell` 은 **확장자가 없는 bash 스크립트**입니다(첫 줄이 `#!/bin/bash`). 필자 PC 에 있던 `aihubshell version 25.09.19 v0.6` 을 기준으로 설명합니다. Windows 에서는 Git 을 설치하면 함께 들어오는 **Git Bash** 에서 실행합니다.

### 준비와 API 키

```bash
mkdir -p /d/AIHub_Data
cp ~/Downloads/aihubshell /d/AIHub_Data/
cd /d/AIHub_Data
chmod +x aihubshell
./aihubshell -help                     # 사용법 (인터넷 필요)
export AIHUB_APIKEY='〈API 키〉'        # 이 Git Bash 창에서만 유효. 파일·채팅·GitHub 에 적지 않기
```

- Git Bash 에서 `D:\AIHub_Data` 는 `/d/AIHub_Data` 로 씁니다.
- API 키는 AI Hub 에 로그인해 마이페이지에서 발급·확인합니다(화면 이름은 사이트 개편에 따라 다를 수 있음). aihubshell 은 `-aihubapikey 〈키〉` 를 주지 않으면 환경변수 `AIHUB_APIKEY` 를 읽습니다. 명령 줄에 키를 직접 쓰면 명령 기록에 남으므로 환경변수 방식을 권합니다.

### 파일 목록 보기

```bash
./aihubshell -mode l | grep "수학 교과"     # 데이터셋 목록에서 키(번호) 찾기
./aihubshell -mode l 71859                 # 파일 목록과 파일마다의 파일키
```

이 앱의 정규화 스크립트는 문항마다 출처를 `aihub-71859` 로 기록합니다. 첫 줄 출력에서 이 데이터의 키가 `71859` 인지 직접 확인하고, 다르면 아래 명령의 번호를 바꿉니다.

### 내려받기

```bash
mkdir -p /d/AIHub_Data/download
cd /d/AIHub_Data/download
../aihubshell -mode d -datasetkey 71859                          # 모든 파일 (약 870 MB)
../aihubshell -mode d -datasetkey 71859 -filekey 〈파일키,파일키〉   # 고른 파일만
```

aihubshell 이 하는 일 (스크립트 코드 기준):

1. `download.tar` 로 받는다. 중간에 끊기면 같은 명령으로 이어 받는다(`curl -C -`).
2. `tar -xvf download.tar` 로 폴더 구조째 푼다.
3. 나뉜 조각(`*.part0`, `*.part1` …)을 찾아 **하나의 zip 으로 합치고** 조각은 지운다.
4. `download.tar` 를 지운다. 이미 있으면 `download_날짜시각.tar` 로 옮겨 둔다.

처음에는 라벨링데이터(`TL_*`, `VL_*`, 약 20 MB)만 받아 3~4장의 조사·정규화를 해 보고, 그림 문항(5-3)을 만들 때 원천데이터(`TS_*`, `VS_*`)를 받는 것을 권합니다.

### 조각이 합쳐지지 않았을 때

웹 화면에서 받으면 이름이 `….zip.part0` 일 수 있습니다. 조각이 하나뿐이면 그 자체로 완전한 zip 입니다(03-2). 조각이 여러 개라면 PowerShell 에서 순서대로 이어 붙입니다.

```powershell
cmd /c copy /b "〈이름〉.zip.part0"+"〈이름〉.zip.part1" "〈이름〉.zip"
```

### 압축 풀기: 필요한 것만

이 책의 스크립트(04·22)는 **zip 을 풀지 않고 안의 파일을 바로 읽습니다.** 전부 풀면 파일이 수십만 개가 되어 탐색기가 느려지므로, 눈으로 확인할 zip 하나만 풉니다. `Expand-Archive` 는 `.zip` 확장자만 받으므로 `.zip.part0` 이면 복사하며 이름을 바꿉니다.

```powershell
$D = "D:\AIHub_Data\download\30.수학_교과_문제_풀이과정_데이터\3.개방데이터\1.데이터"
$src = Get-ChildItem "$D\Validation\01.원천데이터" -Filter "VS_05*객관식*" | Select-Object -First 1
Copy-Item $src.FullName "$env:TEMP\sample.zip"
Expand-Archive "$env:TEMP\sample.zip" -DestinationPath "D:\AIHub_Data\unzipped\VS_05_중1_객관식"
Remove-Item "$env:TEMP\sample.zip"
```

풀린 문항 이미지(PNG)를 열어 보면 아래쪽에 정답·풀이가 찍혀 있습니다. 5-3 에서 그림 부분만 잘라 쓰는 이유입니다.

## 3. 이용 조건을 코드로 지키기

AI Hub 데이터를 학생에게 보여 주는 것이 이용 조건에 맞는지는 **교사가 직접 확인**해야 합니다. 이 판단은 코드가 대신할 수 없습니다. 대신 코드는 **확인하지 않은 문항이 학생에게 나가지 않게** 막을 수 있습니다.

모든 문항은 `rights_status`(이용 권리 확인 상태) 열을 가지고 DB 에 들어갑니다. 처음 값은 확인 전입니다. 학생 화면은 01-1 에서 본 규칙으로 문항을 거릅니다.

```python
def _visible(row: dict, mode: str) -> bool:
    status = row.get("status", "draft")
    if mode == "teacher":
        return status in ("draft", "published")
    return status == "published" and row.get("rights_status") == "cleared"
```

`DEPLOY.md` 는 이 상태를 바꾸는 방법을 교사에게 이렇게 안내합니다.

```markdown
## 6. 학생에게 보일 문제 (월요일 전에 꼭 정해야 함)
지금 문제은행은 모두 **검수 전(draft)** 이라 학생 계정에는 문제가 하나도 나오지 않습니다. 둘 중 하나를 고르세요.

- **A. 빠른 방법**: Space Variable `STUDENT_POOL` = `draft`. 학생에게도 검수 전 문제가 모두 나옵니다. 정답·해설이 검수 전이고(해설이 없는 문제는 "준비 중"으로 나옴), AI Hub 이용 조건도 확인 전이라는 점을 감수하는 선택입니다.
- **B. 권장 방법**: AI Hub 이용 조건을 확인한 뒤, 학생에게 열 문항만 공개로 바꿉니다. Supabase SQL Editor 에서 (범위를 좁혀서 실행하세요):
  ```sql
  update questions set verified = true, status = 'published', rights_status = 'cleared'
  where source = 'aihub' and status = 'draft' and unit_id in ('U01','U02')   -- ← 열 단원만
    and coalesce(solution_md, '') <> '';  -- verified·해설 조건: questions 의 게시 CHECK(001) 때문에 status 만 바꾸면 실패함
  ```
  이 경우 `STUDENT_POOL` 은 비워 둡니다. 서버를 다시 시작해야(Space → Settings → Restart) 반영됩니다.

이 선택은 선생님이 하셔야 합니다. 이용 허락 확인은 제가 대신할 수 없습니다.
```

**핵심 설명**

- **기본값이 "보이지 않음"입니다.** 아무것도 하지 않으면 학생에게 문제가 0개 나옵니다(02-3 의 `local 12788 0`). 실수로 확인 전 자료가 공개되는 일보다, 문제가 안 나와서 교사가 알아채는 쪽이 안전합니다.
- **공개 결정은 SQL 한 줄로, 범위를 좁혀서 합니다.** `unit_id in (...)` 처럼 열 단원만 골라 바꿉니다. `where` 없이 실행하면 모든 문항이 한 번에 공개됩니다.
- **출처마다 따로 판단합니다.** `source = 'aihub'` 조건이 있으므로 EBSi 문항(`source = 'ebsi'`)은 따로 판단합니다. EBSi 는 AI Hub 와 이용 조건이 다릅니다(14장).
- **마지막 문장이 중요합니다.** AI 코딩 도우미든 동료든, 이용 허락 판단은 책임지는 교사가 합니다. 문서에 그 사실을 적어 두었습니다.
- **처음 안내문은 틀렸고, 나중에 고쳤습니다.** 처음 `DEPLOY.md` 의 SQL 은 `set status = 'published', rights_status = 'cleared'` 만 바꿨습니다. 그런데 `questions` 표에는 "공개 문항은 검수 완료(`verified = true`)이고 해설이 있어야 한다"는 게시 조건(001 마이그레이션의 CHECK)이 있습니다. 그래서 그 SQL 을 실행하면 DB 가 거절해 **한 문항도 공개되지 않습니다.** 2권을 쓰며 예시 데이터로 같은 조건을 재현해 이 오류를 찾았고, `verified = true` 와 `coalesce(solution_md, '') <> ''`(해설 있는 문항만)를 더해 `DEPLOY.md`·연수 문서와 이 쪽을 함께 고쳤습니다. 위 글은 고친 뒤의 안내문입니다.

## 4. 출처 표시

AI Hub 데이터로 만든 결과물에는 보통 출처 표시가 요구됩니다. 정확한 문구와 위치는 데이터 화면의 이용 조건을 따릅니다.

솔직히 적으면, 이 책을 쓰는 시점의 앱은 출처를 **관리자의 오류 신고 화면에만** 보여 줍니다(`출처: aihub · S3_중등_1_020085` 형식, 13-1). 학생 화면에는 아직 출처 문구가 없습니다. 학생 공개를 `cleared` 로 정식 전환하기 전에, 로그인 화면이나 결과 화면 아래에 출처 문구를 넣는 것을 남은 작업으로 두었습니다. 독자는 처음부터 넣기를 권합니다. 책이나 강의 자료를 만들 때도 같은 문구를 씁니다.

## 직접 해 보기

1. AI Hub 에서 데이터를 내려받아 위와 같은 폴더 구조로 둡니다.
2. 파일 개수와 크기를 확인합니다. zip 64개, 약 870 MB 가 나오면 모두 받은 것입니다.

```powershell
$D = "D:\AIHub_Data\download\30.수학_교과_문제_풀이과정_데이터\3.개방데이터\1.데이터"
Get-ChildItem $D -Recurse -File | Measure-Object Length -Sum | ForEach-Object { "{0}개, {1:N0} MB" -f $_.Count, ($_.Sum / 1MB) }
Get-ChildItem $D -Recurse -File | Group-Object { $_.Directory.Name } | Select-Object Name, Count
```
