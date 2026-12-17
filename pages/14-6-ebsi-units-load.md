14-5 까지 문항마다 본문·보기(14-2·14-3), 정답·해설(14-4), 그림(14-5)이 생겼습니다. 하지만 앱이 문항을 고르려면 두 가지가 더 있어야 합니다. **어느 단원인가**와 **얼마나 어려운가**입니다. 이 쪽에서는 그 둘을 붙이고, 모든 것을 합쳐 DB 에 넣을 **적재 파일**을 만듭니다. 마지막으로 AI Hub 문항과 합쳐 단원별로 문항이 몇 개인지 표로 봅니다.

| 단계 | 스크립트 | 결과 |
|---|---|---|
| 단원 태깅 | `16_ebsi_units.py show` → `tag` | `data/ebsi/review/unit_tags.jsonl` |
| 단원 × 난이도 표 | `16_ebsi_units.py build` | `data/ebsi/coverage_ebsi_h1.csv` 등 |
| 적재 파일 | `17_ebsi_build_load.py --grade N` | `data/ebsi/load/ebsi_hN.jsonl` |
| DB 준비(한 번) | `db/005_ebsi_search.sql`, `db/006_ebsi_embedding.sql` | EBSi 전용 열·검색 함수 |
| 적재 | `06_load_supabase.py` | `questions` 표 |
| 합친 표 | `20_coverage_all.py` | `data/coverage_all.csv` |

## 이 장에서 배울 것

- 배점으로 난이도 정하기(2점 하, 3점 중, 4점 상)
- 단원 태깅 도우미: 키워드 추천은 참고만 하고 본문을 읽어 정하기
- 문항 등급(A·B·C)과 단원 × 난이도 집계
- 적재용 JSONL 만들기와 EBSi 전용 열(검색용 평문·그림 목록·임베딩)
- 적재 전 `--dry-run`, 적재 후 SQL 로 개수 확인
- AI Hub 와 합친 단원별 문항 수 표

## 다룰 소스코드

앱 저장소(`math20261127`) 기준 경로입니다.

- `scripts/16_ebsi_units.py` 의 `suggest`, `cmd_tag`, `cmd_status`, `tier`, `cmd_build`
- `scripts/17_ebsi_build_load.py` 의 `units16`, `plain`, `intent_of`, `embed`, `main`
- `db/005_ebsi_search.sql`, `db/006_ebsi_embedding.sql`
- `scripts/06_load_supabase.py` 의 `EXTRA_COLS`
- `scripts/20_coverage_all.py`

## 1. 난이도 = 배점

EBSi 모의고사에는 난이도 표시가 없습니다. 대신 문항마다 **배점**(2점·3점·4점)이 있습니다. 출제자는 쉬운 문항에 2점, 어려운 문항에 4점을 줍니다. 이 앱은 배점을 그대로 난이도로 씁니다.

```python
# scripts/16_ebsi_units.py
LEVEL = {2: "low", 3: "mid", 4: "high"}
```

배점은 14-3 에서 본문 끝의 `[4점]` 을 읽어 `points` 로 남겨 두었습니다. 학년별로 세면 이렇습니다.

| 학년 | 2점(하) | 3점(중) | 4점(상) | 합 |
|---|---|---|---|---|
| 고1 | 84 | 392 | 364 | 840 |
| 고2 | 84 | 392 | 364 | 840 |
| 고3 | 126 | 588 | 546 | 1,260 |

한 회차 30문항이 2점 3개·3점 14개·4점 13개로 모든 회차가 같습니다. 그래서 '하' 문항이 적습니다. AI Hub 문항은 라벨에 난이도가 따로 있었지만(05장), EBSi 는 추정값입니다. 그래서 적재 행에 `"difficulty_source": "배점 추정"` 을 함께 남깁니다. 나중에 학생 정답률로 난이도를 다시 매길 때 어느 값이 추정이었는지 알 수 있습니다.

## 2. 단원 태깅: 읽고 정한다

단원은 배점처럼 PDF 에 적혀 있지 않습니다. 사람(이 프로젝트에서는 Claude)이 문항을 **읽고** 정합니다. 16번은 그 일을 돕는 도구입니다.

### 2-1. 보기: `show`

```powershell
python scripts\16_ebsi_units.py show 2024_03 13 14
```

```text
## 13번 (3점) 그림 추천:M25,U06  [태깅됨 M25/high]
[그림 1]과 같이 한 모서리의 길이가 $4$인 정육면체가 있다. … 사면체를 잘라 내어 [그림 2]와 같은 입체 …
  보기: $\frac{179}{3}$ | $\frac{182}{3}$ | $\frac{185}{3}$ | $\frac{188}{3}$ | $\frac{191}{3}$
## 14번 (4점) 그림 추천:-  [태깅됨 M31/high]
다음은 과수원 $A$의 사과 $6$개와 과수원 $B$의 사과 $6$개의 당도를 … 두 학생의 대화이다. …
```

