EBSi 에서 내려받은 모의고사 PDF 는 이름이 `mathA_mun_ER8UB6CG.pdf` 처럼 되어 있습니다. 이름만 봐서는 몇 년 몇 월, 몇 학년 시험인지 알 수 없습니다. 100개가 넘는 파일을 하나씩 열어 이름을 바꾸다 보면 실수가 생기고, 문제지와 해설지 짝이 어긋나면 뒤의 모든 단계가 틀립니다. 그래서 첫 단계는 **PDF 안의 글자를 읽어 이름을 자동으로 바꾸는 도구**입니다.

## 이 장에서 배울 것

- EBSi 에서 받은 PDF 이름(`mathA_mun_….pdf`)으로는 회차를 알 수 없는 문제
- 문제지 첫 쪽 글자로 연도·월·학년을 읽어 이름 바꾸기
- 학력평가·모의평가·수능의 연도 규칙 차이
- 제목이 없는 해설지의 짝 맞추기(TF-IDF 코사인 유사도)
- 원본은 건드리지 않고 복사하고, 판정 근거를 보고서로 남기기

## 다룰 소스코드

앱 저장소(`math20261127`) 기준 경로입니다.

- `scripts/rename_ebsi_pdfs.py` 의 `parse`, `target_name`, `tfidf`, `cosine`, `match_solutions`, `selftest`

## 1. 내려받기와 이름 규칙

### 1-1. 무엇을 받나

EBSi 기출문제 메뉴에서 학년·연도·월을 골라 **수학 문제지**와 **정답 및 해설**을 함께 내려받습니다. 필자는 다음 범위를 받았습니다.

| 학년 | 시험 | 범위 | 회차 |
|---|---|---|---:|
| 고1 | 전국연합학력평가 3·6·9·11월(2024~2026 은 3·6·9·10월) | 2020~2026 | 28 |
| 고2 | 전국연합학력평가 3·6·9·11월(2024~2026 은 3·6·9·10월) | 2020~2026 | 28 |
| 고3 | 학력평가 3·4·7·10월(2024~2026 은 4월 대신 5월), 평가원 모의평가 6·9월, 수능 11월 | 2021~2026 | 42 |

> EBSi·교육청·평가원 자료는 이용 조건이 따로 있습니다. 내려받은 PDF 와 거기서 만든 문항은 **GitHub 에 올리지 않고**(`data/` 는 `.gitignore`), 학생 공개는 조건을 확인한 뒤에 합니다(14장 첫 쪽).

### 1-2. 바꿀 이름

```
2026_09_hs2_problem.pdf        2026년 9월 고2 문제지
2026_09_hs2_solution.pdf       같은 시험 정답 및 해설
2025_11_hs3_problem_odd.pdf    2025년 11월 수능 홀수형 문제지 (짝수형은 _even)
```

규칙은 `연도_월_hs학년_종류.pdf` 입니다. 이렇게 정하면 탐색기에서 이름순으로 정렬만 해도 시험 순서대로 늘어서고, 문제지와 해설지가 나란히 붙습니다. 뒤 단계의 회차 이름 `2026_09_hs2` 도 여기서 정해집니다. DB 의 `source_ref`(예: `2026_09_hs2_q07`)와 Storage 그림 폴더(`ebsi/h2/2026_09_hs2/`)가 모두 이 이름을 씁니다.

### 1-3. 연도는 '시행한 해'

여기서 함정이 하나 있습니다. 제목에 적힌 **학년도**와 시험을 **시행한 해**가 다를 수 있습니다.

| 시험 | 제목 예 | 시행 | 파일 이름 |
|---|---|---|---|
| 학력평가 | 2026학년도 9월 고2 전국연합학력평가 | 2026년 9월 | `2026_09_hs2` |
| 평가원 모의평가 | 2026학년도 대학수학능력시험 9월 모의평가 | 2025년 9월 | `2025_09_hs3` |
| 수능 | 2026학년도 대학수학능력시험 | 2025년 11월 | `2025_11_hs3` |
| 수능(예외) | 2021학년도 대학수학능력시험 | 2020년 12월 | `2020_12_hs3` |

모의평가와 수능은 "다음 해 입시용"이라 학년도에서 1을 뺍니다. 2021학년도 수능은 코로나19 때문에 12월에 치렀으므로 따로 처리합니다. 이 규칙을 지켜야 같은 해에 치른 학력평가와 모의평가가 섞이지 않습니다.

