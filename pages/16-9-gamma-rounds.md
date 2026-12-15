발표 슬라이드를 만드는 기록입니다. 연수에서 이 책을 소개하려면 슬라이드가 50장쯤 필요합니다. 그런데 Gamma(gamma.app)의 무료 요금제는 **한 번 만들 때 10장까지**입니다. 이 쪽은 50장을 10장씩 다섯 회차로 나눠 만들고, Google Slides 에서 한 파일로 합치는 방법을 다룹니다. 원고 쓰기와 점검은 Claude 가, Gamma 와 Google 에서 하는 일은 사람이 합니다.

16-8 처럼 이 쪽의 파일도 모두 1권 **책 저장소**에 있습니다.

## 이 쪽에서 배울 것

- 도구의 한도(10장)를 탓하지 않고 **일을 한도에 맞게 나누는** 방법
- 나눈 조각을 다시 합칠 때 생기는 문제(순서 뒤바뀜, 빠진 장)를 미리 막는 원고 규칙
- Google Apps Script 로 Google Slides 파일 여러 개를 하나로 합치고, 합친 결과를 **원고와 대조**하기
- Google 계정 없이 Apps Script 를 시험하는 방법: 가짜 `SlidesApp` 을 만들어 node 에서 돌리기
- 말 한 줄("gamma: 회차별 …")로 같은 일을 되풀이하게 하는 스킬

## 다룰 소스코드

| 파일 | 역할 |
|---|---|
| `tools/gamma_rounds.py` | 회차 원고 점검, 회차별 지시문과 병합 스크립트 만들기 |
| `tests/test_gamma_rounds.py` | 테스트 18개(병합 스크립트를 node 에서 돌리는 3개 포함) |
| `.claude/skills/gamma-rounds/SKILL.md` | 회차 원고를 쓰는 스킬 |
| `tools/gamma_rounds/round-N.md` | 회차 원고(스킬이 씀) |
| `tools/gamma_rounds/round-N-instructions.txt`, `merge.gs` | 도구가 만드는 파일 |
| `tools/gamma_upload_instructions.txt` | 디자인·구성 지시문(회차마다 같은 것을 씀) |

## 1. 전체 그림

```text
사용자: "gamma: 회차별(10장 단위) Gamma 붙여넣기용 원고 생성 … 5번에 걸쳐 순차적으로 작성해"
   │
Claude (/gamma-rounds 스킬)
   │  1회차 원고 → gamma_rounds.py 점검 통과 → 2회차 원고 → … → 5회차
   │  다섯 회차가 통과하면 merge.gs (50장 제목 순서 포함)
   ▼
사람: Gamma 에서 회차마다 10장 만들기 (같은 테마) → PowerPoint 로 내보내기
   │  Google Drive 에 올려 Google Slides 로 저장 (회차마다 파일 하나)
   ▼
사람: script.google.com 에 merge.gs → 주소 다섯 개 → mergeRounds 실행
   │
   └─ 새 Slides 파일 50장 + "50장, 순서·제목 모두 같음"
```

할 수 있는지부터 정리합니다.

| 단계 | 무료 요금제에서 | 비고 |
|---|---|---|
| Gamma 로 10장 만들기 | 됨 | 한 번에 10장까지. 무료 크레딧이 한정되어 있으니 다섯 회차를 만들 만큼 남았는지 먼저 봅니다 |
| PowerPoint 로 내보내기 | 됨 | 무료 요금제 파일에는 Gamma 표시가 붙을 수 있습니다 |
| Google Slides 로 바꾸기 | 됨 | Drive 에 올린 .pptx 를 Google Slides 로 저장 |
| 다섯 파일 합치기 | 됨 | 손으로(슬라이드 가져오기) 또는 Apps Script |

Gamma 의 요금제 조건은 바뀔 수 있습니다. 만들기 전에 Gamma 가격 안내 쪽에서 장 수와 내보내기 조건을 확인합니다. Gamma 메뉴에 Google Slides 로 바로 내보내기가 보이면 그것을 써도 됩니다. 이 쪽은 어디서나 되는 PowerPoint 경로로 적습니다.

## 2. 나누기보다 합치기가 어렵다

10장씩 나눠 만드는 것은 쉽습니다. 문제는 합칠 때 생깁니다.

