14-3 에서 수식을 글자로 되살렸지만, 그래프·도형·표는 글자로 옮길 수 없습니다. 이 쪽에서는 PDF 에서 **그림을 이미지로 잘라** 앱 화면에 보여 줍니다. 자르는 그림은 세 가지입니다.

| 파일 | 무엇 | 만드는 스크립트 | 앱에서 쓰는 곳 |
|---|---|---|---|
| `qNN.png` | 문항 전체(번호·본문·그림·보기) | 15번 | 그림이 없는 B등급 문항(표·조건 상자 등)에 '원본 문항'으로 |
| `qNN_figK.png` | 문제의 K번째 그림(이름표 포함) | 15번 | 문제 화면 |
| `sNN_figK.png` | 해설의 K번째 그림 | 18번 | **채점한 뒤에만** 해설 아래 |

모두 무료입니다. 유료 API 없이 `pdfplumber` 가 알려 주는 좌표대로 쪽 이미지를 자를 뿐입니다.

## 이 장에서 배울 것

- PDF 좌표(pt)를 이미지 픽셀로 바꿔 자르기
- 문항 전체 조각의 범위 정하기와 단·쪽을 넘는 문항 이어 붙이기
- 해설 그림이 몇 번 문항의 것인지 정하기
- 사람이 손으로 자른 그림을 프로그램이 지우지 않게 하기
- Storage 경로 규칙(`ebsi/h1/<회차>/q12_fig1.png`)과 업로드 확인
- 다시 만들어 저장본과 비교하기(회귀 확인)

## 다룰 소스코드

앱 저장소(`math20261127`) 기준 경로입니다.

- `scripts/15_ebsi_figures.py` 의 `is_page_number`, `segment_bbox`, `crop`, `stack`, `process_pdf`
- `scripts/18_ebsi_solution_figures.py` 의 `process_pdf`
- `tools/review/oldfig.py`(옛 판 해설 그림 손으로 자르기)
- `scripts/19_check_storage.py` 의 `head`, `main`
- `app/images.py` 의 `_fetch`, `load_stack`, `app/engine.py` 의 `public_view`, `reveal`

## 1. 앱은 그림을 언제 보여 주는가

자르기 전에 **어디에 쓰는지**부터 봅니다. 학생에게 보내는 정보와 채점 뒤에 보내는 정보가 나뉘어 있습니다.

```python
# app/engine.py
PUBLIC_FIELDS = ("id", "qtype", "stem_md", "choices", "figure_description", "figure_path",
                 "figure_paths", "item_image_path", "show_item_image")     # 문제 그림·문항 이미지(정답 없음)

def reveal(q: dict) -> dict:
    """채점이 끝난 뒤에만 내보내는 정보."""
    return {"answer": q.get("answer"), "answer_display": q.get("answer_display"),
            "solution_md": q.get("solution_md") or None,
            "solution_ready": bool(q.get("solution_md")),
            "solution_figure_paths": list(q.get("solution_figure_paths") or [])}   # 해설 그림은 채점 뒤에만
```

해설 그림에는 답이 그려져 있는 경우가 많습니다. 그래서 해설 그림 경로는 `PUBLIC_FIELDS` 에 없고 `reveal` 에만 있습니다. 문제 화면은 이렇게 고릅니다.

```python
# app/main.py (발췌)
    # 보기가 그림이면 원본 문항 이미지(번호 있음), 아니면 그림, 그림이 없는 B등급이면 원본 문항 이미지 (app/images.py)
    paths, pic_label = question_picture_paths(v, info["choices"])
    pic = load_stack(paths)
    if pic is None and pic_label == "그림" and v.get("show_item_image") and v.get("item_image_path"):
        pic, pic_label = load_stack([v["item_image_path"]]), "원본 문항"     # 그림을 못 읽으면 원본으로 한 번 더
```

고르는 규칙은 `app/images.py` 의 `question_picture_paths` 에 있습니다.

```python
# app/images.py 의 question_picture_paths
def question_picture_paths(view: dict, choices) -> tuple[list, str]:
    """문제 풀기 화면에 보여 줄 (그림 경로 목록, 이름표)."""
    item = view.get("item_image_path") if view.get("show_item_image") else None
    if item and choices_are_pictures(choices):
        return [item], "원본 문항"                     # 보기 번호가 원본 이미지에만 있음
    if view.get("figure_paths"):
        return list(view["figure_paths"]), "그림"
    if item:
        return [item], "원본 문항"                     # 그림은 없지만 표·조립제법 등으로 원본이 필요한 문항(B등급)
    return [], ""
```