## 2. 제목 읽기: `parse`

PDF 첫 세 쪽의 글자를 읽고, 정규식으로 시험 종류·연도·월·학년을 찾습니다.

```python
# scripts/rename_ebsi_pdfs.py (발췌)
RE_HAKPYEONG = re.compile(r"(\d{4})\s*학년도\s*(\d{1,2})\s*월\s*(?:고\s*[123]\s*)?전국\s*연합\s*학력\s*평가")
RE_MOPYEONG = re.compile(r"(\d{4})\s*학년도\s*대학\s*수학\s*능력\s*시험\s*(\d{1,2})\s*월\s*모의\s*평가")
RE_SUNEUNG = re.compile(r"(\d{4})\s*학년도\s*대학\s*수학\s*능력\s*시험(?!\s*대비)(?!\s*\d)")
RE_GRADE = re.compile(r"고\s*([123])\s*(?:전국|\s)")
RE_SOLUTION = re.compile(r"정\s*답\s*(?:및|과)\s*(?:해\s*설|풀\s*이)")
RE_FORM = re.compile(r"(홀수|짝수)\s*형")
```

- **글자 사이마다 `\s*`** — PDF 에서 뽑은 글자는 "전 국 연 합"처럼 띄어쓰기가 제멋대로 들어갑니다. 그래서 낱말마다 공백이 있어도 없어도 맞도록 했습니다.
- **`(?!\s*대비)`** — "2026학년도 대학수학능력시험 **대비** 3월 학력평가" 같은 제목을 수능으로 잘못 읽지 않게 막습니다.
- **학년** — 학력평가만 제목에서 `고1`·`고2`·`고3` 을 찾습니다. 모의평가·수능은 언제나 고3 입니다.

연도 규칙은 1-3 의 표를 그대로 코드로 옮겼습니다.

```python
# scripts/rename_ebsi_pdfs.py 의 parse (발췌)
    for etype, rx in (("학평", RE_BAEBI), ("학평", RE_HAKPYEONG), ("모평", RE_MOPYEONG)):
        m = rx.search(text)
        if m:
            info.etype, info.year, info.month = etype, int(m.group(1)), int(m.group(2))
            if etype == "모평":
                info.year -= 1
            break
    else:
        m = RE_SUNEUNG.search(text)
        if m:
            y = int(m.group(1))
            info.etype = "수능"
            info.year, info.month = (2020, 12) if y == 2021 else (y - 1, 11)
```

`for … else` 는 "for 를 `break` 없이 끝까지 돌았을 때만 `else` 를 실행"하는 파이썬 문법입니다. 학력평가·모의평가 제목을 못 찾았을 때만 수능을 찾습니다.

### 2-1. 문제지인가 해설지인가

종류는 몇 가지 단서를 차례로 봅니다.

```python
# scripts/rename_ebsi_pdfs.py 의 parse (발췌)
    if RE_SOLUTION.search(text):
        info.kind = "solution"
    elif "출제의도" in text:  # 제목이 없는 해설 PDF 도 문항마다 [출제의도] 가 있음
        info.kind, info.note = "solution", "제목은 없지만 [출제의도] 가 있어 해설로 판정"
    elif RE_PROBLEM.search(text_for_kind[:300]):
        info.kind = "problem"
    elif "_hsj_" in name or "해설" in name:
        info.kind, info.note = "solution", "제목에서 종류를 못 찾아 파일 이름으로 판정"
    elif "_mun_" in name or "문제" in name:
        info.kind, info.note = "problem", "제목에서 종류를 못 찾아 파일 이름으로 판정"
```

- 1순위는 "정답 및 해설" 제목이고, 2순위는 해설에만 있는 `[출제의도]` 입니다.
- 마지막 수단으로 원래 파일 이름을 봅니다. EBSi 파일 이름의 `mun` 은 문제, `hsj` 는 해설로 보입니다. 이름으로 정했을 때는 그 사실을 `note` 에 남깁니다.
- 고3 문제지 43개 가운데 38개는 첫 쪽 앞부분에서 "문제지"라는 글자를 찾지 못해 이 마지막 단계로 판정됐습니다. 시험 이름·연도·학년은 제목에서 읽었으니 종류만 파일 이름에 기댄 것입니다. 보고서에 그 이유가 그대로 적혀 있어 나중에 확인할 수 있습니다.

### 2-2. 글자 순서가 뒤섞인 PDF

