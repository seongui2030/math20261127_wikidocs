이 책 자체를 만든 기록입니다. 앱을 다 만든 교사가 마지막으로 하는 일은 **다른 교사가 따라 할 수 있게 남기는 것**입니다. 이 책(「수학 비서 1권」)과 연수용 「수학 비서 2권」은 위키독스에 GitHub 저장소를 연결해 씁니다. 이 쪽은 그 저장소의 모양, 올리기 전에 돌리는 점검 도구 두 개, 게시 절차를 묶은 `/book-publish` 스킬, 그리고 코드로 그린 표지·캐릭터·QR 을 다룹니다.

16장의 다른 쪽은 앱 저장소(`math20261127`)의 운영 일을 다뤘습니다. 이 쪽의 파일은 모두 **책 저장소**(1권)에 있습니다. 앱 코드는 한 줄도 바꾸지 않았습니다.

## 이 쪽에서 배울 것

- 위키독스 책 저장소의 모양과, 쪽 파일 규칙이 그렇게 정해진 까닭
- 사람이 놓치기 쉬운 것(비밀 키, 아이디, 전자책 변환 오류)을 **점검 도구**에 맡기는 방법
- 게시 절차를 **스킬**로 묶고, 바깥에 쓰는 일(push·동기화)은 사람에게 남기는 설계
- 그림 파일 없이 **코드로 표지 그리기**: 떨리는 볼펜 선, 입체 글자
- 베지어 곡선을 직접 계산해 캐릭터를 그리고, **부품 만들기와 합성하기를 나누는** 방법
- QR 을 만들고 **다시 읽어** 확인하기
- 출간 전에 책의 명령을 실습 압축파일로 처음부터 끝까지 따라 해 보는 시험

## 다룰 소스코드

1권 책 저장소(`math20261127_wikidocs`) 기준 경로입니다.

| 파일 | 역할 | 절 |
|---|---|---|
| `tools/check_ebook.py` | 전자책(EPUB·PDF) 변환 오류 미리 찾기 | 3 |
| `tools/check_publish.py` | push 전 종합 점검: 비밀 값·아이디·TOC·분량, 끝 줄 "올려도 됨" | 3 |
| `.claude/skills/book-publish/SKILL.md` | 게시 절차 스킬 | 4 |
| `tools/make_cover.py` | 표지 그리기, 동물 부품·QR 얹기 | 5, 7 |
| `tools/critters.py` | 볼펜 선화 동물 부품 만들기 | 6 |
| `tests/test_critters.py` | 동물 부품 테스트 12개 | 6 |
| `tests/test_make_cover.py` | 표지 합성·QR·A4 테스트 18개 | 6, 7 |
| `.claude/skills/critter/SKILL.md` | 동물을 하나 더하는 스킬 | 8 |
| `tools/cover_critters_plan.md` | 표지·캐릭터·QR 계획서 | 전체 |
| `tools/cover_prompt.md` | 같은 표지를 다른 도구로 만들 때 붙여 넣는 지시문 | 5 |

## 1. 책 저장소의 모양

```text
math20261127_wikidocs/
  README.md        첫 줄 "# 수학 비서 1권" = 책 제목
  TOC.md           목차: 장은 들여쓰기 없이, 쪽은 2칸 들여쓰기
  pages/           쪽 파일 하나 = 위키독스 한 쪽 (01-1-introduction.md …)
  assets/          그림 (영문·숫자·하이픈 이름)
  tools/           점검 도구, 표지 도구, 프롬프트
  tests/           도구 테스트
  .claude/skills/  /book-publish, /critter
```

위키독스는 GitHub 저장소를 가져와 `TOC.md` 의 순서대로 쪽을 만듭니다. 쪽 제목은 TOC 의 글자에서 나오므로 쪽 파일 안에는 제목 줄을 쓰지 않습니다. TOC 한 줄은 이런 모양입니다.

```markdown
- [16. 확장: 멀티 에이전트 오케스트레이션 (운영 비서)](pages/16-orchestration.md)
  - [16-8. 위키독스 책 쓰기: 점검 도구, 표지, 캐릭터](pages/16-8-wikidocs-book.md)
```

## 2. 쪽 규칙과 그 까닭

규칙은 처음부터 있던 것이 아니라 **전자책을 만들다가 실제로 난 오류**에서 나왔습니다.

| 규칙 | 까닭 |
|---|---|
| 쪽 파일 첫 줄에 제목을 쓰지 않음 | 위키독스가 TOC 글자로 제목을 붙여 같은 제목이 두 번 나옴 |
| 절은 `##` 부터, `#` 금지 | 전자책 목차에서 쪽보다 높은 단계로 잡힘 |
| 코드 밖에서 역슬래시+영문 금지 | 전자책 변환기가 LaTeX 명령으로 읽어 깨짐. 경로·수식은 인라인 코드나 `$…$` 안에 |
| 코드 상자·인라인 코드 안에 이모지 금지 | PDF 글꼴에 없는 글자라 빈 네모로 나옴 |
| 가로 구분선(`---`) 금지 | 변환기가 쪽 나눔·표 머리로 잘못 읽음 |
| 그림 파일 이름은 영문·숫자·하이픈 | 한글 이름은 전자책 안 경로에서 깨짐 |
| 이미 올린 그림은 새 이름으로 고침 | 위키독스는 그림을 경로로 기억해 같은 이름이면 옛 그림이 남음 |