문제 그림이 먼저이고, 그림이 없는 B등급 문항은 문항 전체 이미지를 보여 줍니다. B등급은 표·조건 상자처럼 글로 옮기면 모양이 무너지는 문항입니다(등급 규칙은 14-6). 예외가 하나 있습니다. 보기 ①~⑤ 가 모두 그림이면 그림 조각에는 보기 번호가 없으므로, 번호가 있는 원본 문항 이미지를 먼저 보여 줍니다. 이 규칙은 12-14 에 더했습니다(16-7). 적재 파일에서 세어 보면 문항 전체 이미지가 실제로 화면에 나가는 문항은 고1 112, 고2 118, 고3 247개입니다(12-14 전에는 고1 110).

## 2. 좌표를 픽셀로: `crop`

PDF 좌표의 단위는 pt(1/72 인치)입니다. 쪽을 200dpi 로 그리면 1pt 가 200/72 ≈ 2.78 픽셀이 됩니다.

```python
# scripts/15_ebsi_figures.py
def crop(img, bbox, scale):
    x0, t, x1, b = bbox
    return img.crop((int(x0 * scale), int(t * scale), int(x1 * scale + 0.999), int(b * scale + 0.999)))
```

`scale = dpi / 72.0` 입니다. 왼쪽·위는 내림, 오른쪽·아래는 올림(`+ 0.999`)을 합니다. 그래야 경계에 걸친 픽셀 한 줄이 잘려 나가지 않습니다.

쪽 이미지는 큽니다. 고1 문제지 한 쪽(841×1190pt)을 200dpi 로 그리면 약 2336×3306 픽셀입니다. 그래서 `process_pdf` 는 쪽 이미지를 **하나만** 메모리에 둡니다.

```python
# scripts/15_ebsi_figures.py 의 process_pdf (발췌)
        def page_img(pno):
            if pno not in cache:
                cache.clear()                     # 쪽 이미지 하나만 메모리에
                cache[pno] = doc.pages[pno - 1].to_image(resolution=dpi).original.convert("RGB")
            return cache[pno]
```

문항은 번호 순서로 처리하고, 번호 순서는 대부분 쪽 순서와 같습니다. 그래서 쪽을 하나만 기억해도 같은 쪽을 다시 그리는 일이 거의 없습니다.

## 3. 문항 전체 조각: `segment_bbox`

14-2 에서 문항마다 **구간**(`regions`: 쪽·단·위·아래)을 기록했습니다. 그 구간을 그대로 자르면 빈 공간과 군더더기가 함께 들어갑니다. 그래서 구간 안의 **실제 내용**만 감싸는 상자를 다시 계산합니다.

```python
# scripts/15_ebsi_figures.py
def segment_bbox(page, reg, figs, boxes, item_chars=()):
    pno, col, cx0, cx1, y0, y1 = reg
    cs = [c for c in page.chars if c["text"].strip() and cx0 <= c["x0"] < cx1 and y0 <= c["top"] and c["bottom"] <= y1
          and not is_page_number(page, c)]
    keys = {(round(c["x0"], 2), round(c["top"], 2)) for c in cs}
    cs += [c for c in item_chars if c.get("page_number") == pno and cx0 <= c["x0"] < cx1
           and y0 - 24 <= c["top"] < y0 and (round(c["x0"], 2), round(c["top"], 2)) not in keys]
    keep, cut = [], None
    for ln in _lines(cs):
        txt = "".join(c["text"] for c in sorted(ln, key=lambda c: c["x0"])).replace(" ", "")
        if "단답형" in txt:
            continue
        if "확인사항" in txt:
            cut = min(c["top"] for c in ln) - 2
            continue
        keep += ln
    ...
    x0 = max(cx0, min(r[0] for r in rects) - PAD)
    x1 = min(cx1, max(r[2] for r in rects) + PAD)
    t = max(0.0, min(r[1] for r in rects) - PAD)
    b = min(float(page.height), max(r[3] for r in rects) + PAD)
```

하는 일을 차례로 보면 이렇습니다.

1. 구간 안의 글자를 모읍니다. 쪽 번호(`is_page_number`: 아래쪽 12% 안, 가운데 근처, 같은 높이에 숫자만 있는 줄)는 뺍니다.
2. 구간 **위로 24pt 까지** 삐져나온 이 문항의 글자도 넣습니다. Σ 의 위끝, 큰 분수의 분자처럼 번호보다 높이 올라간 글자가 잘리지 않게 하려는 것입니다.
3. 줄 단위로 보며 '단답형' 머리는 버리고, '※ 확인 사항' 상자가 나오면 그 위에서 끊습니다.
4. 남은 글자, 그림(이름표 포함), 상자(조건·표)의 범위를 모두 합친 뒤 둘레에 `PAD = 4pt` 여백을 줍니다. 단 경계(`cx0`, `cx1`) 밖으로는 나가지 않습니다.