회차 이름에 학년이 없으면 고1(`_hs1`)로 봅니다. 한 줄에 배점, 그림·상자 여부, **키워드 추천 단원**, 이미 태깅한 값이 나옵니다. 추천은 이렇게 만듭니다.

```python
# scripts/16_ebsi_units.py
def suggest(text, us):
    t = plain(text)
    sc = []
    for uid, name, kws in us:
        hit = sum(t.count(k) for k in kws if len(k) >= 2) + 2 * t.count(name)
        if hit:
            sc.append((hit, uid))
    sc.sort(reverse=True)
    return [u for _, u in sc[:3]]
```

`configs/curriculum_units.yaml` 의 단원마다 키워드가 본문에 몇 번 나오는지 셉니다. 단원 이름이 그대로 나오면 2점을 더 줍니다. 위 3개를 추천합니다.

추천은 **참고만** 합니다. 위의 14번은 평균과 분산을 묻는 문제인데 추천이 없습니다("평균"·"분산" 이 키워드에 없는 말투로 쓰였기 때문입니다). 반대로 틀린 추천도 있습니다.

```text
## 25번 (3점) 추천:M35  [태깅됨 U38/high]
$1$학년 학생 $1$명, $2$학년 학생 $3$명, $3$학년 학생 $4$명이 있다. 이 $8$명의 학생 중 임의로 $5$명의 학생을 선택할 때, … 확률은?
```

2025년 9월 고3 25번입니다. 키워드는 "확률" 을 보고 중학교 단원 M35(확률)를 추천했습니다. 하지만 이 문항은 고3 확률과 통계의 U38(확률의 뜻과 활용)입니다. 같은 낱말이 여러 학년에 나오기 때문입니다. 그래서 단원은 **회차의 출제 범위**를 먼저 보고 정합니다.

| 학년·시기 | 출제 범위 | 쓴 단원 |
|---|---|---|
| 고1 3월 | 중학교 전 범위 | M 단원 |
| 고1 6월 이후 | 공통수학 | U01~U20 |
| 고2 3월 | 고1 범위 | U01~U20 |
| 고2 6·9·10·11월 | 수학I·II | U21~U35 |
| 고3 1~22번 | 공통(수학I·II) | U21~U36 |
| 고3 23~30번 | 선택: 확률과 통계 | U20(순열·조합), U37~U42 |

### 2-2. 기록: `tag`

```powershell
python scripts\16_ebsi_units.py tag 2025_10 1=U01 2=U15 3=U14/mid 4=U16+U15 --note "4: 평행 조건"
```

`번호=단원[/확신도][+보조단원…]` 형식입니다. 확신도는 `high`(기본)·`mid`·`low` 셋입니다. 두 단원에 걸친 문항은 `+` 로 보조 단원을 붙입니다.

```python
# scripts/16_ebsi_units.py 의 cmd_tag (발췌)
        m = re.fullmatch(r"(\d+)=([UM]\d\d)(?:/(high|mid|low))?((?:\+[UM]\d\d)*)", spec)
        if not m:
            sys.exit(f"형식 오류: {spec}  (예: 7=U05, 8=U06/mid, 9=U07+U05)")
        ...
        bad = [u for u in [uid] + re.findall(r"[UM]\d\d", subs) if u not in ids]
        if bad:
            sys.exit(f"없는 단원: {bad}")
        ...
    with open(TAGS, "a", encoding="utf-8") as f:
```

세 가지를 지킵니다. 형식이 틀리면 멈추고, 단원표에 없는 단원이면 멈추고, 파일에는 **덧붙이기만**(`"a"`) 합니다. 같은 문항을 다시 태깅하면 마지막 줄이 이깁니다(`latest_tags`). 14-4 의 해설 수정 기록과 같은 방식입니다.

실제 기록 한 줄입니다.

```json
{"exam": "2020_03_hs1", "number": 8, "unit_id": "M07", "unit_name": "근호를 포함한 식의 계산", "confidence": "high", "sub_units": ["M15"], "note": "3월=중학교 범위", "date": "2026-12-01", "by": "claude"}
```

### 2-3. 진행 확인: `status`

```text
전체 2940/2940  확신도 {'high': 2492, 'mid': 437, 'low': 11}
```

2,940문항을 모두 태깅했고(기록 2,941줄, 한 문항은 다시 태깅), 확신도 `low` 는 고1 11문항입니다. `build` 가 이 11문항을 `data/ebsi/review/unit_tags_low.csv` 로 따로 뽑아 줍니다. 선생님이 확인할 목록입니다. 보조 단원이 붙은 문항은 고1 256, 고2 62, 고3 147개입니다.

