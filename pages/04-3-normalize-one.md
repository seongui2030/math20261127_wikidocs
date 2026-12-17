`normalize_one` 은 라벨 JSON 하나를 받아 문항 한 줄과 등급을 돌려주는 함수입니다. 약 220줄로 04 스크립트의 심장입니다. 이 쪽에서는 함수를 위에서부터 다섯 부분으로 나눠 읽습니다.

```
(1) 번호표: 학년 코드, 난이도, 문항 유형, 단원
(2) 상자 모으기: 클래스별 상자를 다듬고(clean_box) 종류(글/수식/그림/표)를 정해 위치 순으로
(3) 지문
(4) 보기와 정답 (객관식 / 주관식)
(5) 해설과 등급 → 문항 한 줄
```

## 이 장에서 배울 것

- 학교·학년 → `grade_code`, 난이도 → `low/mid/high`, 문항 유형 → `qtype`
- 성취기준으로 단원(`unit_id`) 붙이기: 2022 우선, 2015 보충
- 글 상자 다듬기(`clean_box`, `tidy`)
- 흩어진 정답·오답 상자에서 보기 ①~⑤ 만들기, 빠진 정답 번호 추론하기
- 주관식 정답에서 달러 기호 걷어 내기

## ① 번호표 붙이기

```python
GRADE_CODE = {
    ("초등학교", "3학년"): "e3", ("초등학교", "4학년"): "e4", ("초등학교", "5학년"): "e5", ("초등학교", "6학년"): "e6",
    ("중학교", "1학년"): "m1", ("중학교", "2학년"): "m2", ("중학교", "3학년"): "m3",
    ("고등학교", "1학년"): "h1",
}
DIFF_CODE = {"하": "low", "중": "mid", "상": "high"}
QTYPE = {"객관식": "multiple_choice", "주관식": "short_answer"}
```

```python
def normalize_one(data: dict, origin: dict, unit_map: dict, stats: Counter, html_dump: list | None = None):
    raw = data.get("raw_data_info") or {}
    src = data.get("source_data_info") or {}
    ref = str(src.get("source_data_name") or "").strip()
    gcode = GRADE_CODE.get((raw.get("school"), raw.get("grade")))
    if not ref or not gcode:
        stats["skipped_no_ref_or_grade"] += 1
        return None
    diff_txt, ptype_txt = str(src.get("level_of_difficulty")), str(src.get("types_of_problems"))
    qtype = QTYPE.get(ptype_txt)
```

**핵심 설명**

- **한글 값을 짧은 영어 코드로 바꿉니다.** DB 와 코드에서는 `"중학교"`, `"1학년"` 보다 `m1` 이 다루기 쉽습니다. 오타가 날 여지도 적고, 정렬과 비교도 간단합니다. 화면에 보여 줄 때만 다시 한글로 바꿉니다.
- **표(사전)로 바꿉니다.** `if school == "중학교" and grade == "1학년": …` 를 여러 줄 쓰는 대신 사전 하나로 정리했습니다. 초등을 추가할 때도 사전에 네 줄을 더한 것이 전부였습니다(7-2).
- **이름이나 학년을 모르면 건너뜁니다.** `return None` 하고 개수만 셉니다. 보고서에 `건너뜀:` 줄이 나오면 사전에 없는 학년이 있다는 뜻입니다.
- `raw.get(...)` 처럼 **`get` 으로 읽습니다.** 키가 없는 JSON 이 하나라도 있으면 `raw["school"]` 은 오류로 멈추지만, `get` 은 `None` 을 돌려줍니다.

### 단원 붙이기: 2022 우선, 2015 보충

