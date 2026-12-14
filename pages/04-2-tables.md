수학 문항에는 표가 자주 나옵니다. 도수분포표, 함수값 표, 경우의 수 표 같은 것들입니다. AI Hub 라벨에서 표는 **HTML** 로 들어 있습니다. 이 HTML 을 학생 화면에 그대로 내보내면 두 가지 문제가 생깁니다.

1. 화면(Gradio Markdown)이 일부 태그를 지우거나 그대로 글자로 보여 줍니다.
2. 같은 표가 `<table>` 로 오기도 하고, 표 태그 없이 `<div class="table_tabular">` 격자로 오기도 합니다.

그래서 정규화 단계에서 표를 **Markdown 표 글자**로 바꿉니다. 03-4 조사에서 "표만 있어 원천 이미지 없이 HTML 표로 대체할 수 있는 문제 346개"를 찾았는데, 이 쪽의 코드가 그 문항들을 살립니다.

## 이 장에서 배울 것

- 파이썬 표준 라이브러리 `HTMLParser` 로 HTML 을 나무 구조로 읽기
- 나무를 돌며 태그별로 글자를 만드는 `render_el`
- 표를 행과 칸의 격자로 모으는 `table_to_md`
- 병합 칸(`rowspan`·`colspan`)이 있는 표의 처리
- 수식 안팎의 `<`, `>`, `|` 를 안전하게 바꾸기

## 1. 예시: 무엇이 무엇으로 바뀌나

실제 함수에 예시 입력을 넣어 본 결과입니다.

**보통 표**

```html
<div class="table_tabular"><table><tr><td>계급(점)</td><td>도수(명)</td></tr>
<tr><td>$60 \sim 70$</td><td>4</td></tr><tr><td>$70 \sim 80$</td><td>7</td></tr></table></div>
```

↓

```markdown
| 계급(점) | 도수(명) |
| --- | --- |
| $60 \sim 70$ | 4 |
| $70 \sim 80$ | 7 |
```

**병합 칸이 있는 표**

```html
<table><tr><td rowspan="2">구분</td><td>남</td><td>여</td></tr><tr><td>12</td><td>15</td></tr></table>
```

↓

```html
<table>
<tr><td rowspan="2">구분</td><td>남</td><td>여</td></tr>
<tr><td>12</td><td>15</td></tr>
</table>
```

**HTML 껍데기만 있는 글**

```html
<div>다음 중 옳은 것은?</div><span class="math-inline">$x<3$</span>
```

↓

```
다음 중 옳은 것은?
$x\lt 3$
```

## 2. HTML 을 나무로 읽기

HTML 은 태그 안에 태그가 들어가는 나무 구조입니다. 정규식으로 태그를 지우는 방법도 있지만, 표처럼 행과 칸의 구조가 중요한 경우에는 나무로 읽어야 정확합니다.

```python
class Node:
    __slots__ = ("tag", "attrs", "kids")

    def __init__(self, tag: str, attrs: list | None = None):
        self.tag = tag
        self.attrs = {k: (v or "") for k, v in (attrs or [])}
        self.kids: list[Node | str] = []


class _Builder(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.root = Node("#root")
        self.stack = [self.root]

    def handle_starttag(self, tag, attrs):
        n = Node(tag, attrs)
        self.stack[-1].kids.append(n)
        if tag not in VOID:
            self.stack.append(n)

    def handle_startendtag(self, tag, attrs):
        self.stack[-1].kids.append(Node(tag, attrs))

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                return

    def handle_data(self, data):
        self.stack[-1].kids.append(data)


def parse_html(s: str) -> Node:
    b = _Builder()
    b.feed(NOT_A_TAG.sub("&lt;", s))    # 태그가 아닌 '<' 는 글자로 지킨다
    b.close()
    return b.root
```

**핵심 설명**