## 3. 문항 등급: A·B·C

단원과 별개로, 문항이 **글자만으로 완전한지**에 따라 등급을 매깁니다.

```python
# scripts/16_ebsi_units.py
def tier(q, f, issue=None):
    if q.get("needs_review"):
        return "C"
    if f.get("has_figure") or f.get("boxes") or issue:
        return "B"
    return "A"
```

| 등급 | 뜻 | 화면 | 고1 | 고2 | 고3 |
|---|---|---|---|---|---|
| A | 글자로 완비 | 글자만 | 540 | 578 | 773 |
| B | 그림 또는 선 상자(조건·표·조립제법), 또는 본문이 깨져 아직 못 고침 | 그림, 그림이 없으면 원본 문항 이미지(14-5) | 298 | 262 | 487 |
| C | 14-3 의 자동 검토 경고가 남음 | 보이지 않음(14장 첫 쪽 `_visible`) | 2 | 0 | 0 |

선 상자 문항을 B 로 둔 것은 사용자 결정(2026-12-01)입니다. 상자 안 조건은 글자로도 옮겼지만, 상자 모양이 조건의 범위를 알려 주기 때문에 원본 이미지를 함께 보여 줍니다. `issue` 는 `data/ebsi/review/stem_issues.jsonl` 에 '열림'으로 남은 본문 문제(행렬·조립제법이 깨진 경우 등)입니다. 고치기 전까지는 이미지로 보완합니다.

## 4. 단원 × 난이도 표: `build`

```powershell
python scripts\16_ebsi_units.py build
```

```text
문항 2940 (태깅 안 됨 0) | 등급 {'A': 1891, 'B': 1047, 'C': 2} | 확신도 low 11
```

태깅 안 된 문항이 있으면 멈춥니다(`--allow-missing` 으로 넘길 수 있음). 표는 AI Hub 의 `coverage_after.csv`(05장)와 **같은 열**로 씁니다. 그래야 20번이 둘을 그대로 더할 수 있습니다.

```python
# scripts/16_ebsi_units.py 의 cmd_build (발췌)
    def write_coverage(path, subset):
        cnt = defaultdict(Counter)
        for it in subset:
            if it["tier"] in ("A", "B") and it["difficulty"]:
                cnt[(it["unit_id"], it["difficulty"])][it["tier"]] += 1
        try:
            f = open(path, "w", encoding="utf-8-sig", newline="")
        except PermissionError:                            # Excel 등에서 열려 있으면 옆 파일로
            path = path.with_suffix(".new.csv")
            print(f"[알림] 원래 파일이 열려 있어 {path.name} 로 저장")
            f = open(path, "w", encoding="utf-8-sig", newline="")
        with f:
            w = csv.writer(f)
            w.writerow(["unit_id", "unit_name", "A_low", "A_mid", "A_high", "usable_low", "usable_mid", "usable_high"])
```

`A_*` 는 A 등급만, `usable_*` 는 A+B 입니다. C 는 세지 않습니다. 파일은 `utf-8-sig`(BOM 붙은 UTF-8)로 씁니다. Excel 에서 더블클릭으로 열어도 한글이 깨지지 않게 하려는 것입니다.

### 4-1. Excel 에서 열어 둔 표

Windows 에서는 Excel 이 연 파일에 다른 프로그램이 쓸 수 없습니다. 그래서 `PermissionError` 가 나면 옆에 `.new.csv` 로 저장하고 알립니다. 실제로 저장소에는 `coverage_ebsi_h1.new.csv`(12-02)와 `coverage_ebsi_h3.new.csv`(12-03 08:49)가 남아 있습니다.

h3 쪽을 비교해 보니 `coverage_ebsi_h3.csv` 는 4분 뒤(08:54)에 Excel 에서 저장된 파일이었고, **끝에 합계 줄**(`,,116,471,186,126,588,546`)이 붙어 있었습니다. 이 줄을 빼면 `.new.csv` 와 같았습니다. 사람이 Excel 에서 합계를 확인하고 저장한 것입니다. 20번은 `unit_id` 가 빈 줄을 건너뛰므로 결과에 영향은 없습니다. 하지만 이 파일을 직접 더하면 합계가 두 배가 됩니다. 이 책을 쓰며 숫자를 셀 때 실제로 그랬습니다. 집계 표는 **프로그램이 만든 그대로** 두고, 확인은 다른 이름으로 저장해서 하는 것이 안전합니다.

### 4-2. 다시 만들어 보기