```python
    codes = CODE_RE.findall(s2015)
    codes22 = CODE_RE.findall(s2022)
    # 2022 개정 교육과정 기준을 우선 사용하고, 2022 코드가 비었거나 표에 없을 때만 2015 코드로 보충한다
    um, unit_basis = None, None
    if gcode.startswith("e"):            # 초등: (학년, 학기, 코드) 로만 찾는다 (중·고 표의 코드와 섞지 않음)
        um = unit_map.get("elem", {}).get((gcode, str(raw.get("semester")), codes22[0] if codes22 else ""))
        unit_basis = "elementary" if um else None
    elif codes22 and unit_map.get("2022", {}).get(codes22[0]):
        um, unit_basis = unit_map["2022"][codes22[0]], "2022"
    elif codes and unit_map.get("2015", {}).get(codes[0]):
        um, unit_basis = unit_map["2015"][codes[0]], "2015_fallback"
```

```python
def load_unit_map(path: Path) -> dict[str, dict[str, dict[str, str]]]:
    """{"2022": {2022코드: 행}, "2015": {2015코드: 행}}  - 두 교육과정의 코드가 같은 글자여도 뜻이 다를 수 있어 따로 보관"""
    if not path.exists():
        return {}
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    return {"2022": {r["code_2022_primary"]: r for r in rows if r.get("code_2022_primary")},
            "2015": {r["code_2015_primary"]: r for r in rows if r.get("code_2015_primary")}}
```

**핵심 설명**

- **`CODE_RE`** 는 `[9수01-05]` 처럼 대괄호 안의 코드를 꺼냅니다. 성취기준 문장 전체가 아니라 코드로 찾으므로, 문장의 띄어쓰기가 조금 달라도 영향이 없습니다.
- **두 교육과정의 코드를 따로 보관합니다.** `load_unit_map` 의 설명이 이유를 말합니다. 교육과정이 바뀌면서 영역 번호가 다시 매겨졌기 때문에, 같은 글자의 코드가 두 교육과정에서 서로 다른 성취기준을 가리킬 수 있습니다. 03-3 에서 본 문항도 같은 통계 내용이 2015 에서는 `[9수05-01]`, 2022 에서는 `[9수04-02]` 였습니다. 하나의 사전에 섞으면 엉뚱한 단원에 들어갑니다.
- **2022 를 먼저, 없으면 2015 로 보충합니다.** 어느 기준으로 정했는지는 `unit_basis` 에 남깁니다. 보고서의 `2015 코드로 보충 0개` 는 모든 문항이 2022 기준으로 정해졌다는 확인입니다.
- **초등은 학년·학기까지 열쇠로 씁니다.** 초등은 같은 성취기준이 1학기와 2학기 단원에 모두 나오기 때문입니다(7-2).
- **대응표의 `confidence`(신뢰도)도 가져옵니다.** 대응이 확실하지 않은 성취기준(`medium`)으로 정한 문항에는 `unit_medium_confidence` 표시를 붙여, 나중에 사람이 검토할 수 있게 합니다(보고서의 292개).

## ② 상자 모으기

라벨의 상자를 클래스별로 모은 뒤, 각 상자를 다듬고 종류를 정합니다.

```python
    def items_of(*names: str) -> list[Item]:
        res = []
        for cn in names:
            for b in classes.get(cn, []):
                rawt = str(b.get("text_description", "") or "")
                c = clean_box(rawt, local)
                ...
                if cn.endswith("(이미지)"):
                    kind = "table" if c.has_table else ("formula" if is_pure_math(c.text) else "figure")
                else:
                    kind = "text"
                bb = bbox_of(b)
                res.append(Item(cn, kind, c.text, bb[1], bb[0], bb, c.table_failed))
        return sorted(res, key=lambda it: (it.y, it.x))
```

**핵심 설명**

- **이미지 상자를 세 가지로 나눕니다.** 표가 들어 있으면 `table`, 수식뿐이면 `formula`, 한글 설명이면 `figure` 입니다. 03-4 에서 본 `is_pure_math` 규칙을 그대로 씁니다. `formula` 와 `table` 은 글자로 보여 줄 수 있고, `figure` 만 그림이 필요합니다.
- **위치 순서로 정렬합니다**(`key=lambda it: (it.y, it.x)`). 라벨 JSON 안의 상자 순서는 클래스별로 묶여 있어서, 실제 문항에서 글과 수식이 섞인 순서와 다릅니다. 원천 이미지에서의 위치(위에서 아래로, 같은 줄이면 왼쪽에서 오른쪽으로)로 다시 정렬해야 문장이 제대로 이어집니다.