| 합칠 때 생기는 일 | 막는 방법 |
|---|---|
| 한 회차가 9장이나 11장으로 나옴(Gamma 가 카드를 합치거나 나눔) | 원고를 정확히 10장으로, 카드 구분은 `---` 한 줄로. 병합 스크립트가 10장이 아니면 멈춤 |
| Gamma 가 회차마다 표지·마무리 카드를 새로 만듦 | 회차 지시문에 "표지·차례·마무리를 새로 만들지 마" |
| 회차마다 색·글꼴이 다름 | 다섯 회차 모두 같은 테마. 합칠 때 원본 테마 유지 |
| 2회차와 3회차를 바꿔 넣음 | 50장 제목을 모두 다르게. 합친 뒤 제목 순서를 원고와 대조 |
| 글이 넘쳐 다음 카드로 밀림 | 카드마다 글머리 5줄, 화면 글자 280자 이하 |

마지막 줄의 280자는 12-10 에 만든 31장 원고에서 가장 긴 카드가 268자였던 것에서 정했습니다. 그 원고는 Gamma 에서 넘치지 않았습니다.

## 3. 회차 원고의 모양

회차 원고 `round-N.md` 는 Gamma 의 파일 가져오기에 그대로 올리는 본문입니다. 카드 하나는 제목 한 줄, 화면 글, 발표자 메모로 되어 있습니다. 아래는 12-10 원고(`gamma_upload_slides.md`)의 카드 하나에 다음 카드의 첫 줄을 붙여 모양만 보인 것입니다.

```markdown
## 08 채점 엔진: 결정형 채점과 학습 사다리
- LLM 없이 같은 입력이면 같은 결과를 내는 채점
- 객관식 번호, 주관식 LaTeX·수치·sympy 동치 비교
- 단원·난이도 묶음(Pool)과 얇은 단원 규칙 (단원 합계 10개 이상일 때만 카드)
- 학습 사다리와 오답 재도전
(발표자 메모) 그림 자리: D:\math20261127_wikidocs_handon\assets\02-s-r1.png

---

## 09 화면 만들기 (화면 1/2)
```

`(발표자 메모)` 로 시작하는 줄은 지시문에 따라 화면이 아니라 발표자 노트로 갑니다. 그래서 분량을 셀 때 빼야 합니다.

## 4. 점검 도구: gamma_rounds.py

### 카드 나누기

```python
SEP = re.compile(r"^---\s*$", re.M)


def split_cards(text: str) -> list[str]:
    """'---' 만 있는 줄로 카드를 나눈다. 표 머리줄(|---|---|)은 나누지 않는다."""
    return [c.strip() for c in SEP.split(text) if c.strip()]
```

`re.M` 이 있으면 `^`·`$` 가 줄의 시작과 끝입니다. 그래서 `---` **만** 있는 줄에서만 나눕니다. 표의 `|---|---|` 는 앞에 `|` 가 있어 나뉘지 않습니다. Gamma 가 카드를 나누는 규칙과 같게 맞춘 것입니다.

### 회차 하나 점검

```python
def check_round(n: int, cards: list[str]) -> list[str]:
    probs = []
    if len(cards) != PER_ROUND:
        probs.append(f"{n}회차: {len(cards)}장 (정확히 {PER_ROUND}장이어야 함)")
    for i, c in enumerate(cards, 1):
        where = f"{n}회차 {i}번째 카드"
        if not title_of(c):
            probs.append(f"{where}: 첫 줄에 제목(# 또는 ##)이 없음")
            continue
        scr = _screen_lines(c)
        bullets = sum(1 for l in scr if l.lstrip().startswith("- "))
        rows = sum(1 for l in scr if l.startswith("|") and not TABLE_RULE.match(l.strip()))
        chars = len("".join(scr))
        if bullets > MAX_BULLETS:
            probs.append(f"{where} '{title_of(c)}': 글머리 {bullets}줄 (최대 {MAX_BULLETS})")
        if rows > MAX_TABLE_ROWS:
            probs.append(f"{where} '{title_of(c)}': 표 {rows}줄 (최대 {MAX_TABLE_ROWS})")
        if chars > MAX_SCREEN_CHARS:
            probs.append(f"{where} '{title_of(c)}': 화면 글자 {chars}자 (최대 {MAX_SCREEN_CHARS})")
    return probs
```