- **`HTMLParser` 는 파이썬에 기본으로 들어 있습니다.** BeautifulSoup 같은 외부 패키지를 쓰지 않아 설치할 것이 없습니다. 대신 나무를 만드는 부분(`_Builder`)을 직접 짰습니다.
- **스택(stack)으로 지금 어느 태그 안에 있는지 기억합니다.** 여는 태그를 만나면 스택에 쌓고, 닫는 태그를 만나면 스택에서 꺼냅니다. 글자는 스택 맨 위 태그의 자식이 됩니다.
- **`VOID`**(`br`, `img` 등)는 닫는 태그가 없는 태그입니다. 스택에 쌓으면 영원히 닫히지 않으므로 쌓지 않습니다.
- **닫는 태그를 스택 아래쪽까지 찾아 내려갑니다**(`handle_endtag`). 원본 HTML 에는 `<td>` 를 닫지 않고 `</tr>` 로 끝내는 식의 짝이 안 맞는 경우가 있습니다. `</tr>` 를 만나면 그 안에 열려 있던 `<td>` 까지 함께 닫습니다. 짝이 맞는 태그가 아예 없으면 무시합니다.
- **`NOT_A_TAG`** 가 중요합니다. 수학 문항에는 `x<3` 같은 부등호가 많습니다. HTML 해석기는 `<3` 을 태그의 시작으로 오해해 글자를 삼켜 버립니다. 그래서 해석 전에 **알려진 태그 이름이 아닌 `<`** 를 `&lt;` 로 바꿔 글자로 지킵니다. 위 예시의 `$x<3$` 이 살아남은 것이 이 덕분입니다.

## 3. 나무를 글자로: render_el

```python
def render_el(n: Node, stats: Counter) -> str:
    t = n.tag
    if t in DROP:
        return ""
    if t == "br":
        return "\n"
    if t == "table":
        stats["tables_found"] += 1
        return "\n\n" + table_to_md(n, stats) + "\n\n"
    cls = n.attrs.get("class", "")
    if t == "div" and "table_tabular" in cls and not has_tag(n, "table"):
        stats["tables_found"] += 1
        return "\n\n" + grid_div_to_md(n, stats) + "\n\n"
    inner = render_children(n, stats)
    if t == "span" and "math-block" in cls:
        body = inner.strip()
        for d in ("$$", "$"):          # 이미 달러로 감싸져 있으면 벗기고 아래에서 $$ 로 다시 감싼다
            if len(body) > 2 * len(d) and body.startswith(d) and body.endswith(d):
                body = body[len(d):-len(d)].strip()
                break
        return "\n$$" + body + "$$\n" if body else ""
    if t in BLOCK:
        return "\n" + inner + "\n"
    return inner
```

**핵심 설명**

태그마다 할 일을 위에서부터 차례로 정합니다.

| 태그 | 처리 |
|---|---|
| `style`, `script`, `head` (`DROP`) | 내용째 버림 |
| `br` | 줄바꿈 |
| `table` | 표 변환(`table_to_md`) |
| `div class="table_tabular"` 인데 안에 `table` 이 없음 | div 격자를 표로(`grid_div_to_md`) |
| `span class="math-block"` | 가운데 정렬 수식 `$$…$$` 로 |
| `div`, `p`, `tr` 등 (`BLOCK`) | 앞뒤로 줄바꿈 |
| 그 밖 (`span` 등) | 태그를 벗기고 안의 글자만 |

- **`table_tabular` 는 수식 인식 도구(Mathpix)가 만드는 표 형식**입니다. 안에 진짜 `<table>` 이 있으면 그것을 쓰고, 없으면 "자식 = 행, 손자 = 칸"으로 보고 읽습니다. 1절의 첫 예시처럼 둘이 겹쳐 있을 때 표가 두 번 나오지 않도록 `not has_tag(n, "table")` 로 막았습니다.
- **수식 블록의 달러를 정리합니다.** 원본에 `<span class="math-block">$$x^2$$</span>` 처럼 이미 달러가 붙어 있으면, 그대로 `$$` 를 더 붙일 경우 `$$$$x^2$$$$` 가 됩니다. 그래서 있는 달러를 한 번 벗긴 뒤 다시 감쌉니다.
- **`stats` 에 표를 셉니다.** 보고서의 `표 변환: 찾은 표 551개 -> 마크다운 표 485, …` 줄이 여기서 나옵니다.