한 문항이 단이나 쪽을 넘으면 구간이 둘 이상입니다. 구간마다 조각을 잘라 세로로 이어 붙입니다.

```python
# scripts/15_ebsi_figures.py
def stack(ims):
    from PIL import Image
    w = max(i.width for i in ims)
    h = sum(i.height for i in ims) + GAP_PX * (len(ims) - 1)
    out = Image.new("RGB", (w, h), "white")
    y = 0
    for i in ims:
        out.paste(i, (0, y))
        y += i.height + GAP_PX
    return out
```

앱의 `app/images.py` 의 `load_stack` 도 같은 방식(사이 16픽셀)으로 문제 그림 여러 장을 한 장으로 붙여 보여 줍니다.

### 3-1. 이 책을 쓰며 찾은 일: 다음 쪽 머리글이 붙은 조각

이 쪽을 쓰려고 저장된 결과(`data/ebsi/figures/*.jsonl`)를 세어 보았습니다. 조각이 둘 이상인 문항은 고1 0, 고2 1, 고3 72개였습니다. 고3 72개는 **모두 22번(42개)과 23번(30개)** 이었습니다. 22번은 공통과목의 마지막 문항이고, 23번은 선택과목 '확률과 통계'의 첫 문항입니다. 이미지를 열어 보니 이랬습니다.

> 2021년 4월 고3 22번 `q22.png` — 문제 본문과 조건 상자 아래에 **"제 2 교시"** 와 **"5지선다형"** 이 크게 붙어 있음.
> 같은 회차 23번 `q23.png` — 보기 줄 아래에 큰 숫자 **"9"** 가 붙어 있음.

둘째 조각에 들어 있는 글자를 73문항 모두 뽑아 보니 그 문항의 내용은 하나도 없었습니다.

| 둘째 조각의 글자 | 문항 |
|---|---|
| 제2교시 5지선다형 (앞에 '수학 영역(' 이 붙은 것 포함) | 고3 22번 42 |
| (확률과 통계) · 확률과 통계) 홀수형 | 고3 23번 24 |
| 쪽 번호 숫자 | 고3 23번 6 |
| 다음 문항(24번) 분수의 분자 "2" | 고2 2026년 6월 23번 1 |

원인은 고3 문제지의 모양입니다. 고3은 A4 판(595×841pt)이고, 선택과목이 시작하는 쪽(2021년 4월은 9쪽)에는 위쪽에 큰 머리글이 있습니다. 쪽 번호 "9"(22.5pt)는 **위쪽** 오른편에, "제2교시"(16.9pt)와 "5지선다형"은 왼쪽 단의 본문 영역 **안**에 있습니다. `segment_bbox` 는 '단답형' 과 '확인 사항' 줄만 빼고 이 머리글은 빼지 않습니다. `is_page_number` 도 아래쪽 12% 안의 숫자만 쪽 번호로 봅니다. 14-2 에서 문항 **글자**를 나눌 때는 이 머리글을 걸렀기 때문에 본문 텍스트는 깨끗했습니다. 그래서 이미지에만 남았습니다. 고2 1문항은 24번 분자(2절의 "위로 24pt" 규칙으로 24번 이미지에는 제대로 들어 있습니다)가 23번 구간에도 겹쳐 들어간 경우입니다.

얼마나 보이는지도 확인했습니다. 73문항 가운데 **31문항**(고3 22번 24, 23번 7)이 그림 없는 B등급이라, 이 이미지가 학생 화면에 '원본 문항'으로 그대로 나갑니다. 문제를 푸는 데 지장은 없지만, 단답형 22번 아래에 "5지선다형" 이 보이면 학생이 헷갈릴 수 있습니다.

고친다면 방법은 둘입니다. ① `segment_bbox` 에서 '교시'·'선다형'·'확률과 통계' 머리글 줄과 위쪽 쪽 번호를 빼고, ② 둘째 조각에 그 문항의 글자가 하나도 없으면 조각을 버립니다. 이 쪽을 쓰는 지금은 **코드를 고치지 않았습니다.** 고치면 이미지를 다시 만들어 Storage 에 다시 올려야 하기 때문입니다. 고칠지는 운영자가 정합니다.

## 4. 문제 그림 조각

그림과 이름표를 찾는 규칙은 14-2 의 5절(`find_figures`)과 **같은 함수**를 씁니다. 15번은 그 결과를 받아 자르기만 합니다.