규칙이 일곱 개면 사람은 반드시 하나쯤 놓칩니다. 그래서 규칙을 문서로 두지 않고 **도구로** 만들었습니다.

## 3. 점검 도구 두 개

### check_ebook.py: 전자책 오류를 미리

ebook-maker 가 실제로 낸 오류·경고를 그대로 코드로 옮긴 도구입니다. 핵심은 쪽 파일을 한 줄씩 읽으며 **코드 상자 안인지 밖인지**를 따라가는 것입니다.

```python
    in_code = False
    for i, line in enumerate(lines, 1):
        if line.lstrip().startswith(("```", "~~~")):
            in_code = not in_code
            continue
        if in_code:
            if EMOJI.search(line):
                report("W1", p.name, i, line)
            if NO_CODE_GLYPH.search(line):
                report("W4", p.name, i, line)
            continue
        if re.match(r"#\s", line):
            report("E1", p.name, i, line)
        if re.fullmatch(r"\s*(-{3,}|\*{3,}|_{3,})\s*", line):
            report("W2", p.name, i, line)
        ticks = [m.start() for m in re.finditer("`", line)]
        if len(ticks) >= 2 and EMOJI.search(line[ticks[0]:ticks[-1]]):
            report("W1", p.name, i, line)
        if any(NO_CODE_GLYPH.search(m.group(2)) for m in INLINE.finditer(line)):
            report("W4", p.name, i, line)
        plain = MATH.sub("", INLINE.sub("", line))
        if re.search(r"\\[A-Za-z0-9]", plain):
            report("E3", p.name, i, line)
        for href in PAGE_LINK.findall(INLINE.sub("", line)):
            if not re.match(r"[a-z][a-z0-9+.-]*:", href, re.I) and href.split("#")[0].endswith(".md"):
                report("W5", p.name, i, line)
                break
        if toc_text:
            for name in WIKI_LINK.findall(INLINE.sub("", line)):
                if name.strip() not in titles.values():
                    report("W6", p.name, i, line)
                    break
```

1. 코드 상자를 여닫는 줄을 만날 때마다 `in_code` 를 뒤집습니다. 코드 안에서는 이모지(W1)와 코드 글꼴에 없는 글자(W4)만 봅니다. 코드 안의 `#` 은 파이썬 주석이라 제목이 아닙니다.
2. 코드 밖에서는 `# ` 로 시작하는 줄(E1)과 가로 구분선(W2)을 찾습니다.
3. 한 줄의 첫 백틱과 마지막 백틱 사이에 이모지가 있으면 W1 입니다. 인라인 코드가 여러 개여도 한 번에 잡힙니다.
4. W4 는 12-16 전자책 v2 를 받은 뒤 더했습니다. PDF 의 코드 글꼴에는 원문자(①~⑩)와 ℃·∛·∠·★ 같은 기호가 없어 코드 상자와 인라인 코드에서 빈 네모로 나왔고, 위키독스는 코드 글꼴에 대체 글꼴을 지정할 수 없다고 답했습니다. 본문 글꼴에는 이 글자들이 있으므로 코드 영역만 봅니다. 걸리면 따옴표 안의 실제 문자열은 같은 값의 이스케이프로, 주석·출력의 번호는 (1) 로 바꿉니다(01장 앞의 안내). 테스트는 `tests/test_check_ebook.py` 에 있습니다.
5. 역슬래시 검사(E3)는 인라인 코드와 수식을 **먼저 지운 뒤** 합니다. 그래야 `$\frac{1}{2}$` 이나 인라인 코드 속 Windows 경로는 통과하고, 본문에 그냥 쓴 역슬래시 명령만 걸립니다.
6. W5 는 12-19 판매본 전자책을 검사하다 더했습니다. 장 첫 쪽의 하위 쪽 목록을 `[01-1. …](01-1-what-we-build.md)` 처럼 쪽 파일 이름으로 걸었더니, 웹 책에서는 위키독스 첫 화면으로 가고 PDF·EPUB 에서는 열리지 않았습니다(1권 76곳, 2권 52곳). 글자 검사만 하던 PDF 점검이 놓친 문제입니다. 그래서 인라인 코드를 지운 뒤 `http:` 같은 주소가 아니면서 `.md` 로 끝나는 링크를 찾습니다.
7. 처음에는 끊긴 링크를 위키독스 쪽 주소(`https://wikidocs.net/번호`)로 고쳤습니다. 웹 책에서는 열렸지만 전자책에서는 누르면 브라우저가 열립니다. 위키독스가 권한 `[[쪽 제목]]` 을 한 줄만 시험해 보니(12-20) 웹 책과 EPUB·PDF 모두 책 안 링크가 되었고, 쪽 번호(`[[517461]]`)·파일 이름(`[[01-1-what-we-build]]`)은 링크가 되지 않았습니다. 그래서 다른 쪽 링크는 모두 `[[쪽 제목]]` 으로 바꾸고, 제목이 TOC.md 의 쪽 제목과 한 글자라도 다르면 W6 으로 알립니다(`titles` 는 TOC.md 에서 읽은 쪽 제목 목록).

같은 파일 아래쪽은 그림 링크가 실제 파일을 가리키는지(E4), TOC 와 쪽 파일이 짝이 맞는지(E5)를 봅니다. 문제가 없으면 끝 줄이 `문제 없음` 입니다.