고3 해설 PDF 가운데 2개(2021·2023 수능)는 연도 숫자가 제목 끝으로 밀려 추출됐습니다("학년도 대학수학능력시험 2022 수학영역"). 이런 경우는 `RE_SCRAMBLED` 로 한 번 더 찾고, 보고서에 "연도 글자 순서가 뒤섞여 있어 보정해서 읽음"이라고 남깁니다. PDF 에서 글자를 뽑으면 **화면에 보이는 순서와 저장된 순서가 다를 수 있다**는 점은 14-2 문항 나누기에서도 다시 나옵니다.

## 3. 제목 없는 해설지의 짝 찾기

학력평가 해설 PDF 가운데 일부는 첫 쪽에 시험 제목이 **아예 없습니다**. 문항 해설만 바로 시작합니다. 필자 자료에서는 고1 8개, 고2 10개, 고3 11개가 그랬습니다. 고1·고2 는 대부분 3월·11월 시험이었습니다.

이럴 때는 해설 본문의 낱말이 **어느 문제지와 가장 많이 겹치는지**를 봅니다. 해설에는 문제의 조건("함수 f(x)", "삼각형 ABC", "등차수열")이 되풀이되기 때문입니다.

### 3-1. TF-IDF 와 코사인 유사도

```python
# scripts/rename_ebsi_pdfs.py (발췌)
RE_WORD = re.compile(r"[가-힣]{2,}")

def tokens(path: Path) -> Counter:
    return Counter(RE_WORD.findall(" ".join(read_pages(path))))

def tfidf(docs: dict[str, Counter]) -> dict[str, dict[str, float]]:
    n = len(docs)
    df = Counter(w for c in docs.values() for w in c)
    out = {}
    for k, c in docs.items():
        v = {w: (1 + math.log(t)) * (math.log((n + 1) / (df[w] + 1)) + 1) for w, t in c.items()}
        norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
        out[k] = {w: x / norm for w, x in v.items()}
    return out

def cosine(a: dict[str, float], b: dict[str, float]) -> float:
    if len(a) > len(b):
        a, b = b, a
    return sum(x * b.get(w, 0.0) for w, x in a.items())
```

- **낱말** — 한글 두 글자 이상만 셉니다. 수식은 14-3 에서 보듯 깨진 글자라 쓰지 않습니다.
- **TF(얼마나 자주)** — `1 + log(t)`. 한 문서에서 10번 나온 낱말이 1번 나온 낱말보다 중요하지만 10배까지는 아니라고 봅니다.
- **IDF(얼마나 드문가)** — `log((n+1)/(df+1)) + 1`. "구하시오", "함수"처럼 모든 시험지에 나오는 낱말은 가볍게, "주머니", "정사면체"처럼 몇 시험지에만 나오는 낱말은 무겁게 칩니다. 짝을 가려 주는 것은 드문 낱말입니다.
- **정규화 + 코사인** — 각 문서를 길이 1인 벡터로 만든 뒤 내적하면 코사인 유사도가 됩니다. 해설이 문제지보다 길어도 공정하게 비교됩니다.

외부 라이브러리 없이 표준 라이브러리만으로 30줄 안에 끝납니다. 같은 일을 scikit-learn 의 `TfidfVectorizer` 로도 할 수 있지만, 이 정도 규모에서는 무엇을 계산하는지 다 보이는 편이 낫다고 판단했습니다.

### 3-2. 일대일로 짝 맺기: `match_solutions`

```python
# scripts/rename_ebsi_pdfs.py 의 match_solutions (발췌)
    pairs = sorted(((v, s, p) for s in unknown for p in problems
                    for v in [sims[(str(s.path), str(p.path))]]), key=lambda x: -x[0])
    used_s, used_p = set(), set()
    for v, s, p in pairs:
        if id(s) in used_s or id(p) in used_p or v < MIN_SIM:
            continue
        r = ranked[str(s.path)]
        second = r[1] if len(r) > 1 else 0.0
        ratio = v / second if second > 0 else 99.0
        s.kind, s.year, s.month, s.grade, s.etype = "solution", p.year, p.month, p.grade, p.etype
        s.how = "본문 유사도 추정"
        s.conf = "높음" if ratio >= CONF_RATIO else "낮음"
```