```python
# scripts/15_ebsi_figures.py 의 process_pdf (발췌)
            for k, f in enumerate(fr["figures"], 1):
                bx = list(f["bbox"])
                if f.get("label_bbox"):
                    lb = f["label_bbox"]
                    bx = [min(bx[0], lb[0]), min(bx[1], lb[1]), max(bx[2], lb[2]), max(bx[3], lb[3])]
                page = doc.pages[f["page"] - 1]
                cb = [round(max(0.0, bx[0] - PAD), 2), round(max(0.0, bx[1] - PAD), 2),
                      round(min(float(page.width), bx[2] + PAD), 2), round(min(float(page.height), bx[3] + PAD), 2)]
                fp = odir / f"q{n:02d}_fig{k}.png"
                crop(page_img(f["page"]), cb, scale).save(fp, optimize=True)
```

그림 상자와 이름표 상자를 합친 범위를 자릅니다. 14-2 에서 본문에서 뺀 이름표("A", "O", "y = f(x)" 등)가 **그림 안에 함께** 들어가야 학생이 그림을 읽을 수 있기 때문입니다. 둘이 같은 규칙에서 나오므로, 본문에서 빠진 이름표는 반드시 그림 조각에 들어 있습니다.

메타 파일(`<회차>.jsonl`)에는 문항마다 이런 줄이 남습니다(2024년 3월 고1 14번).

```json
{"exam": "2024_03_hs1", "number": 14, "item_image": "2024_03_hs1/q14.png",
 "item_segments": [{"page": 5, "bbox": [424.7, 165.86, 755.82, 613.52]}], "dpi": 200, "has_figure": true,
 "figures": [{"path": "2024_03_hs1/q14_fig1.png", "page": 5, "bbox": [440.16, 212.55, 751.82, 532.81],
              "crop_bbox": [436.16, 208.55, 755.82, 536.81], "labels_kept_in_text": true}], "boxes": []}
```

`labels_kept_in_text: true` 는 14-2 의 말풍선 문항입니다. 그림 안의 글이 문제 조건이라 본문에도 남겼다는 표시입니다. 이런 그림은 고1 5개, 고3 26개입니다.

## 5. 해설 그림: 18번

해설 PDF 에는 문항 구간 정보가 없습니다. 그래서 18번은 그림을 먼저 찾고, 그 그림이 **몇 번 해설의 것인지**를 따로 정합니다.

```python
# scripts/18_ebsi_solution_figures.py 의 process_pdf (발췌)
        for pi, p in enumerate(pdf.pages):
            head = m13.header_bottom(p)
            imgs = []
            for im in p.images:
                if im["x1"] - im["x0"] <= 12 or im["bottom"] - im["top"] <= 12 or im["top"] < head - 2:
                    continue
                box = (im["x0"], im["top"], im["x1"], im["bottom"])
                hang = sum(1 for c in p.chars if m13._hangul(c["text"])
                           and m13._in_any((c["x0"] + c["x1"]) / 2, (c["top"] + c["bottom"]) / 2, [box]))
                if hang >= 4:
                    continue
                imgs.append({"x0": im["x0"], "top": im["top"], "x1": im["x1"], "bottom": im["bottom"]})
            ...
            groups = ck._clusters(imgs, gap=16)
            for g in groups:
                bx0, bt, bx1, bb = g[:4]
                col = m13.col_of(bx0 + 1, lefts)
                same =[s for s in starts if s["page"] == pi and s["col"] == col and s["top"] <= bt + 6]
                if same:
                    owner = same[-1]["n"]
                else:
                    prev = [s for s in starts if (s["page"], s["col"]) < (pi, col)]
                    if not prev:
                        continue
                    owner = prev[-1]["n"]
```

규칙은 넷입니다.

1. **작은 것과 머리글은 그림이 아니다.** 가로나 세로가 12pt 이하인 이미지와 머리글(`header_bottom`, 14-4) 위쪽 이미지는 버립니다.
2. **글이 든 이미지는 그림이 아니다.** 이미지 안에 한글이 4자 이상이면 본문 배경 상자로 보고 버립니다. 13번이 해설 글을 읽을 때와 같은 기준입니다.
3. **가까운 이미지는 한 그림이다.** 16pt 안에 붙은 이미지는 묶습니다(`_clusters`, 14-2 와 같은 함수).
4. **그림 위쪽의 마지막 문항이 주인이다.** 같은 단에서 그림보다 위에 있는 마지막 'N. [출제의도]' 의 N 이 주인입니다. 같은 단에 없으면 앞 단·앞 쪽의 마지막 문항입니다. 해설이 단을 넘어 이어질 때를 위한 규칙입니다.

고3 해설에는 미적분·기하 해설도 들어 있습니다. 이 앱은 확률과 통계만 쓰므로, 확률과 통계 다음 선택과목 머리글부터는 그림을 붙이지 않습니다(`cut_key`). 이름표는 문제 그림과 같은 `_figure_labels` 로 찾아 범위에 넣습니다.

### 5-1. 손으로 자른 그림과 "이전 실행 정리"

18번에는 실행할 때마다 지난 조각을 지우는 줄이 있습니다.