2026-12-14 에 `build` 와 20번을 다시 돌려 저장본과 비교했습니다. 문항별 표(`ebsi_items_tagged.csv`)와 low 목록은 바이트까지 같았습니다. 단원표는 초등 단원 **E01~E48** 48줄이 새로 붙은 것만 달랐습니다. 단원표(`curriculum_units.yaml`)에 초등이 들어온 것(12-09, 07장)이 EBSi 표를 만든 뒤였기 때문입니다. 숫자는 모두 같아 저장본은 그대로 두었습니다.

## 5. 적재 파일: 17번

17번은 지금까지의 결과를 모두 모아 `questions` 표 한 행씩으로 만듭니다.

```text
data/ebsi/latex/<회차>.jsonl        본문·보기·배점·그림 이름표       (14-3)
data/ebsi/solutions/<회차>.jsonl    정답·해설·검토 표시              (14-4)
data/ebsi/figures/<회차>.jsonl      문항·그림 이미지 경로            (14-5)
data/ebsi/figures/<회차>_solution.jsonl  해설 그림                  (14-5)
data/ebsi/review/unit_tags.jsonl    단원                             (2절)
16번의 tier()                       등급                             (3절)
```

등급 규칙은 16번 것을 그대로 불러 씁니다. 같은 규칙을 두 곳에 쓰면 언젠가 어긋나기 때문입니다.

```python
# scripts/17_ebsi_build_load.py
def units16():
    spec = importlib.util.spec_from_file_location("u16", ROOT / "scripts/16_ebsi_units.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m
```

파일 이름이 숫자로 시작해 `import` 로는 부를 수 없어서, 파일 경로로 모듈을 읽습니다. 한 행을 만드는 규칙(`status='draft'`, `rights_status='unreviewed'`, `verified=true`, B 등급의 `show_item_image`)은 14장 첫 쪽에서 보았습니다. 여기서는 EBSi 에만 있는 열 세 가지를 봅니다.

### 5-1. 검색용 평문: `plain`

```python
# scripts/17_ebsi_build_load.py 의 plain (발췌)
    for _ in range(3):
        s = re.sub(r"\\frac\{([^{}]*)\}\{([^{}]*)\}", r"\1/\2", s)
        s = re.sub(r"\\sqrt\{([^{}]*)\}", r"√\1", s)
    ...
    rep = {r"\le": "≤", r"\ge": "≥", r"\ne": "≠", r"\times": "×", r"\div": "÷", r"\pi": "π", ...}
```

`\frac{1}{2}` 를 `1/2` 로, `\sqrt{3}` 을 `√3` 으로 바꾸고 나머지 LaTeX 기호를 걷어냅니다. 분수 안에 분수가 있을 수 있어 세 번 되풀이합니다. 결과는 `search_text` 열에 `[단원 이름] 본문 보기 그림 이름표` 순으로 들어갑니다. 예: `대푯값과 산포도 다음은 과수원 A 의 사과 6 개와 …`. 글자 조각 검색(5-3)이 이 열을 씁니다.

### 5-2. 출제의도: `intent_of`

```python
# scripts/17_ebsi_build_load.py
def intent_of(expl: str):
    m = re.search(r"\[출제의도\]\s*(.+?(?:하기|한다\.|구한다\.|해결한다\.|추론한다\.|계산한다\.|이해한다\.|푼다\.))", expl or "")
    return m.group(1).strip() if m else None
```

해설 첫머리의 `[출제의도] 대푯값과 산포도를 이해하여 평균과 분산을 구한다.` 에서 문장 하나를 뽑아 `intent` 열에 넣습니다. 이 쪽을 쓰며 세어 보니 고1·고2 는 840문항 모두 뽑혔지만 **고3 은 1,260문항 중 720문항**만 뽑혔습니다. 빠진 540문항은 평가원 18회차(6·9·11월)였습니다. 14-4 에서 보았듯 평가원 해설은 `3. 출제의도 : 삼각함수 사이의 관계를 … 구할 수 있는가?` 처럼 **괄호 없이** 쓰고 "…있는가?" 로 끝납니다. 정규식이 두 조건 모두 맞지 않습니다. 앱 화면은 아직 이 열을 쓰지 않아 학생에게 영향은 없습니다. 고친다면 `출제의도\s*:` 형식과 `있는가\?` 끝맺음을 더하면 됩니다(코드는 아직 고치지 않았습니다).

### 5-3. 임베딩: `embed`

```python
# scripts/17_ebsi_build_load.py 의 embed (발췌)
    cache = json.loads(cache_path.read_text(encoding="utf-8")) if cache_path.exists() else {}
    keys = [hashlib.sha1((model_name + "\n" + t).encode("utf-8")).hexdigest() for t in texts]
    todo = [(k, t) for k, t in zip(keys, texts) if k not in cache]
    if todo:
        from sentence_transformers import SentenceTransformer
        ...
        vecs = m.encode([t for _, t in todo], batch_size=batch, normalize_embeddings=True, show_progress_bar=True)
```