- **후보를 좁힌다** — 비교 대상은 "제목으로 시험을 알아냈지만 아직 해설 짝이 없는 문제지"뿐입니다. 후보가 적을수록 틀릴 일이 줄어듭니다.
- **욕심쟁이 일대일 배정** — 모든 (해설, 문제지) 쌍을 유사도가 높은 순으로 줄 세우고, 이미 짝이 생긴 쪽은 건너뜁니다. 문제지 하나에 해설 두 개가 붙는 일이 없습니다.
- **확신도** — 1등 유사도가 2등의 `CONF_RATIO = 1.25` 배 이상이면 "높음", 아니면 "낮음"입니다. 유사도 값 자체(0.25~0.45)보다 **1등과 2등의 차이**가 판정을 믿을 근거가 됩니다.
- `MIN_SIM = 0.10` 보다 낮으면 짝을 정하지 않고 `_unresolved` 로 보냅니다. 모르면 추측하지 않는다는 원칙입니다.

### 3-3. 추정이 믿을 만한지 시험하기: `selftest`

추정 방법을 쓰기 전에 **답을 아는 문제로 먼저 시험**했습니다. 제목으로 이미 시험을 아는 해설에서 제목을 가린 셈 치고, 본문 유사도만으로 모든 문제지 가운데 짝을 맞히게 합니다.

```python
# scripts/rename_ebsi_pdfs.py 의 selftest (발췌)
    for s in sols:
        best = sorted(probs, key=lambda p: -sims[(str(s.path), str(p.path))])
        v = [sims[(str(s.path), str(p.path))] for p in best]
        good = best[0].exam == s.exam
        ok += good
        if v[0] / (v[1] or 1e-9) >= CONF_RATIO:
            high += 1
            high_ok += good
```

필자 자료로 실행한 결과입니다.

```
PS> python scripts\rename_ebsi_pdfs.py --src data\ebsi\h1 --selftest
PDF 56개 | 내용이 같은 중복 0개 제외 | 검사 대상 56개
[자체시험] 해설 20개를 모든 문제지(28개) 중에서 맞히기: 1등이 정답 19개 (95%)
           확신 '높음'으로 판정된 11개 중 정답 11개

PS> python scripts\rename_ebsi_pdfs.py --src data\ebsi\h3 --selftest
PDF 86개 | 내용이 같은 중복 0개 제외 | 검사 대상 86개
[자체시험] 해설 32개를 모든 문제지(42개) 중에서 맞히기: 1등이 정답 30개 (94%)
           확신 '높음'으로 판정된 18개 중 정답 18개
```

읽는 법은 이렇습니다.

> 이 숫자는 pypdf 6.16.2 로 낸 것입니다. 1권 실습 압축파일 12-15 판을 그때 최신인 pypdf 7.4.0 으로 시험하니 글자를 뽑는 결과가 조금 달라져 고1 은 `1등이 정답 19개 (95%)`·`높음 10개 중 10개`, 고3 은 `1등이 정답 28개 (88%)`·`높음 16개 중 16개` 가 나왔습니다. "높음"이 모두 맞는다는 결론은 같습니다. 책과 같은 숫자를 보려면 `pip install pypdf==6.16.2` 로 설치하세요.

- 28~42개 **전체** 문제지 가운데서 골라도 1등이 94~95% 맞습니다. 실제 실행에서는 "짝 없는 문제지"만 후보로 두므로 더 쉽습니다.
- 확신 "높음"은 29개 중 29개가 맞았습니다. 반대로 틀린 3개는 모두 "낮음"이었습니다. 그래서 **"낮음"만 사람이 눈으로 확인**하면 됩니다.

실제 정리에서 "낮음"으로 나온 해설은 고1 1개(2021년 11월), 고3 5개였습니다. 이런 파일은 PDF 를 열어 해설 1번이 짝 문제지 1번과 같은 문제를 푸는지 확인합니다. 뒤 단계도 한 번 더 확인해 줍니다. 짝이 틀렸다면 14-4 에서 2,940문항 모두를 원본 해설 화면과 대조할 때 한 회차 30문항이 줄줄이 어긋났을 것입니다. 필자 자료에서는 그런 회차가 없었습니다.

## 4. 복사와 보고서

```python
# scripts/rename_ebsi_pdfs.py 의 main (발췌)
    infos, seen, dups = [], {}, []
    for p in pdfs:
        i = parse(p, a.default_grade)
        if i.sha in seen:
            dups.append((p, seen[i.sha]))
            continue
        seen[i.sha] = p
        infos.append(i)
```