```python
# scripts/18_ebsi_solution_figures.py
        for old in odir.glob("s*_fig*.png"):     # 이전 실행의 해설 그림 조각 정리
            old.unlink()
```

규칙이 바뀌어 그림 수가 줄었을 때 옛 조각이 남지 않게 하려는 것입니다. 그런데 이 줄은 **사람이 만든 결과도 지웁니다.**

14-4 에서 말했듯 2021년·2023년 수능(11월) 고3 해설 PDF 는 한글 글꼴이 깨져 있습니다. 그래서 다른 판(OCR 판)을 썼는데, 그 판에서 18번이 자른 해설 그림은 수식 조각이나 미적분 30번 그림이었습니다. 옛 판은 그림이 벡터(선)로 그려져 있어 18번이 찾지 못합니다. 18번은 삽입 이미지만 보기 때문입니다. 그래서 이 두 회차의 해설 그림은 사람이 옛 판에서 **손으로** 잘랐습니다.

```text
# tools/review/oldfig.py 머리말
1) 격자 보기:  python tools/review/oldfig.py grid <pdf> <쪽(0부터)> <단 0|1> <출력.png>
   쪽을 배율 2 로 그려 왼쪽(0)/오른쪽(1) 단만 남기고 100px 격자·좌표를 그린다 (좌표는 단 이미지 기준).
2) 자르기:    python tools/review/oldfig.py crop <pdf> <쪽> <단> <x0> <y0> <x1> <y1> <exam> <번호> <k>
   단 이미지 좌표(배율 2) 그대로 잘라 data/ebsi/figures/<exam>/sNN_figK.png 로 저장(배율 3 으로 다시 그려 선명하게),
   data/ebsi/figures/<exam>_solution.jsonl 에 {"exam","number","figures":[...]} 를 추가·갱신한다.
```

격자 이미지에서 좌표를 읽은 뒤 `crop` 으로 자릅니다. 2021년 수능은 12·15·22(3장)·29번, 2023년 수능은 10·13·14(5장)·22(3장)번을 이렇게 잘랐습니다.

이 쪽을 쓰며 18번을 저장소 **밖** 폴더에 다시 돌려 보았습니다. 두 회차의 결과는 손으로 자른 것과 전혀 달랐습니다.

| 회차 | 손으로 자른 저장본 | 18번을 다시 돌린 결과 |
|---|---|---|
| 2021_11_hs3 | 4문항 6장 | 12문항 63장(30번에만 40장) |
| 2023_11_hs3 | 4문항 10장 | 11문항 23장 |

다시 돌린 쪽은 수식 조각과 미적분 그림입니다. 저장소 폴더에 그대로 돌렸다면 손으로 자른 16장이 지워지고 이 조각들로 바뀌었을 것입니다. 그래서 이 두 회차가 있는 폴더에는 18번을 다시 돌리지 않습니다. 고친 규칙을 시험할 때는 늘 다른 폴더에 만들어 비교합니다.

## 6. 결과

저장된 결과를 세면 이렇습니다(2026-12-14).

| 학년 | 문항 | 문항 전체 조각 | 그림 있는 문항(그림 수) | 상자 있는 문항 | 그림 있는 해설(그림 수) | 파일 합계 |
|---|---|---|---|---|---|---|
| 고1 | 840 | 840 | 189 (208) | 138 | 194 (323) | 1,371 |
| 고2 | 840 | 840 | 144 (145) | 145 | 159 (336) | 1,321 |
| 고3 | 1,260 | 1,260 | 240 (298) | 316 | 327 (477) | 2,035 |

파일 합계 = 문항 전체 조각 + 문제 그림 + 해설 그림입니다(고3: 1,260 + 298 + 477 = 2,035). 이 숫자는 7절에서 Storage 를 확인할 때 다시 나옵니다.

> 이 표는 아래 6-1 의 해설 그림 11장을 반영하기 **전**에 센 것입니다. 반영한 뒤(1권 실습 압축파일 12-15 판)에는 고3 해설 그림이 488장(그림 있는 해설은 327문항 그대로), 파일 합계가 **2,046**(1,260 + 298 + 488)입니다. 고1·고2 는 같습니다.

### 6-1. 다시 만들어 저장본과 비교하기

규칙이 그동안 바뀌었다면 지금 코드로 만든 결과가 저장본과 다를 수 있습니다. 2026-12-14 에 15·18번을 세 학년 모두 저장소 밖 폴더에 다시 만들고, 메타 파일과 PNG 를 바이트 단위로 비교했습니다.