### check_publish.py: 올려도 되는지

책은 공개 저장소에 올라갑니다. 1권은 실제 운영 기록이라 본문에 키·아이디·학교 코드가 섞여 들어오기 쉽습니다. 이 도구는 **git 에 올라갈 파일만** 골라 검사합니다.

```python
def published_files() -> list[Path]:
    """git 에 올라갈 파일(이미 올린 것 + 새 파일, .gitignore 로 빠진 것 제외)."""
    out = git("ls-files", "--cached", "--others", "--exclude-standard", "-z")
    return [ROOT / f for f in out.split("\0") if f and (ROOT / f).is_file()]
```

`--others --exclude-standard` 를 함께 주면 아직 `git add` 하지 않은 새 파일도 들어오고 `.gitignore` 로 뺀 파일은 빠집니다. "지금 `git add -A` 하면 올라갈 것" 과 정확히 같은 목록입니다.

무엇을 숨길지도 코드가 찾습니다.

```python
def personal_tokens(extra: list[str]) -> list[str]:
    toks = {git("config", "user.name"), git("config", "user.email")}
    m = re.search(r"github\.com[/:]([^/]+)/", git("remote", "get-url", "origin"))
    if m:
        toks.add(m.group(1))
    toks.update(extra)
    return sorted(t for t in toks if t and len(t) >= 3)
```

git 이름·이메일과 GitHub 아이디(원격 주소에서 꺼냄)는 저장소가 이미 알고 있으므로 따로 적지 않아도 됩니다. Space 아이디나 학교 이름처럼 저장소가 모르는 글자는 `--extra` 로 줍니다. 숨길 글자를 **파일에 적어 두지 않는** 것이 요점입니다. 숨길 목록을 저장소에 넣으면 그 목록이 그대로 공개되기 때문입니다.

키 모양 검사는 정규식 목록입니다. 책에는 설명용 가짜 키도 나오므로 예시 값은 빼 줍니다.

```python
            for name, pat in SECRET_PATTERNS:
                for m in pat.finditer(line):
                    if not PLACEHOLDER.search(m.group(0)):
                        err("S1", f"{rel}:{i}", name)
            low = line.lower()
            for t in tokens:
                if t.lower() in low:
                    err("S2", f"{rel}:{i}", "개인 식별 글자 → 〈아이디〉·〈이름〉 처럼 가림")
```

이 밖에 TOC 줄 형식(T1·T2), README 첫 줄(T3), `check_ebook.py` 결과(E), 이미 올린 그림을 같은 이름으로 고쳤는지(W-그림), 본문이 A4 100쪽 이상인지(W-분량)를 봅니다. 위키독스 전자책 배포 조건이 A4 100쪽 이상이라 분량도 점검에 넣었습니다. 본문 2,750자를 A4 한 쪽으로 어림합니다.

```text
check_ebook: 쪽 〈N〉개 점검: 문제 없음

파일 〈N〉개 · 쪽 파일 〈N〉개 · 본문 약 A4 〈N〉쪽 · 경고 0
올려도 됨
```

끝 줄이 `올려도 됨` 이 아니면 push 하지 않습니다. 오류(S·T·E)는 막고, 경고(W)는 알리기만 합니다.

## 4. /book-publish 스킬

게시 순서를 스킬 하나로 묶었습니다(`.claude/skills/book-publish/SKILL.md`). 16-2 의 작업자 스킬과 같은 모양입니다. 절차는 지시서가, 셈은 점검 도구가 맡습니다.

| 순서 | 누가 | 하는 일 |
|---|---|---|
| 1 | Claude | 바뀐 쪽 확인(`git status`) |
| 2 | Claude | TOC.md·README.md 맞추기 |
| 3 | Claude | `check_publish.py` 끝 줄이 "올려도 됨" 이 될 때까지 고치기 |
| 4 | Claude | 그림 이름 점검, 내려받기 압축 다시 만들기(2권) |
| 5 | Claude | 표지(사용자가 원할 때만) |
| 6 | Claude | 출간 전 확인: 실습 압축파일 시험이 끝났는지, 책의 숫자가 압축파일과 같은지 |
| 7 | 사람 | 커밋 메시지 확인 → `git push` |
| 8 | 사람 | 위키독스에서 GitHub 동기화 → 전자책 만들기 → 빈 네모·깨진 수식 확인 |

7·8 이 사람 몫인 까닭은 16장 전체와 같습니다. 바깥에 쓰는 일은 되돌리기 어렵고, 공개 저장소는 한 번 올라가면 남습니다.

## 5. 표지: 그림 파일 없이 코드로

표지는 `tools/make_cover.py` 가 922×1200 PNG 로 그립니다. 바깥 그림 파일을 하나도 쓰지 않습니다. 저작권 걱정이 없고, 2권 표지는 라벨과 배지만 바꿔 같은 코드로 나옵니다.

```powershell
python tools/make_cover.py --book 1 --preview 작게.png
```

### 볼펜 선: wobble 과 pen

컴퓨터가 그은 직선은 너무 반듯해서 손그림처럼 보이지 않습니다. 선을 10px 마다 잘게 나누고 점마다 조금씩 흔듭니다.