`[단원명] 검색용 평문` 을 BAAI/bge-m3 모델로 1024개 숫자(벡터)로 바꿉니다. 뜻이 비슷한 문항은 벡터도 가깝습니다. 처음 한 번은 모델(약 2.2GB)을 내려받고 계산도 오래 걸립니다. 그래서 **모델 이름 + 글**의 해시를 열쇠로 `embed_cache.json` 에 저장해 두고, 같은 글은 다시 계산하지 않습니다. 14-5 에서 해설 그림만 바꿔 17번을 다시 돌렸을 때 1,260행의 임베딩이 하나도 바뀌지 않은 것도 이 캐시 덕분입니다(본문이 그대로이니 열쇠도 같습니다).

임베딩이 필요 없으면 `--no-embed` 로 건너뜁니다. 다만 이렇게 만든 파일에는 `embedding` 열이 없습니다. 임베딩이 있는 파일과 **한 번에** 06 에 주면 "추가 열 구성 불일치"로 한쪽이 빠집니다(12-2 에서 다룬 06 의 규칙). 파일별로 따로 적재하세요.

### 5-4. 결과

```text
1260행 -> D:\math2026113-_pdf\math20261127\data\ebsi\load\ebsi_h3.jsonl
  유형 {'multiple_choice': 882, 'short_answer': 378} 난이도 {'low': 126, 'mid': 588, 'high': 546} 등급 {'A': 773, 'B': 487}
  그림 경로 있는 행 240 | 출제의도 추출 720 | 임베딩 1260
```

(2026-12-14, 14-5 의 해설 그림 반영 때 실제 출력)

| 학년 | 행 | 객관식·단답 | 문항 있는 단원 | 그림 경로 있는 행 | 해설 그림 있는 행 | 출제의도 | 임베딩 |
|---|---|---|---|---|---|---|---|
| 고1 | 840 | 588·252 | 50 | 189 | 194 | 840 | 840 |
| 고2 | 840 | 588·252 | 32 | 144 | 159 | 840 | 840 |
| 고3 | 1,260 | 882·378 | 23 | 240 | 327 | 720 | 1,260 |

객관식·단답은 정답표 기준입니다(고3 은 16~22·29~30번이 단답형). 한 행은 이렇게 생겼습니다(2024년 3월 고1 14번, 긴 글은 줄임).

```json
{"source": "ebsi", "source_ref": "2024_03_hs1_q14",
 "source_meta": {"exam": "2024_03_hs1", "number": 14, "points": 4, "difficulty_source": "배점 추정",
                 "tier": "B", "unit_confidence": "high", "sub_units": [], "stem_source": "auto",
                 "answer_source": "table", "explanation_source": "manual", "visual_check": "fixed",
                 "answer_check": "ok", "has_box": false, "show_item_image": true, "solution_figure_paths": []},
 "rights_status": "unreviewed", "grade_code": "h1", "unit_id": "M31", "difficulty": "high", "score": 4,
 "qtype": "multiple_choice", "stem_md": "다음은 과수원 $A$의 사과 $6$개와 …",
 "choices": ["\u2460 $\\frac{37}{3}$", "\u2461 $\\frac{40}{3}$", "\u2462 $\\frac{43}{3}$", "\u2463 $\\frac{46}{3}$", "\u2464 $\\frac{49}{3}$"],
 "figure_path": "ebsi/h1/2024_03_hs1/q14_fig1.png", "answer": "3",
 "solution_md": "14. [출제의도] 대푯값과 산포도를 이해하여 평균과 분산을 구한다. …",
 "intent": "대푯값과 산포도를 이해하여 평균과 분산을 구한다.", "verified": true, "status": "draft",
 "exam_year": 2024, "exam_month": 3, "exam_number": 14,
 "search_text": "대푯값과 산포도 다음은 과수원 A 의 사과 6 개와 …",
 "item_image_path": "ebsi/h1/2024_03_hs1/q14.png", "figure_paths": ["ebsi/h1/2024_03_hs1/q14_fig1.png"],
 "embedding": "[0.0123, … 1024개]", "embedding_model": "BAAI/bge-m3"}
```