| 학년 | 문제 쪽(15번) | 해설 쪽(18번) |
|---|---|---|
| 고1 | 문항 전체 조각 15장만 다름(위 경계가 0.5~4pt 올라감) | 같음 |
| 고2 | 1,321장 모두 같음 | 같음 |
| 고3 | 같음 | 2021·2023 수능 2회차(5-1절) 말고도 **7회차에서 11장이 더 나옴** |

고1 의 15장은 3절의 "구간 위로 24pt" 규칙이 고1 그림을 만든 뒤에 들어와서 생긴 차이입니다. 옛 조각과 새 조각을 겹쳐 보니 위쪽 여백이 몇 픽셀 늘었을 뿐, 잘린 글자는 없었습니다. 그래서 저장본을 그대로 둡니다.

고3 의 11장은 달랐습니다. 열어 보니 모두 **진짜 해설 그래프**였습니다(2021년 9월 14번 두 장, 2024년 6월 20·21번 세 장 등). 11장 모두 쪽 맨 위(87~108pt)에 있었습니다. 원인은 14-4 6절의 그 규칙 변경입니다. 13번의 `header_bottom` 이 A4 쪽 머리글 경계를 115pt 에서 85pt 로 내리면서 해설 글은 첫 줄이 되살아났습니다. 그런데 같은 함수를 쓰는 18번은 그 뒤에 다시 돌리지 않았습니다. 그래서 쪽 맨 위의 그림이 "머리글 위쪽"으로 버려진 채 남아 있었습니다. 지금 학생은 이 7회차 9문항의 해설에서 그래프 일부를 보지 못합니다.

반영하려면 2024년 6월처럼 새 그림이 중간에 끼어 번호가 밀리는 파일(4장)까지 함께 바꿔야 합니다. 손으로 자른 두 회차는 건드리면 안 되므로, 7회차만 골라 옮기고 → 17번으로 적재 파일을 다시 만들고 → 운영자가 그림 15장을 Storage 에 올리고 06 으로 다시 적재해야 합니다. 같은 날 이 순서대로 반영했습니다. ① 7회차의 해설 그림과 `_solution.jsonl` 만 저장소로 옮기고(옛 파일은 `data/ebsi/_bak/` 에 백업), ② `regress.py` 로 세 학년 텍스트가 그대로인지 확인한 뒤(`바뀐 문항 0`) `install.py` 를 실행하고, ③ `17 --grade 3` 으로 적재 파일을 다시 만들었습니다. 옛 적재 파일과 비교하니 1,260행 중 바뀐 곳은 해설 그림 경로 9문항과, 14-4 에서 다시 대조한 고3 4문항의 `visual_check`(stale → verified)뿐이었습니다. 이 13행만 갱신 파일로 뽑아 운영자가 그림 15장과 함께 올립니다.

```powershell
python scripts\06_load_supabase.py --file data\ebsi\load\ebsi_h3_update_20261214.jsonl --refresh --dry-run
# 읽음: 적재 대상 13개 / 제외 0개 / 파일 안 중복 0개
```

`--refresh` 는 `source_meta` 를 함께 보내므로 해설 그림 경로가 갱신됩니다. 해설 글은 바뀌지 않았으므로 `--with-solution` 은 붙이지 않습니다.

14-4 의 `stale` 은 해설 **글**이 바뀐 것을 잡아냈지만, 같은 규칙 변경이 **그림**에 준 영향은 아무도 알려 주지 않았습니다. 규칙을 바꾸면 그 함수를 쓰는 모든 스크립트를 다시 돌려 비교해야 합니다.

## 7. Storage 에 올리기와 확인

### 7-1. 경로 규칙

DB 에는 그림 자체가 아니라 **Storage 안의 상대 경로**만 들어갑니다. 14-6 의 17번이 이렇게 만듭니다.

```python
# scripts/17_ebsi_build_load.py (발췌)
    a.storage_prefix = a.storage_prefix or f"ebsi/h{a.grade}"
            fig_paths = [f"{a.storage_prefix}/{p}" for p in (x["path"] for x in f.get("figures", []))]
            item_img = f"{a.storage_prefix}/{f['item_image']}" if f.get("item_image") else None
```

`x["path"]` 는 메타 파일의 `2024_03_hs1/q14_fig1.png` 입니다. 그래서 DB 에는 `ebsi/h1/2024_03_hs1/q14_fig1.png` 가 들어갑니다. 규칙은 하나입니다. **내 PC 의 `data/ebsi/figures/<회차>_hsN/` 폴더를 버킷 `figures` 의 `ebsi/hN/` 아래에 폴더째 올린다.**

| 내 PC | Storage(버킷 `figures`) |
|---|---|
| `data\ebsi\figures\2024_03_hs1\q14_fig1.png` | `ebsi/h1/2024_03_hs1/q14_fig1.png` |
| `data\ebsi\figures\2024_03_hs3\q01.png` | `ebsi/h3/2024_03_hs3/q01.png` |