```python
def wobble(pts, amp=1.4, step=10):
    """직선 조각들을 잘게 나누고 조금씩 흔들어 볼펜으로 그은 느낌을 낸다."""
    out = []
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        n = max(1, int(math.hypot(x2 - x1, y2 - y1) / step))
        for i in range(n):
            t = i / n
            out.append((x1 + (x2 - x1) * t + rnd.uniform(-amp, amp), y1 + (y2 - y1) * t + rnd.uniform(-amp, amp)))
    out.append(pts[-1])
    return out


def pen(d, pts, w=4, color=PEN, amp=1.4):
    d.line(wobble(pts, amp), fill=color, width=w, joint="curve")
```

- `t = i / n` 은 선분 위의 비율입니다. 시작점에서 `t` 만큼 간 점을 구하고 `±amp` 만큼 흔듭니다.
- 마지막 점은 흔들지 않고 그대로 붙입니다. 사각형처럼 닫힌 모양의 끝이 벌어지지 않습니다.
- `joint="curve"` 는 꺾이는 곳을 둥글게 이어 볼펜 자국처럼 보이게 합니다.
- `rnd = random.Random(2026)` 으로 씨앗을 고정했으므로 선의 떨림은 실행할 때마다 같습니다.

사다리·휴대폰·그래프·삼각자·공책 아이콘은 모두 이 `pen` 으로 그립니다.

### 입체 제목

```python
def block_text(d, xy, text, f, depth=7):
    """입체 글자: 오른쪽 아래로 그림자를 겹쳐 쌓는다."""
    x, y = xy
    for k in range(depth, 0, -1):
        d.text((x + k, y + k), text, font=f, fill=SHADOW)
    d.text((x, y), text, font=f, fill=INK)
```

그림자 색 글자를 오른쪽 아래로 1px 씩 7번 겹친 뒤 맨 위에 본래 색 글자를 씁니다. 먼 것부터 그려야(`range(depth, 0, -1)`) 가까운 그림자가 위에 덮입니다.

크래프트지 바탕은 `Image.effect_noise` 로 만든 잡음에서 밝은 점만 골라 연한 색을 섞고 살짝 흐립니다. 이 잡음은 씨앗이 없어 바탕은 실행할 때마다 조금씩 다릅니다. 그래서 7절의 테스트는 표지 전체를 비교하지 않고 **얹은 것이 있을 때와 없을 때**를 비교합니다.

같은 표지를 이미지 생성 AI·Canva 로 만들고 싶으면 `tools/cover_prompt.md` 를 붙여 넣습니다. 색 값·좌표·글자가 코드와 같게 적혀 있습니다.

## 6. 캐릭터: 베지어 곡선과 투명 부품

표지에 작은 동물 셋을 얹었습니다. 표정은 동물마다 하나입니다. 이름처럼 **하찮게 귀여운** 표정을 골랐습니다.

![멍한 햄스터, 억울한 고양이, 귀찮은 곰](../assets/16-8-critters-sheet.png)

### 베지어 곡선을 직접 계산하기

둥근 몸, 휜 귀, 물결 입은 모두 3차 베지어 곡선입니다. 그림 도구를 쓰지 않고 식을 그대로 코드로 옮겼습니다.

$$B(t) = (1-t)^3 P_0 + 3(1-t)^2 t\,P_1 + 3(1-t)t^2 P_2 + t^3 P_3,\quad 0 \le t \le 1$$

```python
def bezier(p0, p1, p2, p3, n: int = 24) -> list[tuple[float, float]]:
    """3차 베지어 곡선 위의 점 n+1 개.
    B(t) = (1-t)^3 P0 + 3(1-t)^2 t P1 + 3(1-t) t^2 P2 + t^3 P3,  t = 0, 1/n, …, 1
    P0·P3 은 곡선이 지나는 끝점, P1·P2 는 곡선을 끌어당기는 조절점이다."""
    pts = []
    for i in range(n + 1):
        t = i / n
        a, b, c, d = (1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t ** 2, t ** 3
        pts.append((a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0],
                    a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]))
    return pts
```

- 네 계수 `a, b, c, d` 의 합은 언제나 1 입니다($((1-t)+t)^3 = 1$ 의 전개). 그래서 곡선 위의 점은 네 점의 가중 평균이고, 네 점이 만든 사각형 밖으로 나가지 않습니다.
- `t = 0` 이면 `P0`, `t = 1` 이면 `P3` 입니다. 곡선은 끝점은 지나고 조절점은 지나지 않습니다.
- 타원은 이 곡선 네 조각으로 만듭니다. 조절점을 반지름의 0.5523 배(`KAPPA`) 떨어뜨리면 원과의 차이가 반지름의 0.03% 안쪽입니다.

이 식은 고등학교 수학과 바로 이어집니다. 테스트도 수학으로 씁니다.

```python
    def test_midpoint_formula(self):
        # t=0.5 이면 (P0 + 3P1 + 3P2 + P3) / 8
        mid = C.bezier((0, 0), (8, 16), (24, 16), (32, 0), n=2)[1]
        self.assertAlmostEqual(mid[0], (0 + 24 + 72 + 32) / 8)
        self.assertAlmostEqual(mid[1], (0 + 48 + 48 + 0) / 8)
```

$t = \frac{1}{2}$ 이면 계수가 $\frac{1}{8}, \frac{3}{8}, \frac{3}{8}, \frac{1}{8}$ 이라 중점은 $(P_0 + 3P_1 + 3P_2 + P_3)/8$ 입니다.

