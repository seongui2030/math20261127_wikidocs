---
name: book-slides
description: 「수학 비서 1권」·「수학 비서 2권」 교사 연수 PowerPoint(.pptx)를 만들거나 책 내용에 맞춰 고친다. 1권 저장소 slides/src 의 생성기(common.js·deck1.js·deck2.js)를 고쳐 다시 만들고, 숫자를 책 pages 와 대조하고, PowerPoint 로 모든 장을 그림으로 뽑아 눈으로 확인하고, 비밀 값을 검사한 뒤 각 책의 slides/ 에 둔다. "연수 슬라이드", "PPT 다시 만들어", "슬라이드 숫자 갱신", "/book-slides 1권" 요청에 쓴다.
---

# 교사 연수 슬라이드 (/book-slides)

| | 만든 파일 | 생성기 |
|---|---|---|
| 1권 (25장, 개발 과정 소개) | 1권 `slides/math-biseo-book1-workshop.pptx` | `slides/src/deck1.js` |
| 2권 (26장, 10-1 의 3시간 연수 순서) | 2권 `slides/math-biseo-book2-workshop.pptx` | `slides/src/deck2.js` |
| 공통 (테마·레이아웃·그리기 도우미) | | `slides/src/common.js` |

생성기는 1권 저장소에만 있다. 2권 저장소는 1권 저장소 **옆 폴더**(`..\math20261127_wikidocs_handon`)에 있어야 하고, 다른 곳이면 `BOOK2_DIR` 로 알려 준다.

## 지킬 것

- **숫자·명령·쪽 번호는 그 책의 `pages/*.md` 에서만** 가져온다. 옛 발표 원고(`tools/gamma_*.md`), 기억, 대화 요약의 숫자는 쓰지 않는다. 바꾼 숫자는 어느 쪽 몇째 줄에서 확인했는지 보고한다.
- 키·토큰·학생 정보·실제 이메일·GitHub·Space 아이디·IP·학교 코드는 넣지 않는다. Space 주소가 찍힌 그림(1권 `15-9-app-qr.png` 등)은 쓰지 않는다.
- 화면 그림은 책 `assets/` 에 이미 있는 것만 쓴다(책에 실린 가상 학교 화면).
- 장마다 발표자 노트(`s.addNotes`)에 책 쪽 번호와 진행 요령을 쓴다.
- git 커밋·push 는 사용자가 한다. Claude 는 만들기·확인까지 하고 명령을 알려 준다.
- 생성기(`slides/src`)를 고치면 `tests/test_slides_src.py` 를 함께 맞춘다(테스트 먼저).

## 순서

### 1. 무엇이 바뀌었나

사용자 요청, 또는 책에서 바뀐 쪽을 본다.

```powershell
git log --since="2 weeks ago" --stat -- pages   # 1권. 2권은 2권 저장소에서
```

바뀐 쪽에 나오는 숫자를 `deck1.js`·`deck2.js` 에서 찾는다(`grep -n "491" slides/src/deck2.js`). 고칠 장·글자를 표로 보여 준다.

### 2. 준비 (PC 마다 처음 한 번)

```powershell
cd slides\src
npm install                      # pptxgenjs (node_modules 는 .gitignore)
```

pptx 스킬 폴더(`scripts/apply_theme.js` 가 있는 곳)를 `PPTX_SKILL` 에 준다. 스킬 폴더 위치는 Skill 도구가 알려 주는 Base directory 다.

### 3. 고치고 만들기

```powershell
cd slides\src
$env:PPTX_SKILL = "〈pptx 스킬 폴더〉"
$env:NODE_PATH  = "$PWD\node_modules"     # 없으면 테마 단계가 jszip 을 못 찾음
$env:SLIDES_OUT = "$env:TEMP\slides-try"   # 먼저 임시 폴더에 만든다
node deck1.js                              # 마지막 줄: ok 25 〈만든 파일〉
node deck2.js                              # 마지막 줄: ok 26 〈만든 파일〉
```

- `SLIDES_OUT` 을 빼면 각 책의 `slides/` 에 바로 쓴다. 사용자가 그 파일을 PowerPoint 로 열어 두었으면 `EBUSY` 로 멈추므로, 확인이 끝난 뒤 닫아 달라고 하고 마지막에 한 번만 쓴다.
- 장을 더하거나 빼면 2권 끝의 "ok 26" 같은 장 수, 1권 01장 흐름 등 다른 곳과 맞는지 본다.

생성기 쓸 때 주의:

- 글자는 맑은 고딕. 맑은 고딕은 `\` 를 ₩ 로 그리므로 **본문 글자에는 Windows 경로를 쓰지 않는다**(파일 이름만). 코드 상자(`K.code`, Consolas)는 괜찮다.
- 글 상자 안의 `\n` 은 글머리표 목록(`K.bullets`)에서 새 글머리표가 된다. 한 항목은 한 줄에 들어가게 짧게 쓴다.
- 색은 `C.`(테마 색) 또는 `K.HEX.` 만. `#` 붙인 색, 8자리 색은 파일을 깨뜨린다.
- 차트는 `valAxisMaxVal` 을 넉넉히 주어야 막대 끝 숫자가 잘리지 않는다.
- 같은 모양의 장(제목 위치, 차트 글자 크기)은 다른 장과 맞춘다.

### 4. 파일 검사

```powershell
python 〈pptx 스킬 폴더〉\scripts\office\validate.py $env:SLIDES_OUT\math-biseo-book1-workshop.pptx
python 〈pptx 스킬 폴더〉\scripts\slide_text.py $env:SLIDES_OUT\math-biseo-book1-workshop.pptx > $env:TEMP\b1.md
```

`All validations PASSED!` 가 나와야 한다. `b1.md` 에서 비밀 값을 찾는다(나오면 안 됨):

```powershell
Select-String -Path $env:TEMP\b1.md -Pattern 'hf\.space','github\.com','eyJ','sb_secret','\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}','TODO'
```

Space·GitHub 아이디는 앱 저장소 원격에서 읽어 같은 방법으로 찾되, 그 값을 어떤 파일에도 적지 않는다.

### 5. 눈으로 확인 (필수)

```powershell
powershell -ExecutionPolicy Bypass -File slides\src\render.ps1 -Pptx $env:SLIDES_OUT\math-biseo-book1-workshop.pptx -Out $env:TEMP\png1
python slides\src\sheet.py $env:TEMP\png1 $env:TEMP\sheet1          # 네 장씩 묶은 그림
python slides\src\sheet.py $env:TEMP\png1 $env:TEMP\fix1 3 7 12      # 고친 장만
```

PowerPoint 가 깔린 Windows 에서만 된다. 묶은 그림을 **모두** 열어 본다. 찾을 것:

- 글자가 상자 밖으로 넘침, 낱말이 두 줄로 쪼개짐("분량" → "분/량"), 숫자와 단위가 갈라짐
- 그림·캐릭터·글자가 겹침, 차트 숫자 잘림
- 오른쪽 아래 장 번호·바닥글과 내용이 닿음

묶은 그림은 줄여 그려서 작은 글씨(바닥글)가 깨져 보일 수 있다. 의심되면 원래 크기 PNG 를 연다. 고친 장만 다시 뽑아 확인하고 멈춘다.

### 6. 책 폴더에 두기

사용자에게 두 PPT 를 PowerPoint 에서 닫아 달라고 한 뒤 `SLIDES_OUT` 없이 다시 만든다.

```powershell
Remove-Item Env:SLIDES_OUT
node deck1.js; node deck2.js
python -m unittest tests.test_slides_src    # 생성기를 고쳤다면 전체 tests 도
```

### 7. 보고

- 첫 줄: `Written for: 〈연수 대상〉` (예: 교사 연수 참가 교사)
- 바뀐 장과 고친 숫자, 그 숫자를 확인한 쪽
- 사용자 명령:

```powershell
git -C D:\math20261127_wikidocs add slides tests/test_slides_src.py
git -C D:\math20261127_wikidocs commit -m "연수 슬라이드 갱신"
git -C D:\math20261127_wikidocs_handon add slides
git -C D:\math20261127_wikidocs_handon commit -m "연수 슬라이드 갱신"
```

그다음 두 저장소 모두 `git push`.

## 파일

| 파일 | 하는 일 |
|---|---|
| `slides/src/common.js` | 테마 색(책 표지 색), 레이아웃 3개(TITLE·SECTION·CONTENT), `card`·`stat`·`shot`·`flow`·`code`·`critter`·`bullets`, 경로(`BOOK1`·`BOOK2`·`outPath`) |
| `slides/src/deck1.js`·`deck2.js` | 장 하나가 `s = add("CONTENT")` 부터 `s.addNotes(…)` 까지 |
| `slides/src/package.json` | pptxgenjs 버전 |
| `slides/src/render.ps1` | PowerPoint 로 PNG 뽑기 (UTF-8 BOM 으로 저장해야 한글이 안 깨짐) |
| `slides/src/sheet.py` | PNG 네 장씩 묶기 |
| `tests/test_slides_src.py` | 절대 경로 없음, 쓰는 그림이 모두 있음, .gitignore |