`source_meta` 에 14장 전체의 근거가 모여 있습니다. 정답은 어디서 읽었는지(`answer_source`), 해설은 사람이 고쳤는지(`explanation_source`), 원본과 대조했는지(`visual_check`)를 신고가 들어왔을 때 이 값부터 봅니다. 고1 3월이라 단원은 중학교 M31 입니다. 한 가지 덧붙이면, `verify_note` 의 날짜는 코드에 "2026-12-01" 로 적혀 있어 나중에 만든 고3 행에도 같은 날짜가 들어갑니다. 실제 대조 날짜는 `data/ebsi/review/solution_review.jsonl` 의 기록을 봐야 합니다.

## 6. DB 준비: 005·006 (한 번만)

AI Hub 문항만 있을 때의 `questions` 표에는 회차·검색·그림 목록 열이 없습니다. 005 가 열을 더합니다.

```sql
-- db/005_ebsi_search.sql (발췌)
create extension if not exists pg_trgm with schema extensions;

alter table questions
  add column if not exists exam_year       smallint,   -- 2025
  add column if not exists exam_month      smallint,   -- 10
  add column if not exists exam_number     smallint,   -- 문항 번호 1~30
  add column if not exists search_text     text,       -- 검색용 평문
  add column if not exists figure_text     text,       -- 그림 위 라벨(꼭짓점 이름·식 등)의 LaTeX. 본문에서 뺀 것
  add column if not exists item_image_path text,       -- 문항 전체 이미지(Storage 경로)
  add column if not exists figure_paths    text[] not null default '{}';  -- 그림 조각 경로들

create index if not exists questions_search_trgm_idx
  on questions using gin (search_text extensions.gin_trgm_ops);
```

`if not exists` 덕분에 여러 번 실행해도 안전합니다. `pg_trgm` 은 글을 세 글자 조각으로 잘라 겹치는 정도로 비슷한 글을 찾습니다. 한국어 형태소 사전이 없어도 됩니다. 006 은 임베딩 열과 '뜻 + 글자' 혼합 검색 함수를 만듭니다.

```sql
-- db/006_ebsi_embedding.sql (발췌)
create extension if not exists vector with schema extensions;
alter table questions
  add column if not exists embedding       extensions.vector(1024),
  add column if not exists embedding_model text;
create index if not exists questions_embedding_idx
  on questions using hnsw (embedding extensions.vector_cosine_ops);
...
               else 0.7 * (1 - (q.embedding <=> q_embedding))
                  + 0.3 * greatest(similarity(coalesce(q.search_text, ''), coalesce(q_text, '')), ...)
...
revoke all on function search_items(...) from anon, authenticated;
grant execute on function search_items(...) to service_role;
```

`vector(1024)` 의 1024 는 bge-m3 의 차원과 같아야 합니다. 그래서 06 의 dry-run 이 "임베딩 차원: [1024]" 를 보여 줍니다. 검색 함수는 서버 키(`service_role`)로만 부를 수 있고, 기본값(`p_student=true`)이면 게시·이용 허락된 문항만 돌려줍니다. EBSi 문항은 `draft`·`unreviewed` 라 학생 검색에는 나오지 않습니다.

솔직하게 적어 둡니다. 지금 앱(`app/`)은 `search_items` 와 임베딩을 **아직 쓰지 않습니다.** 자연어로 시작하기는 외부 API 없이 `app/intent.py` 가 요청 문장의 낱말을 단원 이름과 공개 문항 본문에 맞춰 보는 방식으로 동작합니다. 임베딩 검색은 `docs/008_자연어_의미검색_설계서.md` 의 설계 단계이고, 005·006 과 적재 파일은 그 준비입니다.

## 7. 적재와 확인

### 7-1. 적재 전: `--dry-run`

```powershell
python scripts\06_load_supabase.py --file data\ebsi\load\ebsi_h3.jsonl --dry-run --batch 50
```

```text
읽음: 적재 대상 1260개 / 제외 0개 / 파일 안 중복 0개
  출처: ['ebsi']  학년: {'h3': 1260}  난이도: {'low': 126, 'mid': 588, 'high': 546}
  추가 열(005/006 SQL 필요): exam_year, exam_month, exam_number, search_text, figure_text, item_image_path, figure_paths, embedding, embedding_model
  임베딩 차원: [1024]  (006 SQL 의 vector(1024) 와 같아야 함)
[dry-run] 네트워크를 사용하지 않았습니다. 이상이 없으면 --dry-run 을 빼고 실행하세요.
```

06 은 AI Hub 와 같은 스크립트입니다(07장). EBSi 를 위해 더한 것은 추가 열 목록 하나입니다.

```python
# scripts/06_load_supabase.py
# 005/006 SQL 로 추가되는 열 (EBSi 등). 파일의 행에 이 열이 있을 때만 보냄 -> 005·006 을 먼저 실행해야 함
EXTRA_COLS = ("exam_year", "exam_month", "exam_number", "search_text", "figure_text", "item_image_path",
              "figure_paths", "embedding", "embedding_model")
```