### 3배로 그려 줄이기

PIL 의 선은 계단처럼 각이 집니다. 부품을 원하는 크기의 3배(`S = 3`)로 그린 뒤 LANCZOS 로 줄이면 가장자리가 부드러워집니다.

```python
def part(name: str, width: int = 240) -> Image.Image:
    """동물 하나를 투명 배경 RGBA 로. 가로 width, 세로는 부품 상자 비율대로."""
    if name not in ANIMALS:
        raise KeyError(f"모르는 동물 '{name}'. 고를 수 있는 이름: {', '.join(ANIMALS)}")
    a = ANIMALS[name]
    height = round(width * a.box[1] / a.box[0])
    k = width * S / a.box[0]
    big = Image.new("RGBA", (width * S, height * S), (0, 0, 0, 0))
    a.draw(Pen(ImageDraw.Draw(big), k, name))
    return big.resize((width, height), Image.LANCZOS)
```

- 바탕이 `(0, 0, 0, 0)`, 완전히 투명합니다. 부품은 어느 그림 위에 놓아도 됩니다.
- 동물 함수는 자기 상자(예: 햄스터 260×236) 안의 좌표로만 그립니다. 몇 배로 그릴지(`k`)는 `Pen` 이 맡습니다.
- `Pen` 의 떨림 씨앗은 동물 이름입니다(`random.Random(name)`). 같은 이름이면 언제나 같은 그림이 나옵니다. 테스트 `test_same_input_same_picture` 가 이것을 확인합니다.

동물 함수는 표정을 만드는 특징을 독스트링에 적습니다.

```python
def bear(p: Pen):
    """귀찮음: 바닥에 납작 엎드림, 반쯤 감은 일자 눈, 무표정 입, 한숨 구름"""
```

### 부품 만들기와 합성하기를 나눈다

```text
tools/critters.py --parts assets/critters
   │  만들기: hamster.png · cat.png · bear.png (투명 PNG)
   ▼
tools/make_cover.py --critters assets/critters
      합성하기: 위 PNG 를 읽기만 해서 자리에 붙임
```

`make_cover.py` 는 `critters.py` 를 부르지 않고 부품 폴더의 PNG 만 읽습니다. 그래서

- 동물을 고쳐도 표지 코드는 그대로입니다.
- 부품은 같은 이름의 다른 그림(학생이 그린 PNG)으로 바꿔 끼울 수 있습니다.
- 두 도구를 따로 테스트할 수 있습니다.

16장의 작업자–점검 도구 나누기와 같은 생각입니다. **만드는 쪽과 쓰는 쪽은 파일 형식 하나로만 만납니다.**

### 글자를 가리면 멈춘다

`make()` 는 표지를 그리면서 글자가 차지한 사각형을 `boxes` 에 모읍니다(라벨, 제목, 부제 두 줄, 학교급). 동물과 QR 을 얹은 뒤 겹치는지 셉니다.

```python
    for name, box in placed.items():                                   # 마지막 점검: 글자를 가리면 멈춤
        for tname, tb in boxes.items():
            if box[0] < tb[2] and tb[0] < box[2] and box[1] < tb[3] and tb[1] < box[3]:
                raise SystemExit(f"{name} 가 {tname} 글자를 가립니다. PLACES·QR_BOX 를 고치세요.")
```

두 사각형이 겹치려면 가로로도 겹치고 세로로도 겹쳐야 합니다. 네 부등식이 모두 참일 때만 멈춥니다. 동물이 놓이는 자리는 `PLACES` 한 곳에 모았습니다.

```python
PLACES = {
    "cat": (500, 206, 128),        # 방 윗선 너머로 빼꼼
    "hamster": (676, 206, 112),    # 방 오른쪽 위, 윗선에 걸터앉음
    "bear": (520, 1008, 190),      # 부제 둘째 줄 오른쪽, 물결선 위에 엎드림
}
```

`(왼쪽 x, 아래 y, 가로)` 입니다. 위 y 가 아니라 **아래 y** 를 기준으로 두어, 부품의 세로가 바뀌어도 앉은 자리는 같습니다.

![캐릭터를 얹은 1권 표지 시험판(QR 없음)](../assets/16-8-cover-critters.png)

## 7. QR: 만들고 다시 읽기

표지 오른쪽 아래에 **위키독스 책 주소** QR 을 넣습니다. 종이로 뽑은 표지나 연수 자료에서 휴대폰으로 바로 책을 열 수 있게 하려는 것입니다.

```python
def make_qr(url: str) -> Image.Image:
    """QR 코드를 코드로 만든다(오류 정정 M, 여백 4칸). 짙은 갈색 점, 크림 바탕. 한 변 QR_MIN px 이상."""
    try:
        import qrcode
    except ImportError:
        raise SystemExit("QR 을 만들려면 먼저: pip install qrcode")
    q = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, border=4, box_size=1)
    q.add_data(url)
    q.make(fit=True)
    m = q.get_matrix()                                  # 여백 포함 칸 목록 (True = 검은 칸)
    n = len(m)
    cell = max(1, -(-QR_MIN // n))                      # 올림: n 칸 x cell >= QR_MIN
    im = Image.new("RGB", (n * cell, n * cell), (250, 238, 214))
    d = ImageDraw.Draw(im)
    for r, row in enumerate(m):
        for c, v in enumerate(row):
            if v:
                d.rectangle([c * cell, r * cell, (c + 1) * cell - 1, (r + 1) * cell - 1], fill=INK)
    return im
```