- `_screen_lines` 는 제목 줄과 `(발표자 메모)` 줄을 뺀, 화면에 나올 줄만 돌려줍니다.
- 표의 구분 줄(`|---|`)은 화면에서 줄이 아니므로 세지 않습니다(`TABLE_RULE`).
- 문제를 바로 멈추지 않고 **목록으로 모아** 돌려줍니다. 한 번 돌려서 고칠 곳을 모두 봅니다.

### 회차 사이 점검

`check_all` 은 폴더의 `round-1.md`, `round-2.md` … 를 차례로 읽어 위 점검을 하고, 두 가지를 더 봅니다.

- 빠진 회차: `round-1.md` 와 `round-3.md` 만 있으면 "2회차 원고가 없음".
- 제목 겹침: 다른 회차에 같은 제목이 있으면 "겹침". 합친 뒤 제목으로 순서를 확인하기 때문입니다.

### 만들기

문제가 0 일 때만 파일을 만듭니다.

```python
def instructions(base: str, n: int) -> str:
    a, b = (n - 1) * PER_ROUND + 1, n * PER_ROUND
    return (base.rstrip() + "\n\n[회차]\n"
            f"- 이 본문은 {ROUNDS * PER_ROUND}장 발표 가운데 {n}회차({a}~{b}장)야. 카드는 정확히 {PER_ROUND}장.\n"
            "- 표지·차례·마무리 카드를 새로 만들지 마. 본문에 있는 카드만 만들어.\n"
            "- 다섯 회차 모두 같은 테마를 써. 나중에 Google Slides 에서 한 파일로 합친다.\n")
```

디자인·구성 지시문(`gamma_upload_instructions.txt`)은 다섯 회차가 같고, 끝에 회차 줄만 붙습니다. 지시문이 같아야 다섯 번 만든 결과가 한 벌처럼 보입니다.

```powershell
python tools/gamma_rounds.py
```

```text
1회차: 10장 OK → round-1-instructions.txt
...
5회차: 10장 OK → round-5-instructions.txt
merge.gs: 50장 제목 순서 포함
```

## 5. 병합 스크립트: merge.gs

Google Slides 는 Google Apps Script(자바스크립트)로 다룰 수 있습니다. `merge.gs` 는 `gamma_rounds.py` 가 만듭니다. 원고의 제목 50개가 그대로 들어가므로 원고와 어긋날 일이 없습니다. 아래는 맨 위 네 줄이고, 제목 목록은 줄여 적었습니다.

```javascript
const ROUND_IDS = ['', '', '', '', ''];
const PER_ROUND = 10;
const MERGED_NAME = "수학 비서 1권 발표 (50장)";
const TITLES = ["수학 비서 1권", "이 책으로 만드는 앱", ...];
```

사람이 채우는 곳은 `ROUND_IDS` 다섯 칸뿐입니다. Google Slides 주소 전체를 붙여 넣어도 `idOf_` 가 주소에서 `/d/` 뒤의 ID 만 꺼냅니다.

```javascript
function mergeRounds() {
  if (ROUND_IDS.some(function (s) { return !String(s).trim(); })) {
    throw new Error('ROUND_IDS 다섯 칸을 1회차부터 순서대로 모두 채우세요');
  }
  const srcs = ROUND_IDS.map(function (s, r) {
    const p = SlidesApp.openById(idOf_(s));
    const n = p.getSlides().length;
    if (n !== PER_ROUND) throw new Error((r + 1) + '회차가 ' + n + '장입니다(' + PER_ROUND + '장이어야 함)');
    return p;
  });
  const out = SlidesApp.create(MERGED_NAME);
  const blank = out.getSlides()[0];
  srcs.forEach(function (p) {
    p.getSlides().forEach(function (sl) { out.appendSlide(sl, SlidesApp.SlideLinkingMode.NOT_LINKED); });
  });
  blank.remove();
  Logger.log(out.getUrl());
  Logger.log(checkOrder_(out));
}
```

1. 다섯 파일을 **먼저 모두 열어 장 수를 확인**하고, 하나라도 10장이 아니면 새 파일을 만들기 전에 멈춥니다. 반쯤 합쳐진 파일이 남지 않습니다.
2. `SlidesApp.create` 로 만든 새 파일에는 빈 슬라이드가 한 장 있습니다. 다 붙인 뒤 지웁니다.
3. `appendSlide(슬라이드, NOT_LINKED)` 는 다른 파일의 슬라이드를 **그 테마(마스터·레이아웃)째** 복사합니다. `NOT_LINKED` 는 원본과 연결하지 않는다는 뜻이라, 회차 파일을 지워도 합친 파일은 그대로입니다.
4. 원본 회차 파일은 읽기만 하고 바꾸지 않습니다.