### 상자 하나 다듬기: clean_box 와 tidy

```python
def clean_box(raw: str, stats: Counter) -> Cleaned:
    out = Cleaned(text="")
    s = FENCE.sub("", raw or "")
    if s != (raw or ""):
        out.notes.add("code_fence_removed")
    if HTML_TAG.search(s):
        out.html_cleaned = True
        out.has_table = bool(HTML_TABLE.search(s))
        before = stats["tables_failed"]
        s = render_children(parse_html(s), stats)
        if "[[TABLE_FAILED]]" in s or stats["tables_failed"] > before:
            out.table_failed = True
    elif ENTITY.search(s):
        s = html.unescape(s)
        out.notes.add("entity_unescaped")
    out.text = tidy(s, out.notes)
    return out
```

```python
def tidy(s: str, notes: set) -> str:
    s = s.replace("\u00a0", " ").replace("\u200b", "")
    s = re.sub(r"[ \t]+", " ", s)
    s = re.sub(r" *\n *", "\n", s)
    s = re.sub(r"\n{3,}", "\n\n", s).strip()
    s2 = DELIM_FIX.sub(r"\1\2 $", s)
    if s2 != s:
        notes.add("delimiter_fixed")
        s = s2

    def dec(m: re.Match) -> str:
        text, j = m.string, m.start()
        while j > 0 and text[j - 1].isdigit():
            j -= 1
        return m.group(0) if (j == 0 or text[j - 1] == "\n") else "."   # 줄 맨 앞 '1. 2번' 은 번호라서 둠

    s2 = DECIMAL_SPACE.sub(dec, s)
    if s2 != s:
        notes.add("decimal_space_fixed")
        s = s2
    return s
```

실제 함수에 넣어 본 결과입니다.

| 입력 | 출력 | 붙은 표시 |
|---|---|---|
| `평균은 0. 9455이다$. $A$는` | `평균은 0.9455이다. $A$는` | `decimal_space_fixed`, `delimiter_fixed` |
| `&lt;보기&gt; 에서 고르시오` | `<보기> 에서 고르시오` | `entity_unescaped` |
| `<div>다음 중 옳은 것은?</div>…` | `다음 중 옳은 것은?` + 줄바꿈 + 수식 | (`html_cleaned`) |

**핵심 설명**