파일에 이 열이 있으면 함께 보냅니다. 005·006 을 실행하지 않은 DB 에 보내면 "열이 없다"는 오류가 납니다. 임베딩 때문에 한 줄이 크므로 `--batch 50` 이하로 보냅니다.

적재는 운영자가 `--dry-run` 을 빼고 실행합니다. 이미 있는 문항을 고칠 때는 `--refresh`(본문·보기·정답·단원·`source_meta`·추가 열)를 쓰고, 해설까지 고칠 때는 `--refresh --with-solution` 을 씁니다. 두 경우 모두 검수·게시 상태는 그대로 둡니다. 14-5 에서 해설 그림 경로만 바뀐 13행을 `--refresh` 로 올린 것이 그 예입니다.

### 7-2. 적재 후: SQL 로 세기

Supabase SQL Editor 에서 학년별로 셉니다.

```sql
select grade_code                                                   as 학년,
       count(*)                                                     as 문항,
       count(distinct source_meta->>'exam')                         as 회차,
       count(*) filter (where coalesce(solution_md, '') <> '')      as 해설,
       count(embedding)                                             as 임베딩,
       count(*) filter (where cardinality(figure_paths) > 0)        as 그림
from questions
where source = 'ebsi'
group by grade_code
order by grade_code;
```

`source_meta->>'exam'` 은 JSON 열에서 `exam` 값을 글자로 꺼냅니다. `cardinality` 는 배열의 길이입니다. 기대값은 5-4 의 표와 같습니다.

| 학년 | 문항 | 회차 | 해설 | 임베딩 | 그림 |
|---|---|---|---|---|---|
| h1 | 840 | 28 | 840 | 840 | 189 |
| h2 | 840 | 28 | 840 | 840 | 144 |
| h3 | 1260 | 42 | 1260 | 1260 | 240 |

2026-12-14 에 운영 DB 에서 이 SQL 을 돌려 세 학년 모두 기대값대로 나오는 것을 확인했습니다. 그림 파일은 14-5 의 19번으로 따로 확인합니다.

## 8. AI Hub 와 합친 표: 20번

```python
# scripts/20_coverage_all.py (발췌)
SOURCES = [
    ("aihub", ROOT / "data/aihub_normalized/coverage_after.csv"),
    ("ebsi_h1", ROOT / "data/ebsi/coverage_ebsi_h1.csv"),
    ("ebsi_h2", ROOT / "data/ebsi/coverage_ebsi_h2.csv"),
    ("ebsi_h3", ROOT / "data/ebsi/coverage_ebsi_h3.csv"),
]
...
def read(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return [r for r in csv.DictReader(f) if r.get("unit_id")]
```

네 표의 열이 같으므로 단원별로 더하기만 하면 됩니다. `if r.get("unit_id")` 가 4-1 의 합계 줄을 걸러 줍니다.

```text
단원 125개 -> D:\math2026113-_pdf\math20261127\data\coverage_all.csv
출처별 A: {'aihub': 5674, 'ebsi_h1': 540, 'ebsi_h2': 578, 'ebsi_h3': 773} | 합 7565
출처별 usable(A+B): {'aihub': 9641, 'ebsi_h1': 838, 'ebsi_h2': 840, 'ebsi_h3': 1260} | 합 12579
참고: AI Hub 는 DB 에 A 만 적재됨(B 미적재). EBSi 는 A+B 모두 적재(B 는 문항 이미지 함께 표시).
문항 0개 단원 48개: E01 E02 … E48
```

(2026-12-14 실행) 마지막 줄의 48개는 초등 단원입니다. 초등 문항(07장)은 `data/aihub_elementary/coverage_after.csv` 에 따로 집계되고 이 표에는 들어가지 않습니다. 이 표는 중·고등 + EBSi 표로 읽어야 합니다.

이 표에서 EBSi 를 넣은 이유가 가장 잘 보이는 곳은 고3 확률과 통계입니다.

| 단원 | AI Hub usable | EBSi 고3 usable | 합 |
|---|---|---|---|
| U20 순열과 조합 | 25 | 146 | 206 (고1·고2 EBSi 35 포함) |
| U37 이항정리 | 0 | 29 | 29 |
| U38 확률의 뜻과 활용 | 0 | 69 | 69 |
| U39 조건부확률 | 0 | 35 | 35 |
| U40 이산확률변수와 확률분포 | 0 | 21 | 21 |
| U41 연속확률변수와 확률분포 | 0 | 22 | 22 |
| U42 통계적 추정 | 0 | 14 | 14 |