합친 뒤에는 순서를 확인합니다.

```javascript
function checkOrder_(pres) {
  const slides = pres.getSlides();
  const bad = [];
  if (slides.length !== TITLES.length) bad.push('장 수 ' + slides.length + ' (원고 ' + TITLES.length + ')');
  slides.forEach(function (sl, i) {
    if (i < TITLES.length && norm_(slideText_(sl)).indexOf(norm_(TITLES[i])) < 0) {
      bad.push((i + 1) + '장 제목이 다름: 원고 "' + TITLES[i] + '"');
    }
  });
  return bad.length ? '확인할 것 ' + bad.length + '\n' + bad.join('\n')
                    : TITLES.length + '장, 순서·제목 모두 같음';
}
```

슬라이드의 글 상자를 모두 모아(`slideText_`) 원고 제목이 들어 있는지 봅니다. 띄어쓰기·줄 바꿈 차이는 `norm_` 이 없앱니다. Gamma 가 제목 글자를 바꿨거나 회차를 바꿔 넣었으면 몇 번째 장인지 알려 줍니다. 확인 결과는 알려 주기만 하고 멈추지 않습니다. 합친 파일은 이미 만들어졌으니 사람이 그 장을 보고 판단합니다.

## 6. Google 없이 Apps Script 시험하기

`merge.gs` 는 Google 서버에서 돕니다. 그렇다고 시험 없이 넘기지 않았습니다. Apps Script 는 자바스크립트라 node 에서도 돌아갑니다. 스크립트가 쓰는 `SlidesApp` 의 기능 몇 개만 흉내 낸 가짜를 만들어 넣었습니다.

```javascript
global.SlidesApp = { SlideLinkingMode: { NOT_LINKED: 'NOT_LINKED' },
  create(name) { return mkDeck('new', ['']); }, openById(id) { if (!decks[id]) throw new Error('없는 id ' + id); return decks[id]; } };
```

가짜 회차 파일 다섯 개를 만들고 세 가지 경우를 돌립니다.

| 시험 | 기대 | 결과 |
|---|---|---|
| 정상 다섯 회차 | 50장, 빈 첫 장 지워짐, "50장, 순서·제목 모두 같음" | 통과 |
| 2회차 자리에 3회차 파일 | "11장 제목이 다름" | 통과 |
| 5회차가 9장 | "5회차가 9장" 으로 멈춤 | 통과 |

```powershell
python -m unittest tests.test_gamma_rounds
```

```text
Ran 18 tests in 0.862s
OK
```

node 가 없는 PC 에서는 이 세 테스트를 건너뜁니다. 가짜로 시험한 것은 **스크립트의 논리**입니다. Google 의 실제 동작(권한, 테마 복사 모양)은 7절에서 사람이 확인합니다.

## 7. 사람이 할 일

### Gamma 에서 회차마다

1. 새로 만들기 → 가져오기 → 파일 가져오기 → `tools/gamma_rounds/round-N.md`.
2. 텍스트 **유지**, 카드 나누기 **`---` 기준**, 이미지 **없음**, **16:9**.
3. 추가 지시 칸에 `round-N-instructions.txt` 내용을 붙여 넣습니다.
4. 테마는 1회차에 고른 것을 다섯 번 모두 씁니다.
5. 10장이 맞는지 보고, 내보내기 → **PowerPoint(.pptx)**.

### Google Slides 로 바꾸기

1. Google Drive 에 다섯 .pptx 를 올립니다.
2. 하나씩 열어 파일 → **Google Slides 로 저장**. 회차마다 Google Slides 파일이 하나씩 생깁니다.
3. 바꾼 파일을 열어 10장인지, 글이 넘친 장이 없는지 봅니다. 넘친 글은 장을 나누지 말고 글을 줄여 고칩니다. 장 수가 10장에서 바뀌면 합치기가 멈춥니다.

### 합치기 (Apps Script)

1. script.google.com → 새 프로젝트 → `merge.gs` 전체를 붙여 넣습니다.
2. `ROUND_IDS` 에 1~5회차 Google Slides 주소를 **순서대로** 넣습니다.
3. 함수 `mergeRounds` 를 고르고 실행합니다. 처음 실행하면 Google Slides 접근 권한을 묻습니다. 내가 만든 스크립트이므로 허용합니다.
4. 실행 로그에 새 파일 주소와 `50장, 순서·제목 모두 같음` 이 나오면 끝입니다. `확인할 것` 이 나오면 그 장을 봅니다.