- `qrcode` 의 그림 기능을 쓰지 않고 **칸 목록**(`get_matrix`)만 받아 직접 칠합니다. 표지 색(짙은 갈색 점, 크림 바탕)에 맞추고, 칸 크기를 정수로 맞춰 흐려지지 않게 하려는 것입니다.
- `-(-a // b)` 는 정수 올림입니다. 한 변이 140px 보다 작아지지 않습니다. 썸네일이 아닌 인쇄 표지에서 휴대폰이 읽을 수 있는 크기입니다.
- 오류 정정 M 은 칸의 약 15% 가 가려져도 읽힙니다. 크래프트지 바탕 잡음을 견딜 만큼입니다.
- 여백(`border=4`)은 QR 규격이 요구하는 조용한 칸입니다. 이것을 줄이면 읽히지 않는 휴대폰이 있습니다.

만든 뒤에는 **표지 그림 전체에서 다시 읽어** 넣은 주소와 같은지 확인합니다.

```python
    if a.qr:
        got = read_qr(img) if _has("zxingcpp") else None
        if got is None:
            print("QR 다시 읽기: 건너뜀 (pip install zxing-cpp)")
        elif got != [a.qr]:
            raise SystemExit(f"QR 을 다시 읽으니 {got} — 넣은 주소와 다릅니다.")
        else:
            print("QR 다시 읽기: 같음")
```

QR 을 넣은 사람은 대개 자기 휴대폰으로 한 번 찍어 보고 끝냅니다. 코드로 다시 읽으면 표지를 고칠 때마다 같은 확인이 저절로 됩니다. 읽는 쪽은 zxing-cpp 입니다. 12-15 시험에서 OpenCV 의 QR 읽기는 15-9 의 앱 QR 을 읽지 못했고 zxing-cpp 는 읽었습니다.

### 운영 주소를 넣지 않는 까닭

QR 에는 **책 주소만** 넣습니다. 앱(Space) 주소는 넣지 않습니다.

- 앱 주소에는 Space 아이디가 들어 있습니다. 표지는 책보다 더 널리 퍼지는 그림이라 아이디를 가리기 어렵습니다.
- 앱은 학교 계정으로만 들어가는 운영 서비스입니다. 아무나 찍어 들어올 이유가 없습니다.
- 체험용 Space 를 따로 만드는 안도 검토했지만, 조직 계정과 새 개인 계정은 무료로 Docker Space 를 만들 수 없었습니다. 체험 Space 는 만들지 않기로 했습니다.

그래서 주소는 **명령의 인자로만** 주고 어떤 파일에도 적지 않습니다. 테스트는 `https://example.test/book/12345` 같은 가짜 주소를 씁니다.

```powershell
pip install qrcode zxing-cpp
python tools/critters.py --parts assets/critters
python tools/make_cover.py --book 1 --out assets/cover-v2.png --preview 작게.png --critters assets/critters --qr 〈책 주소〉
```

```text
저장: assets\cover-v2.png (922, 1200)
QR 다시 읽기: 같음
썸네일: 작게.png
```

이미 위키독스에 올린 표지는 `cover.png` 입니다. 새 표지는 2절의 규칙대로 새 이름(`cover-v2.png`)으로 만듭니다.

### 판매용 A4 표지: --a4 (12-16 추가)

전자책을 팔려면 위키독스에 A4 크기 표지(PDF·JPG·PNG)를 보냅니다. 922×1200 은 A4 비율(1:1.414)이 아니고, 작은 그림을 키우면 볼펜 선과 QR 이 흐려집니다. 그래서 `--a4` 를 주면 **같은 그림을 2480×3508(300dpi) 판에 처음부터 다시 그리도록** 고쳤습니다.

```python
A4 = (2480, 3508)                 # 판매용 전자책 표지 (A4, 300dpi)
A4_SCALE = A4[0] / W              # 가로를 꽉 채우는 배율 (약 2.69)
```

그리는 코드는 하나도 바꾸지 않았습니다. `ImageDraw` 를 감싼 `ScaledDraw` 가 922×1200 좌표를 받아 배율을 곱하고 가운데로 옮겨 그립니다.

```python
class ScaledDraw:
    """ImageDraw 를 감싸 좌표·선 굵기·글자 크기를 s 배로 키우고 (ox, oy) 만큼 옮겨 그린다.
    그리는 코드는 922x1200 좌표 그대로 쓰고, 길이·상자(textlength·textbbox)도 그 단위로 돌려준다."""

    def _pt(self, x, y):
        return (self.ox + x * self.s, self.oy + y * self.s)

    def _f(self, f):
        key = (f.path, f.size)
        if key not in self._fonts:
            self._fonts[key] = ImageFont.truetype(f.path, round(f.size * self.s))
        return self._fonts[key]

    def textlength(self, text, font=None):
        return self.d.textlength(text, font=self._f(font)) / self.s


def _canvas(img: Image.Image, s: float):
    """img 위에 922x1200 좌표로 그릴 붓. s 가 1 이고 크기가 원래와 같으면 그냥 ImageDraw (예전과 똑같음)."""
    d = ImageDraw.Draw(img)
    if s == 1 and img.size == (W, H):
        return d
    return ScaledDraw(d, s, (img.width - W * s) / 2, (img.height - H * s) / 2)
```