업로드는 운영자가 Supabase 대시보드의 Storage 화면에서 직접 합니다. 버킷은 Public 이어야 합니다. 메타 파일(`*.jsonl`)은 올리지 않습니다. 17번이 읽어 경로만 DB 에 넣습니다.

### 7-2. 올라갔는지 확인: 19번

수천 장을 눈으로 확인할 수는 없습니다. 19번은 내 PC 의 파일 목록으로 주소를 만들고, 그 주소가 열리는지 `HEAD` 요청으로만 묻습니다. 아무것도 쓰지 않습니다.

```python
# scripts/19_check_storage.py (발췌)
def head(url: str) -> int:
    req = urllib.request.Request(url, method="HEAD")
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception:
        return -1
...
    files = sorted(p for p in a.dir.glob(f"*_hs{a.grade}/*.png"))
    rels = [f"ebsi/h{a.grade}/{p.parent.name}/{p.name}" for p in files]
    with ThreadPoolExecutor(max_workers=16) as ex:
        codes = list(ex.map(lambda r: head(f"{base}/{r}"), rels))
    bad = [(r, c) for r, c in zip(rels, codes) if c != 200]
```

`HEAD` 는 파일 내용 없이 "있는지"만 묻는 요청이라 빠릅니다. 16개씩 동시에 묻습니다. 공개 버킷 주소만 쓰므로 비밀 키가 필요 없습니다. 06 적재 때 설정한 `SUPABASE_URL` 만 있으면 됩니다. 컴퓨터를 다시 켜서 이 값이 없으면 `[중단] 환경변수 SUPABASE_URL (또는 FIGURE_BASE_URL) 을 먼저 설정하세요.` 가 나옵니다. 다시 설정하고 돌리면 됩니다.

2026-12-14 에 고3 그림을 올린 뒤 실제로 돌린 결과입니다(주소는 가렸습니다).

```text
확인할 파일 2035개 (회차 폴더 42개)
정상 2035개 / 문제 0개
모두 정상입니다. FIGURE_BASE_URL = https://〈프로젝트주소〉.supabase.co/storage/v1/object/public/figures
```

6절의 고3 파일 합계 2,035 와 같습니다. 해설 그림 11장을 올린 뒤에는 `정상 2046개` 가 나옵니다(16-3·16-5 의 "19 --grade 3 → 정상 2046"). 문제가 있으면 폴더별로 몇 개가 없는지와 응답 코드를 보여 줍니다. **400·404 는 파일이 없음**(업로드 누락이나 경로가 다름), **403 은 버킷이 Public 이 아님**입니다. Supabase Storage 는 없는 파일에 404 가 아니라 400 을 돌려줍니다.

마지막 줄의 주소가 앱(Space)의 변수 `FIGURE_BASE_URL` 에 넣을 값입니다.

### 7-3. 앱이 그림을 읽는 곳: `app/images.py`

```python
# app/images.py (발췌)
LOCAL_MAP = {"ebsi/h1/": ROOT / "data" / "ebsi" / "figures",
             "aihub/b/": ROOT / "data" / "aihub_normalized" / "figures"}

def _fetch(path: str):
    from PIL import Image
    base = _base_url()
    if base:
        req = urllib.request.Request(f"{base}/{path}", headers=UA)
        with urllib.request.urlopen(req, timeout=15) as r:
            return Image.open(io.BytesIO(r.read())).convert("RGB")
    for prefix, folder in LOCAL_MAP.items():
        if path.startswith(prefix):
            f = folder / path[len(prefix):]
            if f.is_file():
                return Image.open(f).convert("RGB")
    raise FileNotFoundError(path)
```

`FIGURE_BASE_URL` 이 있으면 Storage 에서, 없으면 내 PC 폴더에서 읽습니다. 이 쪽을 쓰며 확인해 보니 `LOCAL_MAP` 에는 **`ebsi/h1/` 만** 있습니다. 그래서 `FIGURE_BASE_URL` 없이 내 PC 에서 앱을 띄우면 고2·고3 그림은 열리지 않습니다.

```text
ebsi/h1/2024_03_hs1/q01.png -> (853, 134)
[그림 실패] ebsi/h2/2024_03_hs2/q01.png: FileNotFoundError ebsi/h2/2024_03_hs2/q01.png
[그림 실패] ebsi/h3/2024_03_hs3/q01.png: FileNotFoundError ebsi/h3/2024_03_hs3/q01.png
```

고1 만 있던 때에 만든 표가 그대로 남은 것입니다. 운영 서버는 `FIGURE_BASE_URL` 로 Storage 에서 읽으므로 학생 화면에는 영향이 없습니다. 내 PC 에서 고2·고3 그림까지 보려면 `FIGURE_BASE_URL` 을 설정하고 띄우면 됩니다. 표에 `ebsi/h2/`·`ebsi/h3/` 를 더하는 일은 코드 변경이라 아직 하지 않았습니다.