- **내용이 같은 파일 빼기** — 같은 PDF 를 두 번 받으면 `mathA_mun_CBIBE42A (1).pdf` 같은 파일이 생깁니다. 이름이 아니라 **파일 내용의 SHA-256** 으로 같은지 봅니다. 고3 에서 5개가 이렇게 빠졌습니다.
- **원본은 그대로** — 이름을 바꾸지 않고 `--out` 폴더에 **복사**합니다(`shutil.copy2`). 잘못 돼도 원본에서 다시 하면 됩니다.
- **못 알아낸 파일** — `--out/_unresolved/` 에 원래 이름으로 복사합니다. 보고서의 `새이름` 칸을 직접 채운 CSV(열: `원본,새이름`)를 `--map` 으로 주면 그대로 적용합니다.
- **보고서** — `rename_report.csv` 에 파일마다 판정 방법과 확신도, 근거를 남깁니다.

`target_name` 은 1-2 의 규칙을 그대로 만듭니다.

```python
def target_name(i: Info) -> str:
    g = i.grade or "X"
    base = f"{i.year}_{i.month:02d}_hs{g}_{i.kind}"
    if i.kind == "problem" and i.form:
        base += f"_{i.form}"
    return base + ".pdf"
```

학년을 모르면 `hsX` 가 됩니다. 이름에 X 가 보이면 `--default-grade` 를 주거나 `--map` 으로 고치라는 신호입니다.

## 5. 실제로 정리한 결과

| 학년 | 원본 PDF | 제목으로 판정 | 본문 유사도 추정(확신 낮음) | 중복 제외 | 정리 뒤 |
|---|---:|---:|---:|---:|---:|
| 고1 | 56 | 48 | 8 (1) | 0 | 56 |
| 고2 | 56 | 46 | 10 (0) | 0 | 56 |
| 고3 | 89 | 73 | 11 (5) | 5 | 84 → 손질 뒤 86 |

고3 은 도구가 정한 84개(문제지 43, 해설 41)에서 사람이 세 군데를 손봤습니다.

- **짝수형 빼기** — 수능은 홀수형 문제지(`_problem_odd.pdf`)만 씁니다. 14-2 의 문항 나누기가 홀수형만 읽도록 되어 있습니다(`10_ebsi_chunk.py` 의 `problem_pdfs`). 2021년 짝수형 1개는 대조용으로만 보고 폴더에서 뺐습니다.
- **빠진 해설 채우기** — 2022년 3월 고3 해설지는 이름 정리를 돌린 묶음에 없었습니다. 이런 빈자리는 보고서의 "문제지만 있고 해설이 없는 시험" 목록에 나오므로, 따로 받아 정해진 이름으로 넣었습니다.
- **옛 판 해설 함께 두기** — 2021·2023 수능 해설 PDF 는 글자를 뽑으면 깨져서 쓸 수 없었습니다(2-2 의 글자 순서 문제도 이 파일들입니다). 같은 해설의 옛 판을 구해 `2021_11_hs3_solution_.pdf` 처럼 이름 끝에 `_` 를 붙여 함께 두고, 14-4 에서 화면을 보며 손으로 옮겼습니다.

그래서 고3 폴더는 문제지 42개와 해설지 44개, 모두 86개가 되었습니다.

숫자보다 중요한 것은 **모든 판정에 근거가 남는다**는 점입니다. 나중에 "이 해설이 왜 이 시험이지?"라는 의문이 생기면 보고서 한 줄로 답할 수 있습니다.

## 핵심 설명

- **사람이 읽는 단서를 기계가 읽게 한다.** 사람은 PDF 첫 쪽 제목을 보고 시험을 압니다. 도구도 같은 제목을 읽습니다. 다만 PDF 에서 뽑은 글자는 띄어쓰기·순서가 흐트러지므로 정규식을 너그럽게 씁니다.
- **규칙은 표로 먼저 정하고 코드로 옮긴다.** 학년도와 시행 연도의 차이는 코드보다 표(1-3)로 먼저 정리해야 틀리지 않습니다.
- **추정은 시험해 보고, 확신도를 함께 남긴다.** TF-IDF 짝 추정을 쓰기 전에 `--selftest` 로 정확도를 쟀습니다. "높음"은 믿고, "낮음"만 사람이 봅니다. 사람의 확인을 꼭 필요한 곳에만 쓰는 방법입니다.
- **원본은 건드리지 않는다.** 복사하고, 보고서를 남기고, 미리보기(`--dry-run`)를 먼저 합니다. 이 장 전체에서 되풀이되는 습관입니다.

## 직접 해 보기