### 손으로 합치기

스크립트를 쓰고 싶지 않으면 Google Slides 기능만으로도 됩니다.

1. 1회차 Google Slides 파일을 복사해 합칠 파일로 씁니다.
2. 파일 → **슬라이드 가져오기** → 2회차 파일 → 모두 선택 → **원본 테마 유지** 체크 → 가져오기.
3. 3·4·5회차를 같은 방법으로 순서대로 가져옵니다.
4. 마지막 장이 50번인지, 11·21·31·41번 장의 제목이 원고의 회차 첫 카드와 같은지 봅니다.

손으로 하면 네 번 반복하고 순서 확인도 눈으로 합니다. 스크립트는 한 번 실행으로 합치고 50장 전부를 대조합니다.

## 8. 스킬로 한 줄 요청

같은 일을 다음에도 하려면 말 한 줄이면 되게 스킬로 묶었습니다(`.claude/skills/gamma-rounds/SKILL.md`).

```text
gamma: 회차별(10장 단위) Gamma 붙여넣기용 원고 생성: 각 회차마다 --- 구분선과 카드 제목·본문 분량을 맞춰 5번에 걸쳐 순차적으로 작성해
```

스킬은 이렇게 움직입니다.

1. 회차의 장들을 `pages/*.md` 에서 읽습니다. 쪽에 없는 숫자는 쓰지 않습니다.
2. `round-N.md` 10장을 쓰고 `gamma_rounds.py` 로 점검합니다. 통과해야 다음 회차로 갑니다.
3. 다섯 회차가 통과하면 `merge.gs` 가 생깁니다.
4. 카드에 쓴 숫자마다 어느 쪽에서 왔는지 표로 보고하고, `check_publish.py` 를 돌립니다.

카드 배분의 기본값은 이렇습니다.

| 회차 | 장 번호 | 카드 |
|---|---|---|
| 1 | 1~10 | 표지·이 책으로 만드는 앱·차례, 01(2), 02(2), 03(3) |
| 2 | 11~20 | 04(2), 05(3), 06(2), 07(3) |
| 3 | 21~30 | 08(3), 09(3), 10(2), 11(2) |
| 4 | 31~40 | 12(3), 13(4), 14(3) |
| 5 | 41~50 | 15(3), 16(4), 마무리(3) |

16-2 의 작업자 스킬과 같은 모양입니다. 글쓰기는 AI 가 하고, 셈(10장인지, 겹치는지)은 도구가 하고, 바깥 서비스에서 하는 일은 사람이 합니다.

## 9. 돌아보기

| 항목 | 결과 |
|---|---|
| 한도 | Gamma 무료 한 번 10장 → 10장 × 5회차 = 50장 |
| 원고 규칙 | 회차마다 정확히 10장, `---` 한 줄 구분, 제목 50개 모두 다름, 글머리 5줄·화면 280자 이하 |
| 도구 | `gamma_rounds.py`(점검, 회차 지시문, `merge.gs`) |
| 병합 | Apps Script `appendSlide`(테마째 복사) + 제목 순서 대조, 또는 슬라이드 가져오기 |
| 테스트 | 18개(가짜 `SlidesApp` 으로 node 에서 병합 3가지) |
| 아직 사람이 확인할 것 | Gamma 에서 다섯 회차 만들기, Google 에서 `mergeRounds` 실제 실행. 이 쪽을 쓴 12-15 에는 아직 하지 않았습니다 |

## 직접 해 보기

```powershell
cd D:\math20261127_wikidocs
python -m unittest tests.test_gamma_rounds -v
python tools/gamma_rounds.py
```

- `round-1.md` 가 없으면 `gamma_rounds.py` 는 무엇을 출력하나요? 스킬로 1회차를 만든 뒤 다시 돌려 보세요.
- `MAX_SCREEN_CHARS` 를 `100` 으로 낮추고 돌려 보세요. 어느 카드가 걸리나요? 확인한 뒤에는 원래대로 되돌립니다.
- `merge.gs` 의 `blank.remove();` 를 지우면 6절의 시험 가운데 어느 것이 실패할까요? 먼저 예상하고 돌려 봅니다.