## 4. 표를 격자로: table_to_md 와 grid_to_md

```python
def table_to_md(n: Node, stats: Counter) -> str:
    rows = find_rows(n)
    grid, info, spans = [], [], False
    for tr in rows:
        cells = [k for k in tr.kids if isinstance(k, Node) and k.tag in ("td", "th")]
        if not cells:
            continue
        grid.append([cell_text(c, stats) for c in cells])
        row_info = []
        for c in cells:
            try:
                cs, rs = int(c.attrs.get("colspan", 1) or 1), int(c.attrs.get("rowspan", 1) or 1)
            except ValueError:
                cs = rs = 1
            row_info.append((cs, rs))
            spans = spans or cs > 1 or rs > 1
        info.append(row_info)
    if not grid:
        stats["tables_failed"] += 1
        return "[[TABLE_FAILED]]"
    return grid_to_md(grid, spans, stats, info)
```

```python
def grid_to_md(grid: list[list[str]], spans: bool, stats: Counter, spans_info: list[list[tuple[int, int]]]) -> str:
    width = max(len(r) for r in grid)
    if spans:      # 병합 칸이 있으면 마크다운 표로 못 나타내므로 정리된 HTML 표(태그는 table/tr/td/th, 속성은 병합만)
        stats["tables_html_fallback"] += 1
        lines = ["<table>"]
        for r, info in zip(grid, spans_info):
            tds = []
            for text, (cs, rs) in zip(r, info):
                attr = (f' colspan="{cs}"' if cs > 1 else "") + (f' rowspan="{rs}"' if rs > 1 else "")
                tds.append(f"<td{attr}>{html.escape(text, quote=False)}</td>")
            lines.append("<tr>" + "".join(tds) + "</tr>")
        lines.append("</table>")
        return "\n".join(lines)
    stats["tables_md"] += 1
    rows = [r + [""] * (width - len(r)) for r in grid]
    md = ["| " + " | ".join(esc_pipes(c) for c in rows[0]) + " |", "|" + " --- |" * width]
    md += ["| " + " | ".join(esc_pipes(c) for c in r) + " |" for r in rows[1:]]
    return "\n".join(md)
```

**핵심 설명**

- **행(`tr`) → 칸(`td`, `th`) 순서로 격자를 만듭니다.** `find_rows` 는 `thead`, `tbody` 같은 중간 태그를 건너뛰고 `tr` 만 모읍니다. 표 안의 표는 따라가지 않습니다.
- **병합 칸이 있으면 Markdown 표를 포기합니다.** Markdown 표 문법에는 칸 합치기가 없습니다. 억지로 펴면 칸이 어긋나 숫자가 엉뚱한 열에 들어갑니다. 수학 문제에서 표의 숫자가 어긋나면 문제 자체가 틀린 것이 됩니다. 그래서 병합이 있으면 **깨끗하게 정리한 HTML 표**로 남깁니다. 태그는 `table`, `tr`, `td` 만, 속성은 `colspan`, `rowspan` 만 남기고 스타일 등은 모두 버립니다. 이렇게 만든 표가 66개였습니다(보고서의 `병합 칸이라 HTML 표 66`).
- **칸 수가 다른 행은 빈칸으로 채웁니다**(`r + [""] * (width - len(r))`). Markdown 표는 모든 행의 칸 수가 같아야 그려집니다.
- **`colspan="abc"` 같은 이상한 값**에는 `try/except` 로 1 을 씁니다. 원본 한 칸 때문에 전체가 멈추지 않게 합니다.
- **변환에 실패하면 `[[TABLE_FAILED]]` 라는 표시**를 남깁니다. 이 표시가 든 문항은 등급이 C 가 되고(`table_convert_failed`), 원본은 `tables_failed.jsonl` 로 따로 저장됩니다. 실제 전체 실행에서 실패는 0개였습니다.

### 칸 안의 `|` 처리