EBSi 에서 몇 개 시험의 문제지·해설지를 받아 아무 폴더(예: `D:\ebsi_raw`)에 넣고 따라 합니다. 아래 출력은 필자가 PDF 7개의 이름을 일부러 `x_….pdf` 로 바꾸고, 하나를 `dup (1).pdf` 로 한 번 더 복사해 둔 연습 폴더에서 실행한 결과입니다. 2025년 11월 수능 해설지는 일부러 빼 두었습니다.

```powershell
cd D:\math2026113-_pdf\math20261127
pip install pypdf==6.16.2   # 이 쪽의 출력을 만든 판 (3-3 의 안내)
python scripts\rename_ebsi_pdfs.py --src D:\ebsi_raw --dry-run
```

```
PDF 8개 | 내용이 같은 중복 1개 제외 | 검사 대상 7개
이름 확정 7개 (문제지 4, 해설 3) | 못 알아냄 0개
  - 본문 유사도로 추정한 해설 1개 (확신 낮음 0개) -> 보고서 확인
  - 문제지만 있고 해설이 없는 시험: 2025_11_hs3
  - 시험 4회, 시행 연도 2024~2026
  = 중복 제외: x_0443c297.pdf (= dup (1).pdf)
[미리보기] 복사하지 않았습니다. 예시:
  dup (1).pdf  ->  2026_09_hs2_problem.pdf  (제목)
  x_039569e7.pdf  ->  2026_09_hs2_solution.pdf  (제목)
  x_076f9a54.pdf  ->  2025_10_hs3_solution.pdf  (제목)
  x_1da9e3e3.pdf  ->  2025_11_hs3_problem_odd.pdf  (제목)
  x_4f393dfd.pdf  ->  2024_03_hs1_solution.pdf  (본문 유사도 추정)
  x_8d2e0b8d.pdf  ->  2025_10_hs3_problem.pdf  (제목)
  x_8f7f7024.pdf  ->  2024_03_hs1_problem.pdf  (제목)
```

- 7개 모두 맞게 판정했습니다. 2024년 3월 고1 해설지는 제목이 없어 본문 유사도로 짝을 찾았습니다.
- 빼 둔 수능 해설지는 "문제지만 있고 해설이 없는 시험"으로 알려 줍니다. 받다가 빠뜨린 파일을 여기서 찾을 수 있습니다.

미리보기가 맞으면 `--dry-run` 대신 `--out` 을 주어 실제로 복사합니다.

```powershell
python scripts\rename_ebsi_pdfs.py --src D:\ebsi_raw --out D:\ebsi_named
```

```
[완료] D:\ebsi_named 에 복사했습니다. 보고서: D:\ebsi_named\rename_report.csv
```

`rename_report.csv` 를 열면 이렇게 나옵니다.

```
원본,새이름,종류,시험,판정방법,확신,비고
dup (1).pdf,2026_09_hs2_problem.pdf,problem,2026-09 학평 고2,제목,높음,
x_039569e7.pdf,2026_09_hs2_solution.pdf,solution,2026-09 학평 고2,제목,높음,
x_076f9a54.pdf,2025_10_hs3_solution.pdf,solution,2025-10 학평 고3,제목,높음,
x_1da9e3e3.pdf,2025_11_hs3_problem_odd.pdf,problem,2025-11 수능 고3,제목,높음,
x_4f393dfd.pdf,2024_03_hs1_solution.pdf,solution,2024-03 학평 고1,본문 유사도 추정,높음,유사도 0.37 (2등의 2.7배) -> x_8f7f7024.pdf
x_8d2e0b8d.pdf,2025_10_hs3_problem.pdf,problem,2025-10 학평 고3,제목,높음,
x_8f7f7024.pdf,2024_03_hs1_problem.pdf,problem,2024-03 학평 고1,제목,높음,
x_0443c297.pdf,,,,중복 제외,,dup (1).pdf 과 내용 동일
```

**해 볼 것**

1. 보고서에서 `확신` 이 "낮음"인 줄을 찾아 PDF 를 열고, 해설 1번이 짝 문제지 1번과 같은지 확인해 보세요.
2. 정리한 파일을 학년별 폴더 `data\ebsi\h1`, `h2`, `h3` 에 옮기면 14-2 를 시작할 준비가 끝납니다.
3. (더 해 보기) `--selftest` 로 내 자료에서 짝 추정 정확도를 재어 보세요. 시험지가 적으면(3개 미만) 시험할 수 없다고 나옵니다.