## 핵심 설명

- **좌표 × (dpi/72) = 픽셀.** 자르기는 계산이 전부입니다. 경계는 바깥쪽으로 올림해서 한 줄도 잃지 않습니다.
- **본문에서 뺀 것은 그림에 넣는다.** 이름표는 14-2 와 같은 함수로 찾으므로, 본문에서 빠진 이름표는 반드시 그림 조각에 들어 있습니다.
- **해설 그림은 채점 뒤에만.** `public_view` 와 `reveal` 을 나눠, 답이 보이는 그림이 먼저 나가지 않게 합니다.
- **주인을 정하는 규칙은 하나로.** 해설 그림의 문항 번호는 13번이 해설을 나눌 때와 같은 규칙으로 정합니다.
- **사람이 만든 결과는 프로그램이 지울 수 있다.** "이전 실행 정리"는 편리하지만, 손으로 자른 조각이 있는 폴더에서는 위험합니다. 다시 돌릴 때는 다른 폴더에 만들어 비교합니다.
- **올렸으면 기계로 확인한다.** 19번은 파일 목록에서 주소를 만들어 `HEAD` 로 묻습니다. 6절의 파일 합계와 19번의 '정상' 수가 같으면 끝입니다.
- **규칙을 바꾸면 그 함수를 쓰는 곳을 모두 다시 돌린다.** `header_bottom` 하나를 고쳐 해설 글은 좋아졌지만, 같은 함수를 쓰는 18번을 다시 돌리지 않아 해설 그래프 11장이 빠진 채 남았습니다.
- **이미지도 눈으로 한 번 훑는다.** 본문 텍스트를 다듬은 규칙(머리글 거르기)이 이미지 자르기에는 들어가지 않아, 31문항의 원본 문항 이미지에 군더더기가 남았습니다.

## 직접 해 보기

14-1 에서 이름을 정리한 문제지·해설지로 한 회차만 해 봅니다. 결과는 저장소가 아닌 `D:\연습\figures` 에 만듭니다.

```powershell
cd D:\math2026113-_pdf\math20261127
python scripts\15_ebsi_figures.py --pdf data\ebsi\h1\2024_03_hs1_problem.pdf --out D:\연습\figures
python scripts\18_ebsi_solution_figures.py --pdf data\ebsi\h1\2024_03_hs1_solution.pdf --out D:\연습\figures
explorer D:\연습\figures\2024_03_hs1
```

출력은 이렇게 나옵니다(2026-12-14 실행).

```text
2024_03_hs1: 문항 30, 그림 있는 문항 17 (그림 23개)

전체 30문항: 그림 있는 문항 17 (그림 23개), 상자(조건·표 등) 있는 문항 4, 조각 없음 0
2024_03_hs1: 그림 있는 해설 14문항 (그림 18개)

전체: 그림 있는 해설 14문항, 그림 18개
```

폴더에는 `q01.png` ~ `q30.png` 30장, `q04_fig1.png` 같은 문제 그림 23장, `s09_fig1.png` 같은 해설 그림 18장이 생깁니다.

1. `q14.png` 와 `q14_fig1.png` 를 열어 보세요. 말풍선 안의 문제 조건이 그림에 들어 있습니다.
2. `q18_fig1.png` ~ `q18_fig5.png` 를 열어 보세요. 한 문항에 그림이 다섯 개인 경우입니다. 앱에서는 `load_stack` 이 세로로 이어 붙여 한 장으로 보여 줍니다.
3. `D:\연습\figures\2024_03_hs1.jsonl` 에서 상자가 있는 문항(`"boxes"` 가 빈 목록이 아닌 줄)을 찾고, 그 문항의 `qNN.png` 에 표·조건 상자가 들어 있는지 보세요. 이 회차는 5·11·15·20번입니다.
4. (더 해 보기) 15번을 `--dpi 100 --out D:\연습\f100` 으로 다시 돌려 `q14_fig1.png` 의 크기를 비교해 보세요. 200dpi 는 889×913, 100dpi 는 445×457 픽셀로 절반쯤이 됩니다. 앱은 휴대폰 화면에서도 수식의 작은 첨자가 읽히도록 200dpi 를 씁니다.

> 18번은 `--out` 폴더의 회차 폴더에서 `s*_fig*.png` 를 지우고 시작합니다. 연습은 꼭 저장소 밖 폴더(`D:\연습\figures`)에서 하세요. 저장소의 `data\ebsi\figures` 에 돌리면 5-1 절에서 손으로 자른 해설 그림이 지워질 수 있습니다.