- **순서가 있습니다.** 코드 울타리(```` ```html ````) 제거 → HTML 이 있으면 나무로 읽어 글자로(04-2) → HTML 이 없고 `&lt;` 같은 표시만 있으면 글자로 복원 → 공백 정리.
- **보이지 않는 글자를 지웁니다.** `\u00a0`(줄바꿈 없는 공백)과 `\u200b`(폭 없는 공백)는 화면에 안 보이지만, 채점할 때 "같은 글자인데 다르다"는 판정을 만듭니다.
- **`0. 9455` → `0.9455`** 는 700문제에 있던 표기 문제였습니다(03-4). 다만 **줄 맨 앞의 `1. 2번`** 은 번호 매기기일 수 있어 그대로 둡니다. `dec` 함수가 점 앞의 숫자들을 거슬러 올라가 줄 맨 앞인지 확인합니다.
- **`'이다$. $A$'` → `'이다. $A$'`** 는 수식이 끝나는 달러 위치가 마침표 뒤로 밀린 표기입니다. 화면에서는 `.` 이 수식 글꼴로 보이는 정도라 C 로 보내지 않고 고쳐서 씁니다.
- **고친 것마다 `notes` 에 표시를 남깁니다.** 이 표시가 문항의 `source_meta.flags` 로 들어갑니다.

## ③ 지문

```python
    stem_items = items_of("문항(텍스트)", "문항(이미지)")
    has_stem_text = bool(classes.get("문항(텍스트)")) and any(i.kind == "text" and i.text for i in stem_items)
    if not has_stem_text:
        reasons.append("no_stem_text")
    stem_vis = [i for i in stem_items if i.kind != "figure"]
    stem_figs = [i for i in stem_items if i.kind == "figure"]
    stem_raw = join_pieces([i.text for i in stem_vis])
    if re.search(r"(?:물음|질문)에\s*답하시오\.?\s*$", stem_raw.strip()):      # 묻는 문장 없이 끝남 -> 질문이 빠진 문항
        reasons.append("stem_incomplete")
```

**핵심 설명**

- **보이는 조각(`stem_vis`)과 그림(`stem_figs`)을 나눕니다.** 보이는 조각(글, 수식, 표)은 이어 붙여 지문이 되고, 그림은 위치만 기록해 두었다가 B 등급 판정과 그림 자르기(5-3)에 씁니다.
- **`join_pieces`** 는 조각을 이어 붙이되, 가운데 정렬 수식(`$$`)이나 표 앞뒤에서는 줄을 바꿉니다. 표 줄 바로 뒤에 문장이 붙으면 Markdown 이 그 문장을 표의 일부로 보고 지우기 때문입니다.
- **"다음 물음에 답하시오." 로 끝나는 지문은 C** 입니다. 원본에서 소문항 여러 개를 묶은 큰 문항의 머리말만 남고 실제 질문이 빠진 경우입니다. 이런 문항은 8개였습니다(`stem_incomplete`).

## ④ 보기와 정답

### 객관식: 흩어진 상자에서 ①~⑤ 만들기

```python
    if qtype == "multiple_choice":
        merged: dict[str, str] = {}
        conflict = False
        for it in choice_items:
            if it.kind == "figure":      # 그림 선택지: 설명문 속 번호를 쪼개지 않고 맨 앞 번호만 쓴다
                for dd in re.findall(rf"([{CIRCLED}])\s*(?:이미지|그림)", it.text) or re.findall(rf"^\s*([{CIRCLED}])", it.text):
                    merged.setdefault(dd, "(그림)")
                    flags.add("choices_are_figures")
                continue
            for d, txt in split_marked(it.text).items():
                for one in txt.split("\u0000"):
                    if d in merged and merged[d] != one:
                        conflict = True
                    merged.setdefault(d, one)
```

```python
def split_marked(text: str) -> dict[str, str]:
    """'\u2461 5 \u2462 7' -> {'\u2461': '5', '\u2462': '7'} (동그라미 숫자 기준으로 쪼갬)"""
```

**핵심 설명**

- **정답 상자와 오답 상자를 한데 모아** 원문자(①~⑤)를 기준으로 쪼갭니다. 상자 하나에 ① `$3$` ② `$5$` 처럼 보기 두 개가 들어 있어도 `split_marked` 가 둘로 나눕니다.
- **같은 번호가 서로 다른 내용으로 두 번 나오면 `conflict`** 입니다. 어느 쪽이 맞는지 알 수 없으므로 C 로 보냅니다(보고서의 `choice_conflict: 91`).
- **그림 보기**는 "③ 이미지 …" 같은 설명에서 번호만 꺼내고 내용은 `(그림)` 으로 둡니다. 설명문 안의 다른 원문자까지 쪼개면 보기가 엉망이 되기 때문입니다.

### 빠진 정답 번호 추론하기

```python
        # 정답 상자에만 번호가 빠진 경우: 번호가 붙은 선택지가 4개이고 번호 없는 정답 상자가 1개면, 빠진 번호가 정답이다
        inferred = None
        plain = [it for it in ans_items if it.kind != "figure"]
        if (not conflict and len(plain) == 1 and not any(c in CIRCLED for c in plain[0].text)
                and len([d for d in CIRCLED if d not in merged]) == 1 and plain[0].text.strip()):
            inferred = next(d for d in CIRCLED if d not in merged)
            merged[inferred] = plain[0].text.strip()
            flags.add("answer_marker_inferred")
        if conflict:
            reasons.append("choice_conflict")
        if all(d in merged and merged[d] for d in CIRCLED):
            choices = [f"{d} {merged[d]}" for d in CIRCLED]
        else:
            reasons.append("choices_incomplete")
```

**핵심 설명**

라벨을 만든 사람이 정답 상자에 ③ `$7$` 대신 `$7$` 만 적은 경우가 397문항 있었습니다(보고서의 `answer_marker_inferred: 397`). 이 문항들을 C 로 버리기는 아까웠습니다. 그래서 **조건이 모두 맞을 때만** 번호를 추론합니다.

1. 번호 충돌이 없다.
2. 정답 상자가 정확히 1개이고, 거기에 원문자가 없다.
3. 오답 상자들에서 모은 번호가 4개이고, 빠진 번호가 정확히 1개다.

이때는 빠진 번호가 정답이라고 확신할 수 있습니다. 조건 하나라도 어긋나면 추론하지 않습니다. 추론한 문항에는 `answer_marker_inferred` 표시를 남겨, 나중에 따로 모아 확인할 수 있게 했습니다.

예시 문항의 정답 상자를 `$7$`(번호 없음)로 바꿔 실제로 돌려 보면 이렇게 나옵니다.

```
A 3 ['\u2460 $3$', '\u2461 $5$', '\u2462 $7$', '\u2463 $9$', '\u2464 $11$'] ['answer_marker_inferred']
```

반대로 오답 상자 하나(④⑤)를 빼면 보기가 모자라 C 가 됩니다.

```
C ['choices_incomplete']
```

### 정답 번호와 복수 정답

```python
        multi_ask = bool(re.search(r"모두|두\s*개|2\s*개|세\s*개|3\s*개", stem_raw))
        if inferred:
            answer = str(CIRCLED.index(inferred) + 1)
            answer_display = inferred
        elif len(ans_unique) == 1:
            answer = str(CIRCLED.index(ans_unique[0]) + 1)
            answer_display = ans_unique[0]
        elif len(ans_unique) >= 2 and multi_ask:
            # 복수 정답: '1,4' 처럼 쉼표로 이은 번호 (채점은 집합 비교로 해야 함)
            answer = ",".join(str(CIRCLED.index(d) + 1) for d in ans_unique)
            answer_display = " ".join(ans_unique)
            flags.add("multi_answer")
        elif ans_items:
            reasons.append("answer_unparsed" if not ans_unique else "answer_ambiguous")
```

- 정답 원문자가 하나면 그 번호, 둘 이상이면 **지문에 "모두", "두 개" 같은 말이 있을 때만** 복수 정답으로 봅니다. 그런 말이 없는데 정답이 둘이면 라벨 오류일 가능성이 커서 C(`answer_ambiguous`)로 보냅니다.
- `answer` 는 채점용 숫자(`"3"`, `"1,4"`), `answer_display` 는 화면용 원문자(③)로 따로 저장합니다.

### 주관식

```python
    elif qtype == "short_answer":
        pieces = [i.text for i in ans_items if i.kind != "figure"]
        if any(i.kind == "figure" for i in ans_items):
            reasons.append("answer_is_figure")
        answer_display = join_pieces(pieces)
        answer = strip_dollars(answer_display)
        if not answer and ans_items:
            reasons.append("answer_unparsed")
        accepted = [a for a in dict.fromkeys([answer, answer.replace(" ", "")]) if a]
```

```python
def strip_dollars(s: str) -> str:
    s = re.sub(r"\\text\s*\{([^{}]*)\}", r"\1", s)
    s = s.replace("$", "").replace("\\,", "").replace("\\;", "").replace("\\!", "")
    return re.sub(r"\s+", " ", s).strip().rstrip(".").strip()
```

**핵심 설명**

- **화면용과 채점용을 나눕니다.** 화면에는 `$\frac{3}{4}$ \text{cm}` 를 수식으로 보여 주고, 채점용 정답은 달러와 `\text{}`, 간격 명령(`\,`)을 걷어 낸 `\frac{3}{4} cm` 로 저장합니다(실제 함수 결과). 채점기는 이 값을 기준으로 학생 답을 비교합니다(8장).
- **끝의 마침표를 지웁니다.** 라벨에 `답: 12.` 처럼 적힌 경우가 있는데, 학생이 `12` 라고 쓰면 정답이어야 합니다.
- **`accepted_answers` 에 공백 없는 형태도 넣습니다.** `x = 3` 과 `x=3` 을 같게 봅니다. `dict.fromkeys` 는 순서를 지키며 중복을 없애는 요령입니다.
- **정답이 그림이면 C** 입니다(`answer_is_figure`). 그래프를 그리라는 문제처럼 글자로 채점할 수 없는 문항입니다.
- **객관식인데 오답 상자가 없고 정답에 원문자도 없으면** 주관식으로 바꿉니다(`mc_without_choices`). 예를 들어 정답이 `㉠` 인 "보기에서 고르는" 문항입니다. 이런 문항은 5장과 7장에서 더 다듬습니다.

## ⑤ 문항 한 줄 만들기

해설과 등급(04-4)까지 정한 뒤, 마지막으로 DB `questions` 표의 열 이름 그대로 한 줄을 만듭니다.

```python
    row = {
        "source": "aihub", "source_ref": ref, "source_meta": meta, "rights_status": "unreviewed",
        "grade_code": gcode, "unit_id": (um or {}).get("unit_id"), "difficulty": DIFF_CODE.get(diff_txt), "score": None,
        "qtype": qtype, "stem_md": finalize_with_tables(stem_raw), "choices": choices, "figure_description": fig_desc,
        "figure_path": None, "answer": answer, "accepted_answers": accepted, "solution_md": solution_md, "intent": None,
        "verified": False, "verify_note": None, "status": "draft",
    }
    return row, tier
```

**핵심 설명**

- **열 이름이 DB 와 같습니다.** 06 적재 스크립트는 이 줄을 거의 그대로 DB 에 넣습니다. 02 장에서 본 것처럼 파일과 DB 가 같은 모양이라 test 환경과 production 환경의 문항이 같아집니다.
- **원본 정보는 `source_meta` 에 모읍니다.** 어느 zip 의 어느 파일에서 왔는지, 성취기준 원문, 단원을 정한 근거, 등급과 이유, 고친 표시, 그림 위치, 깨진 해설 원본까지 들어 있습니다. 앱은 이 칸을 거의 쓰지 않지만, 문제를 조사할 때는 이 칸이 가장 중요합니다.
- **시작 상태는 보수적으로**: `status: draft`, `rights_status: unreviewed`, `verified: False` 입니다. 사람이 확인하기 전까지는 학생에게 나가지 않습니다.

## 직접 해 보기

맛보기 결과에서 정답 번호를 추론한 문항을 찾아, 보기와 정답이 맞는지 눈으로 확인해 봅니다.

```powershell
python -c "import json; rows = [json.loads(l) for l in open(r'data\try500\aihub_A.jsonl', encoding='utf-8')]; hit = [r for r in rows if 'answer_marker_inferred' in r['source_meta']['flags']]; print(len(hit)); r = hit[0]; print(r['source_ref'], r['stem_md'][:80]); print(r['choices'], '정답', r['answer'])"
```

추론한 정답이 해설의 결론과 맞는지 확인해 보세요. 몇 개를 확인해 모두 맞았다면 규칙을 믿을 수 있습니다. 하나라도 틀렸다면 조건이 무엇을 놓쳤는지 찾아 고칩니다. 03-4 에서 본 "표본을 직접 읽고 규칙을 고치는" 순환과 같습니다.