```python
def esc_pipes(cell: str) -> str:
    """마크다운 표 칸 안의 '|' 처리: 수식 속은 \\vert, 그 밖은 \\|"""
    out = []
    for part in MATH_SPLIT.split(cell):
        out.append(part.replace("|", "\\vert ") if MATH_SPLIT.fullmatch(part) else part.replace("|", "\\|"))
    return "".join(out)
```

Markdown 표에서 `|` 는 칸 구분선입니다. 칸 안에 절댓값 `$|x|$` 가 있으면 칸이 쪼개져 표가 망가집니다. 그래서 **수식 안의 `|` 는 LaTeX 의 `\vert`** 로, 수식 밖의 `|` 는 `\|` 로 바꿉니다. 같은 기호라도 수식 안인지 밖인지에 따라 다르게 다뤄야 하는 경우가 이 장에 여러 번 나옵니다. 그때마다 `MATH_SPLIT` 으로 수식 부분과 글 부분을 나눠 처리합니다.

## 5. 저장 직전: `<`, `>` 를 안전하게

표를 다 만든 뒤, 저장하기 직전에 한 번 더 처리합니다.

```python
def finalize_md(s: str) -> str:
    """저장 직전: 수식 밖 < > 는 &lt; &gt; 로, 수식 안은 \\lt \\gt 로 (화면에서 태그로 오인되지 않게)."""
    out = []
    for part in MATH_SPLIT.split(s):
        if MATH_SPLIT.fullmatch(part):
            out.append(part.replace("<", "\\lt ").replace(">", "\\gt "))
        else:
            out.append(re.sub(r"</?(?:table|tr|td|th)\b[^>]*>", lambda m: m.group(0), part)
                       if part.lstrip().startswith("<table>") else part.replace("<", "&lt;").replace(">", "&gt;"))
    return "".join(out)


def finalize_with_tables(s: str) -> str:
    """정리된 HTML 표(<table>...</table>)는 그대로 두고 그 밖의 글자만 finalize_md 로 처리."""
    pieces = re.split(r"(<table>.*?</table>)", s, flags=re.DOTALL)
    return "".join(p if p.startswith("<table>") else finalize_md(p) for p in pieces)
```

**핵심 설명: 글자가 사라지는 버그**

이 처리가 없으면 `$x<y$ 이고 $y>z$ 일 때` 같은 문항이 화면에 `$x 일 때` 처럼 가운데가 사라져 보일 수 있습니다. 브라우저가 `<y$ 이고 $y>` 를 하나의 이상한 HTML 태그로 보고 지우기 때문입니다. 04 스크립트 맨 위 설명의 "화면에서 태그로 오인되어 글자가 사라지는 것 방지"가 이것을 말합니다.

- **수식 안의 `<`, `>`** 는 LaTeX 명령 `\lt`, `\gt` 로 바꿉니다. 수식 표시기(KaTeX)가 부등호로 그려 줍니다.
- **수식 밖의 `<`, `>`** 는 HTML 글자 표시 `&lt;`, `&gt;` 로 바꿉니다. 브라우저가 글자 `<`, `>` 로 보여 줍니다. `<보기>` 가 `&lt;보기&gt;` 로 저장되는 이유입니다.
- **4절에서 만든 정리된 HTML 표는 건드리지 않습니다.** 표 태그까지 `&lt;table&gt;` 로 바꾸면 표가 글자로 보이기 때문입니다.

이 처리는 지문, 보기, 정답, 해설 모두에 적용됩니다.

## 직접 해 보기

표 변환 결과를 원본과 나란히 비교해 봅니다. `--dump-tables` 는 표가 든 원본과 변환 결과를 함께 저장합니다.

```powershell
python scripts\04_normalize_aihub.py --root $D --out data\try500 --limit 2000 --school 중학교 --dump-tables 20
python -c "import json; [print(d['source_ref'], '\n', d['converted'][:300], '\n') for d in map(json.loads, open(r'data\try500\tables_dump.jsonl', encoding='utf-8'))]"
```

변환된 표를 VS Code 의 Markdown 미리 보기(`Ctrl+Shift+V`)에 붙여 보면 실제로 표로 그려지는지 확인할 수 있습니다. 병합 칸이 있는 표가 `<table>` 로 남았는지도 찾아보세요.