- 글자 크기도 배율만큼 키운 글꼴로 다시 만듭니다. 그림을 키운 것이 아니라 **큰 글꼴로 새로 쓴 것**이라 글자 가장자리가 선명합니다.
- `textlength`·`textbbox` 는 다시 922×1200 단위로 나눠 돌려줍니다. 그래서 글자 상자(`boxes`)로 동물·QR 이 글자를 가리는지 세는 코드(6절)가 A4 에서도 그대로 돕니다.
- 가로를 꽉 채우면 세로가 남습니다(1200×2.69 ≈ 3227). 남는 위아래는 크래프트지 바탕으로 채웁니다.
- `--a4` 를 주지 않으면 `_canvas` 가 예전 `ImageDraw` 를 그대로 돌려줍니다. 이미 올린 922×1200 표지는 한 점도 바뀌지 않습니다.
- 제목 입체 그림자는 1px 씩 겹쳐 그리던 것이라 2.69배로 키우니 계단이 보였습니다. 배율만큼 더 잘게 겹치도록 고쳤습니다.

```powershell
python tools/make_cover.py --book 1 --a4 --out 〈A4 표지.png〉 --preview 작게.png --critters assets/critters --qr 〈책 주소〉
```

```text
저장: 〈A4 표지.png〉 (2480, 3508)
QR 다시 읽기: 같음
썸네일: 작게.png
```

A4 표지는 위키독스에 메일로 보내는 파일이라 책 저장소에 넣지 않았습니다(초본 PDF 처럼 저장소 밖 폴더에 둡니다). 테스트(`A4CoverTest`)는 먼저 써서 5개가 실패하는 것을 본 뒤 만들었습니다. 크기가 2480×3508 인지, 글자·동물·QR 자리가 922×1200 판과 3px 안에서 같은지, 제목 자리에 잉크가 실제로 많이 찍혔는지(빈 그림이 아닌지), QR 이 원래 크기와 휴대폰 화면 크기(620×877)로 줄인 그림 모두에서 읽히는지, 썸네일 비율이 A4 인지를 봅니다.

### 테스트 먼저

두 도구는 테스트를 먼저 쓰고 실패를 본 뒤 만들었습니다.

```powershell
python -m unittest tests.test_critters tests.test_make_cover
```

```text
Ran 25 tests in 2.046s
OK
```

12-16 에 A4 테스트 5개를 더한 뒤에는 `Ran 30 tests` 입니다(`test_make_cover` 18개).

표지 테스트에서 가장 중요한 것은 첫 번째입니다.

```python
    def test_no_options_changes_nothing(self):
        out, placed = M.add_extras(self.base.copy(), self.boxes)
        self.assertEqual(out.tobytes(), self.base.tobytes())
        self.assertEqual(placed, {})
```

옵션을 주지 않으면 표지가 **한 점도** 바뀌지 않습니다. 이미 올린 1·2권 표지를 다시 만들어도 예전과 같다는 보장입니다. 2권은 위쪽 라벨이 1권보다 길어(x 578 까지) 1권 자리에 고양이를 두면 라벨을 가립니다. 실제로 도구가 `cat 가 label 글자를 가립니다` 로 멈췄습니다. 그래서 자리 표를 책마다 따로 두었습니다(`PLACES_BY_BOOK`, 2권은 고양이·햄스터를 오른쪽으로). 테스트는 2권 동물이 글자를 가리지 않는지, 동물끼리 겹치지 않는지도 봅니다. 같은 `make_cover.py` 를 1·2권 저장소에 둡니다.

QR 테스트는 `qrcode`·`zxing-cpp` 가 없으면 건너뜁니다(`skipUnless`). 표지만 만드는 사람에게 두 패키지를 강요하지 않습니다.

## 8. 고등학생 실습: 동물 하나 더하기

동물을 더하는 절차는 `/critter` 스킬(`.claude/skills/critter/SKILL.md`)에 적었습니다.

1. 동물·표정·쓰임을 정한다.
2. 사람 캐릭터, 이미 알려진 캐릭터와 닮은 그림은 만들지 않는다(이름·대표 색 조합·상징 소품·얼굴 비율을 따라 하지 않는다).
3. 테스트에 새 이름과 표정을 넣고 빨강을 본다.
4. 동물 함수를 그리고 `ANIMALS` 에 등록해 초록을 본다.
5. `--sheet` 로 보여 주고, 승인받으면 `--parts` 로 부품을 저장한다.
6. 표지에 넣는 것은 따로 승인받는다.

이 스킬은 16장 패턴(지시서 + 점검 도구 + 승인 관문)의 **가장 작은 예**입니다. 수업에서는 이렇게 씁니다.

| 누가 | 무엇을 |
|---|---|
| 교사 | `/critter` 로 동물 하나를 더하는 과정을 시연한다. 테스트가 빨강에서 초록으로 바뀌는 순간을 보여 준다. |
| 학생 모둠 A | **에이전트 없이** `critters.py` 에 자기 동물 하나를 더한다. 테스트를 먼저 쓰고, 베지어 조절점을 손으로 옮기며 표정을 만든다. |
| 학생 모둠 B | 모둠 A 가 만든 부품 PNG 만 받아 자기 포스터·표지에 합성한다. `critters.py` 는 열지 않는다. |