AI Hub 에는 U37~U42 문항이 **하나도 없습니다.** 이 여섯 단원은 EBSi 고3 만으로 카드를 엽니다. 08-3 의 규칙대로 단원 합계가 10문항(`min_pool`) 이상이면 문항이 있는 난이도는 모두 쓸 수 있으므로, 여섯 단원 모두 카드가 열립니다. 하지만 난이도별로 보면 빈 칸이 있습니다. U42 통계적 추정은 하 1·중 13·상 0 이라 '상' 이 없고, U41 은 하 0·중 5·상 17 이라 '하' 가 없습니다. 문항이 적은 칸은 학생이 금방 다 풀게 됩니다. 고3 은 해마다 7회씩 늘어나므로, 14-1 에서 다음 해 PDF 를 받는 데서 다시 시작하면 이 칸이 채워집니다.

## 핵심 설명

- **난이도는 배점에서, 단원은 읽어서.** 배점은 PDF 에 있지만 단원은 없습니다. 키워드 추천은 출발점일 뿐이고, 회차의 출제 범위를 먼저 보고 정합니다.
- **기록은 덧붙이기, 마지막 줄이 이긴다.** 단원 태깅도 해설 수정(14-4)과 같은 방식이라 이력이 남습니다.
- **같은 규칙은 한 곳에.** 17번은 16번의 `tier` 를 불러 씁니다. 20번은 16번과 AI Hub 의 표가 같은 열이라는 약속 위에서 더하기만 합니다.
- **근거를 행에 남긴다.** `source_meta` 에 정답·해설·대조·등급·단원 확신도의 출처가 모두 들어 있어, 신고가 오면 바로 원인을 좁힐 수 있습니다.
- **비싼 계산은 캐시한다.** 임베딩은 모델 + 글의 해시로 캐시해, 글이 바뀐 행만 다시 계산합니다.
- **적재 전 dry-run, 적재 후 SQL.** 파일에서 센 숫자와 DB 에서 센 숫자가 같아야 끝입니다.
- **집계 파일은 손대지 않는다.** Excel 에서 합계 줄을 붙여 저장한 표는 다른 프로그램이 읽을 때 숫자를 두 배로 만들 수 있습니다.

## 직접 해 보기

저장소의 결과를 읽기만 하거나, 저장소 밖(`D:\연습`)에 씁니다.

```powershell
cd D:\math2026113-_pdf\math20261127
python scripts\16_ebsi_units.py show 2025_09_hs3 23 24 25
python scripts\16_ebsi_units.py status
python scripts\17_ebsi_build_load.py --grade 1 --no-embed --limit 5 --out D:\연습\ebsi_h1_try.jsonl
python scripts\06_load_supabase.py --file D:\연습\ebsi_h1_try.jsonl --dry-run
```

17번과 06 dry-run 은 이렇게 나옵니다(2026-12-14 실행).

```text
5행 -> D:\연습\ebsi_h1_try.jsonl
  유형 {'multiple_choice': 5} 난이도 {'low': 3, 'mid': 2} 등급 {'A': 5}
  그림 경로 있는 행 0 | 출제의도 추출 5 | 임베딩 0
읽음: 적재 대상 5개 / 제외 0개 / 파일 안 중복 0개
  출처: ['ebsi']  학년: {'h1': 5}  난이도: {'low': 3, 'mid': 2}
  추가 열(005/006 SQL 필요): exam_year, exam_month, exam_number, search_text, figure_text, item_image_path, figure_paths
[dry-run] 네트워크를 사용하지 않았습니다. 이상이 없으면 --dry-run 을 빼고 실행하세요.
```

1. `show` 의 추천 단원과 태깅된 단원이 다른 문항을 찾아, 왜 다른지 본문을 읽고 설명해 보세요(25번이 그런 예입니다).
2. `D:\연습\ebsi_h1_try.jsonl` 첫 줄의 `search_text` 와 `stem_md` 를 나란히 놓고 `plain` 이 무엇을 바꿨는지 찾아보세요.
3. 06 dry-run 의 '추가 열' 에 `embedding` 이 없는 이유를 말해 보세요(`--no-embed`). 이 파일을 임베딩이 있는 `ebsi_h1.jsonl` 과 한 번에 적재하면 어떻게 될까요?
4. (더 해 보기) `data\coverage_all.csv` 를 Excel 에서 열어 U37~U42 행을 찾고, 8절의 표와 맞춰 보세요. 확인한 뒤에는 **저장하지 말고** 닫으세요.

> `16_ebsi_units.py tag` 와 `build` 는 저장소의 `data/ebsi/review/`·`data/ebsi/` 에 바로 씁니다(`--out` 옵션이 없습니다). 연습할 때는 `show` 와 `status` 만 쓰거나, 저장소를 통째로 복사한 폴더에서 하세요.
