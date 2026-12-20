---
name: book-publish
description: 위키독스 책(「수학 비서 1권」·「수학 비서 2권」) 저장소를 GitHub 에 올리기 전 전체 과정을 순서대로 진행한다. 바뀐 쪽 확인 → TOC.md·README.md 맞추기 → pages 점검(check_ebook) → 비밀 값·개인 정보·분량 점검(check_publish) → 그림·내려받기 압축 → 표지(필요할 때) → 커밋 준비 → 사용자 push → 위키독스 동기화·전자책 확인. "책 올리기", "위키독스 게시", "책 push 준비", "/book-publish" 요청에 쓴다.
---

# 책 게시 (/book-publish)

이 저장소는 위키독스 책 하나다. README.md 첫 줄(`# 수학 비서 1권` 또는 `# 수학 비서 2권`)로 어느 책인지 정한다.
게시는 **GitHub push → 위키독스가 GitHub 에서 가져옴 → 전자책(EPUB·PDF) 만들기** 순서다.

## 지킬 것

- **git push·위키독스 저장·전자책 만들기는 사용자가 한다.** Claude 는 점검·수정·커밋 준비까지 하고, push 명령을 알려 준다.
- 커밋은 사용자가 "커밋해" 라고 할 때만 한다(커밋 메시지 초안은 먼저 보여 준다).
- 문서·명령에서 틀린 것을 찾으면 그 자리에서 고치고, 무엇을 몇 군데 고쳤는지 보고한다.
- 1권은 실제 개발 기록이다. 기록 내용(그날 한 일·숫자)을 바꾸는 수정은 먼저 사용자에게 묻는다. 독자가 따라 할 명령·안내는 바로 고친다.
- 쪽 파일 규칙: 첫 줄에 쪽 제목 없음(제목은 TOC 에서 붙음), 절 제목은 `##` 부터, 코드 상자·인라인 코드 사이에 이모지 금지, 가로 구분선(`---`) 금지, 그림은 `../assets/영문-이름.png`.
- 키·토큰·학생 정보·실제 이메일·GitHub·Space 아이디·학교 코드는 책에 넣지 않는다(〈아이디〉처럼 꺾쇠로 가림).

## 순서

### 1. 바뀐 것 보기

```powershell
git status --short
git diff --stat
```

새 쪽(`??`), 고친 쪽(`M`), 지운 쪽(`D`)을 표로 정리해 사용자에게 보여 준다. 개인 메모(.gitignore 에 든 것)는 올라가지 않는다는 것도 확인한다.

### 2. TOC.md·README.md 맞추기

- 새 쪽 파일이 있으면 TOC.md 의 알맞은 장 아래에 넣는다. 형식: 장 `- [01. 장 제목](pages/01-영문.md)`, 쪽은 2칸 들여쓰기 `  - [01-1. 쪽 제목](pages/01-1-영문.md)`. 번호는 두 자리이고 파일 이름 앞부분과 같아야 한다(위키독스는 알파벳순으로 정렬한다).
- 장 첫 쪽의 "## 이 장의 구성" 링크 목록에도 새 쪽을 넣는다.
- 쪽 이름을 바꿨다면 그 쪽을 가리키는 다른 쪽의 링크도 찾아 고친다(`grep -rn "옛-이름.md" pages`).
- README.md 첫 줄은 `# 책 제목` 하나, 그 아래 소개(위키독스 요약으로 쓰임).

### 3. 종합 점검 (통과할 때까지 반복)

Space 아이디처럼 이 저장소 밖의 개인 식별 글자는 `--extra` 로 준다. 앱 저장소의 Space 원격에서 아이디를 읽어 넘기고, 그 값을 어떤 파일에도 적지 않는다.

```powershell
$space = (git -C D:\math2026113-_pdf\math20261127 remote get-url space) -replace '.*/spaces/([^/]+)/.*', '$1'
python tools/check_publish.py --extra $space
```