모둠 B 가 모둠 A 의 코드를 몰라도 일이 되는 것을 직접 겪게 하는 것이 목표입니다. 6절의 "만드는 쪽과 쓰는 쪽은 파일 형식 하나로만 만난다" 가 교실에서 그대로 재현됩니다. 베지어 곡선 위의 점이 네 점의 가중 평균이라는 것(6절)은 선분의 내분점을 거듭해 얻는 것으로도 설명할 수 있어, 내분점을 배운 학생과 함께 식을 따라가 볼 수 있습니다.

## 9. 출간 전 100% 시험

위키독스에 올리기 전에 두 책의 명령을 **독자가 받는 실습 압축파일로** 처음부터 끝까지 따라 해 봤습니다(12-15). 앱 저장소에서 돌린 결과가 아니라 압축파일을 새 폴더에 풀어 돌린 결과가 책과 같은지 보는 시험입니다.

| 책 | 압축파일 | 시험 범위 | 끝난 뒤 테스트 |
|---|---|---|---|
| 1권 | `math-ai-tutor-book1.zip` 184파일 | 01~16장 | 537개 통과 |
| 2권 | `math-ai-tutor-2022.zip` 170파일 | 01~10장 | 491개 통과 |

외부 쓰기 단계(DB 적재, Storage 업로드, 배포)는 시험하지 않았습니다. 그 앞까지의 출력이 책과 같은지를 봤습니다.

시험이 찾은 것은 대부분 **책이 코드보다 늦은 곳**이었습니다.

| 찾은 것 | 고친 곳 |
|---|---|
| 발췌 코드가 그 뒤 바뀐 코드보다 옛것(예: 02-3, 14-5, 15-7) | 책: 지금 코드로 바꾸고 설명 보충 |
| 날짜에 따라 달라지는 숫자를 "언제나 같다" 고 적음(05장) | 책: 켠 날마다 다르다는 설명 |
| 패키지 판에 따라 결과가 다름(14-1, pypdf 7.4.0) | 책: 필자 판(`pypdf==6.16.2`) 설치 명령과 새 판 숫자 |
| 16-7 비교 코드가 적재 행을 그대로 써서 차이가 0 으로 나옴 | 책: `public_view(_finish(q))` |
| 실습 압축파일에 문서 하나가 빠짐, README 머리말 문제 | 앱 저장소 스크립트(테스트 먼저) |
| 조사 스크립트가 단원 이름 짝을 잘못 맞춤 | 앱 저장소 스크립트(테스트 먼저) |

앱·스크립트를 고친 것은 모두 사용자 승인 뒤 테스트를 먼저 쓰고 고쳤습니다. 고친 뒤에는 압축파일을 다시 만들어 테스트 수를 다시 셌습니다. 책의 날짜 붙은 기록 숫자(예: 그날의 테스트 수)는 그대로 두고 "1권 실습 압축파일 12-15 판은 …" 처럼 한 줄을 덧붙였습니다. 기록은 기록으로 남기고, 독자가 지금 받는 파일의 숫자는 따로 알려 주는 것입니다.

## 10. 돌아보기

| 항목 | 결과 |
|---|---|
| 점검 도구 | `check_ebook.py`(전자책 오류), `check_publish.py`(비밀 값·아이디·TOC·분량), 끝 줄 "올려도 됨" |
| 스킬 | `/book-publish`(게시 8단계), `/critter`(동물 하나 더하기) |
| 표지 | 코드로 그림, 동물 부품 3개(투명 PNG), 책 주소 QR(다시 읽어 확인), 판매용 A4 판(`--a4`) |
| 테스트 | `test_critters` 12개, `test_make_cover` 18개 |
| 바꾸지 않은 것 | 앱 저장소, 이미 올린 `cover.png` |
| 사람이 할 일 | 위키독스 책 주소를 받으면 7절 명령으로 `cover-v2.png` → 책 설정에서 표지 올리기 → push → 위키독스 동기화 → 전자책 확인 |

책을 쓰는 일도 앱 운영과 같은 원칙으로 했습니다. 규칙은 도구로 만들고, 셈은 코드가 하고, 바깥에 쓰는 일은 사람이 합니다.

## 직접 해 보기

```powershell
cd D:\math20261127_wikidocs
pip install pillow qrcode zxing-cpp
python -m unittest tests.test_critters tests.test_make_cover -v
python tools/critters.py --sheet 작게보기.png
python tools/check_publish.py
```

- `tools/critters.py` 의 `bezier` 에서 `b` 의 계수 `3` 을 `2` 로 바꾸고 테스트를 돌려 보세요. 어느 테스트가 실패하는지, 왜 그 테스트인지 설명해 보세요. 확인한 뒤에는 원래대로 되돌립니다.
- `PLACES` 에서 곰의 아래 y 를 `1008` 에서 `900` 으로 올리고 `make_cover.py --critters` 를 돌려 보세요. 어떤 글자를 가린다고 멈추나요?
- 아무 쪽 파일 본문에 가로 구분선 한 줄을 넣고 `check_ebook.py` 를 돌려 보세요. 무엇이 나오는지 보고 지웁니다.