| 표시 | 뜻 | 고치는 법 |
|---|---|---|
| S1 · S2 · S4 | 비밀 키 모양 · 개인 식별 글자 · 나이스 학교 코드 | 〈키〉·〈아이디〉·〈학교 코드〉 로 가림 |
| T1 · T2 · T3 | TOC 줄 형식 · TOC 번호와 파일 이름 불일치 · README 첫 줄 | 위 2단계 형식대로 |
| E1~E5 · W1~W6 | check_ebook 결과(전자책 오류·경고, W5 = 다른 쪽 `.md` 링크, W6 = `[[쪽 제목]]` 이 TOC 제목과 다름) | `tools/wikidocs_book_prompt.md` 5절 표대로 |
| W-메일 | 책에 나온 이메일 주소 목록 | 예시 주소인지 확인, 실제 주소면 `admin.example@gmail.com` 처럼 |
| W-그림 | 이미 올린 그림을 같은 이름으로 고침 | 새 이름(`…-v2.png`)으로 저장하고 쪽 링크를 바꿈(위키독스는 경로로 그림을 기억) |
| W-압축 | `downloads/<이름>/` 이 압축보다 새로움 | 아래 4단계 |
| W-분량 | A4 100쪽 미만 | 위키독스 전자책 배포 조건. 사용자에게 알림 |

끝 줄이 `올려도 됨` 이 될 때까지 고치고 다시 실행한다. 고친 내용은 "파일:줄 — 무엇을" 목록으로 보고한다.

### 4. 그림·내려받기 압축 (2권에 있음)

- `downloads/` 의 실습 폴더를 고쳤으면 압축을 다시 만든다: `python tools/make_data_zip.py`, `python tools/make_meal_zip.py` (W-압축 이 가리키는 것만).
- `downloads/schedule-assessment/teacher/` 는 교사용 풀이라 .gitignore 로 빠져 있다. 압축이나 쪽에 그 내용이 들어가지 않았는지 본다.
- 새 그림은 `assets/` 에 영문·숫자·하이픈 이름으로 둔다.

### 5. 표지 (사용자가 원할 때만)

```powershell
python tools/make_cover.py --book 1      # 1권 저장소. 2권은 --book 2
```

캐릭터와 책 주소 QR 을 넣은 새 표지(1권, 책 주소가 생긴 뒤):

```powershell
pip install qrcode zxing-cpp
python tools/critters.py --parts assets/critters        # 투명 PNG 부품 3장
python tools/make_cover.py --book 1 --out assets/cover-v2.png --preview 작게.png --critters assets/critters --qr 〈책 주소〉
```

끝에 `QR 다시 읽기: 같음` 이 나와야 한다. 글자와 겹치면 멈추므로 PLACES 를 고친다. 주소는 인자로만 주고 파일에 적지 않는다.

`assets/cover.png`(922×1200)가 바뀐다(--out 을 주면 그 파일). 표지는 위키독스 책 설정에서 사용자가 직접 올린다. 이미 올린 표지를 바꾸는 것이면 W-그림 규칙대로 새 이름도 생각한다.

### 6. 출간 전 확인 (전자책을 처음 만들거나 큰 수정 뒤)

- 앱 저장소의 실습 압축파일(`D:\math2026113-_pdf\math20261127\dist\`)로 책의 명령을 따라 해 보는 시험이 끝났는지 사용자에게 확인한다. 끝나지 않았으면 push 를 미루자고 제안한다.
- 책에 적힌 테스트 수·파일 수가 지금 압축파일과 같은지 본다.

### 7. 커밋 준비 → 사용자 push

1. 커밋 메시지 초안(무엇을 왜, 한두 줄)과 올라갈 파일 목록을 보여 준다.
2. 사용자가 "커밋해" 하면:
   ```powershell
   git add -A
   git commit -m "〈메시지〉"
   ```
3. push 명령을 알려 준다(사용자가 실행):
   ```powershell
   git push origin main
   ```

### 8. 위키독스 쪽 확인 (사용자가 하고 결과를 알려 줌)

1. 위키독스 책 관리에서 GitHub 저장소 내용을 다시 가져온다.
2. 전자책 만들기(https://wikidocs.net/ebook-maker/)에서 EPUB·PDF 를 만든다.
3. 오류·경고 메시지가 나오면 그대로 붙여 달라고 하고, `tools/wikidocs_book_prompt.md` 5절 표에서 원인을 찾아 고친 뒤 3단계부터 다시 한다. 새 유형이면 5절 표와 `tools/check_ebook.py` 에 추가한다.

## 보고 형식

마지막에 다음을 짧게 보고한다: 바뀐 쪽 수(새·고침·지움), 점검 결과 끝 줄, 고친 것 목록, 쪽 수(A4 어림), 사용자가 할 일(push 명령, 위키독스 동기화).
