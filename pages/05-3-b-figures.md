B 등급은 "문제는 멀쩡하지만 그림이 있어야 풀 수 있는" 문항입니다. 3,967개로 A 다음으로 많습니다. 도형, 그래프, 통계 단원은 문항 대부분이 B 라서, B 없이는 그 단원 카드를 열 수 없었습니다.

예를 들어 중학교 단원 M17 은 A 문항이 6개뿐이었습니다. 단원 카드는 문항이 10개 이상이어야 열리므로(8-3) 학생에게 보이지 않았습니다. B 문항 20개를 더하자 26개가 되어 카드가 열렸습니다.

| 단원 | A | B 추가 | 합계 | 카드 |
|---|---|---|---|---|
| M17 | 6 | 20 | 26 | 열림 |
| M33 | 2 | 5 | 7 | 아직 닫힘 → EBSi 4개를 더해 11개로 열림(14장) |

M33 처럼 B 를 더해도 모자라는 단원은 다른 출처로 채워야 합니다. 출처를 여럿 두는 이유입니다.

그림은 원천 이미지(`TS_`, `VS_` zip 의 PNG)에 있습니다. 이 쪽에서는 B 문항 중 쓸 만한 것을 고르고, 원천 이미지에서 **그림 부분만** 잘라 붙이는 22번 스크립트를 봅니다.

## 이 장에서 배울 것

- B 문항을 단원별로 골라 처리하기(`--units`)
- 뺄 문항의 기준과 사유 기록
- 21번의 규칙을 그대로 다시 쓰기
- 원천 이미지에서 '문항(이미지)' 상자만 잘라 내기, 정답이 찍힌 부분은 보이지 않게
- 그림 파일 이름과 Storage 경로 `aihub/b/`

## 1. 왜 통째로 보여 주지 않는가

가장 쉬운 방법은 원천 이미지를 통째로 학생에게 보여 주는 것입니다. 그러나 스크립트 맨 위 설명이 그럴 수 없는 이유를 적어 두었습니다.

```python
r"""AI Hub B 세트(그림이 꼭 필요한 문항) 중 카드가 비는 단원의 문항을 점검·그림을 잘라 적재 파일로 만든다.
(비용·외부 쓰기 없음. 원본 이미지 zip 을 읽기만 함)
...
왜 따로 하나
    B 세트는 문제에 그림이 있어야 풀리는데(needs_figure) 그림 파일이 없어서 DB 에 넣지 않았던 문항이다.
    원본 문항 이미지(TS_/VS_*.zip 의 PNG)에서 라벨의 그림 상자('문항(이미지)' bbox)만 잘라 붙인다.
    원본 이미지 아래쪽에는 정답·해설이 함께 찍혀 있으므로 문항 이미지를 통째로 보여 주지 않는다.
...
"""
```

원천 이미지는 교재 한 문항을 통째로 찍은 것이라 **아래쪽에 정답과 해설까지** 들어 있습니다. 통째로 보여 주면 학생이 문제를 풀기 전에 답을 봅니다. 그래서 라벨에 적힌 그림 상자의 좌표(03-3 의 `Type_value`)로 그림 부분만 잘라 냅니다. 지문과 보기는 지금처럼 글자로 보여 주고, 그림만 이미지로 붙입니다.

## 2. 어느 단원부터: --units

```python
UNITS = "M17,M22,M23,M24,M26,M33,U11,U19"
```

```powershell
python scripts\22_aihub_b_figures.py                 # 기본 8개 단원
python scripts\22_aihub_b_figures.py --units M17,M22  # 단원 바꾸기
python scripts\22_aihub_b_figures.py --units all      # 단원 제한 없음 (초등은 all)
```

**핵심 설명**

- **카드가 비는 단원부터** 했습니다. B 3,967개를 한 번에 모두 처리하면 점검할 양이 너무 많습니다. 4장의 `coverage_after.csv` 에서 A 만으로는 카드가 열리지 않거나 얇은 단원 8개를 골라 먼저 처리했습니다. 이 8개 단원의 B 1,170개 중 912개를 살렸습니다.
- **필요할 때 단원을 늘립니다.** 남은 B 는 `--units` 로 단원을 지정해 같은 과정을 거치면 됩니다. 초등을 추가할 때는 `--units all` 로 전체를 처리했습니다(7-5).

## 3. 뺄 문항 고르기

```python
SKIP_FLAGS = {"choices_are_figures": "보기가 그림", "mc_without_choices": "객관식인데 보기 없음",
              "multi_answer": "답 여러 개", "solution_missing": "해설 없음", "solution_broken": "해설 깨짐"}
```

```python
        why = o.get("exclude")
        boxes = m.get("figure_boxes") or []
        if not why:
            # 초등(--strict)은 '보기 상자 없는 객관식'(정답이 ㉠·낱말인 고르기 문항)을 주관식으로 살린다. 대신 S1~S4 점검을 받음
            skip = {k: v for k, v in SKIP_FLAGS.items() if not (a.strict and k == "mc_without_choices")}
            why = next((skip[f] for f in m.get("flags", []) if f in skip), None)
        if not why and (not boxes or any(b.get("class") != "문항(이미지)" for b in boxes)):
            why = "그림 상자가 문제 쪽이 아님(정답·보기 그림)" if boxes else "그림 상자 없음"
        if not why and not o.get("include"):
            why = apply_rules(r, o, cnt, a.strict)
        if not why and r["qtype"] == "multiple_choice":
            ch = r.get("choices") or []
            ans = [x for x in str(r.get("answer")).split(",") if x.strip()]
            if len(ch) != 5 or [c.strip()[:1] for c in ch] != list(fix21.C[:5]):
                why = "객관식 보기가 (1)~(5) 다섯 개가 아님"
            elif not ans or any(not x.strip().isdigit() or not 1 <= int(x) <= 5 for x in ans):
                why = "객관식 정답 번호가 1~5 가 아님"
        if not why and not (r.get("solution_md") or "").strip():
            why = "해설 없음"
```

**핵심 설명**

검사를 가벼운 것부터 차례로 하고, 하나라도 걸리면 그 사유로 뺍니다.

1. 손 보정에서 `exclude` 로 뺀 문항
2. 4장에서 붙인 표시: 보기가 그림, 답 여러 개, 해설 없음·깨짐
3. **그림 상자가 문제 쪽이 아님**: 그림이 정답이나 보기 쪽에 있으면, 잘라 붙여도 그림에 답이 드러나거나 보기를 글자로 보여 줄 수 없습니다.
4. 21번 규칙을 적용하고 나서 빠지는 것(R3 정답 못 맞춤, R4 답 묶음)
5. 객관식 보기가 ①~⑤ 다섯 개가 아니거나 정답 번호가 1~5 가 아님
6. 해설이 없음

A 보정(21번)보다 기준이 엄격합니다. 특히 **해설이 없는 B 문항은 모두 뺐습니다.** A 문항은 해설을 새로 써서 채웠지만, 그림 문항은 그림을 보지 않고 해설을 쓰기 어렵고 검증하기도 어렵기 때문입니다.

실제 출력의 빠진 사유입니다.

```
남김 912 / 뺌 258
빠진 사유: {'R4 소문항 여러 개의 답이 한 칸에 있음': 82, '해설 없음': 80, '해설 깨짐': 28, '답 여러 개': 15,
           '보기가 그림': 12, '객관식인데 보기 없음': 10, '그림 상자 좌표 오류': 7,
           '정답(140°)과 해설(110°)이 다르고 그림 없이 가릴 수 없음': 1, '표 완성형': 1, ...}
```

긴 문장으로 된 사유들은 손 보정(`aihub_b_ov1.py`)에서 사람이 판단해 적은 것입니다.

## 4. 21번의 규칙을 그대로

```python
_spec = importlib.util.spec_from_file_location("fix21", ROOT / "scripts/21_aihub_fix.py")
fix21 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(fix21)
```

```python
def apply_rules(r: dict, o: dict, cnt: Counter, strict: bool = False) -> str | None:
    """21_aihub_fix.py 와 같은 순서로 규칙을 적용. 빼야 하면 사유를 돌려준다.
    strict(초등): 21 --strict 와 같은 원본 번호 제거·R7 기호 정답·S1~S4 점검까지."""
    C = fix21.C
    conv = fix21.rule_sa_to_mc(r)
    if conv == "nomatch":
        return "R3 보기형 주관식인데 정답을 보기 번호로 맞추지 못함"
    ...
    lab = fix21.rule_answer_label(r)
    ...
        new = fix21.safe_sub_label(r["stem_md"])
    ...
    newc = fix21.rule_choices(r)
    ...
```

**핵심 설명**

- **규칙을 복사하지 않고 21번 파일을 불러와 씁니다.** 21번의 규칙을 고치면 22번에도 자동으로 반영됩니다. 규칙을 두 곳에 복사해 두면 한쪽만 고치는 실수가 반드시 생깁니다.
- 파일 이름이 숫자로 시작해(`21_aihub_fix.py`) 보통의 `import` 로는 불러올 수 없습니다. 그래서 `importlib` 로 경로를 지정해 불러옵니다.
- 손 보정 파일은 따로입니다(`aihub_b_overrides.jsonl`). 형식은 A 와 같습니다.

## 5. 그림 잘라 내기

```python
        from PIL import Image
        z = open_zip((m.get("zip") or "").replace("TL_", "TS_").replace("VL_", "VS_"), zips)
        if z is None:
            raise SystemExit(f"원본 zip 없음: {m.get('zip')}")
        im = Image.open(io.BytesIO(z.read((m.get("json") or "").replace(".json", ".png")))).convert("RGB")
        crops, pad = [], 4
        for b in boxes:
            x1, y1, x2, y2 = b["bbox"]
            box = (max(0, int(x1) - pad), max(0, int(y1) - pad), min(im.width, int(x2) + pad), min(im.height, int(y2) + pad))
            if box[2] - box[0] < 20 or box[3] - box[1] < 20:
                break
            crops.append(box)
        if len(crops) != len(boxes):
            excluded.append({"source_ref": r["source_ref"], "unit_id": r["unit_id"], "reason": "그림 상자 좌표 오류"})
            cnt["excluded"] += 1
            continue
        paths = []
        for k, box in enumerate(crops, 1):
            name = fig_name(r, k)
            if not (a.no_figures and (FIG_DIR / name).exists()):
                im.crop(box).save(FIG_DIR / name)
            paths.append(f"aihub/b/{name}")
        r["figure_paths"] = paths
        r["figure_path"] = paths[0]
```

```python
def fig_name(r: dict, k: int) -> str:
    num = re.search(r"(\d+)$", r["source_ref"]).group(1)
    return f"{r['grade_code']}_{num}_{k}.png"
```

**핵심 설명**

- **라벨 이름으로 원천 파일을 찾습니다.** 4장에서 문항마다 어느 zip 의 어느 JSON 에서 왔는지 `source_meta` 에 기록해 두었습니다. `VL_05…zip` 을 `VS_05…zip` 으로, `….json` 을 `….png` 로 바꾸면 짝이 되는 원천 이미지입니다(03-2 의 짝 규칙).
- **좌표 둘레에 4픽셀 여유(`pad`)** 를 둡니다. 라벨 좌표가 그림 가장자리에 딱 붙어 있어 선 끝이 잘리는 일을 막습니다. 그러면서도 `max(0, …)`, `min(im.width, …)` 로 이미지 밖으로 나가지 않게 합니다.
- **너무 작은 상자(20픽셀 미만)는 좌표 오류**로 봅니다. 상자 하나라도 이상하면 그 문항을 통째로 뺍니다. 그림 일부만 붙은 문항은 그림이 없는 것보다 더 혼란스럽습니다(7개).
- **그림 이름은 `학년_번호_순번.png`** 입니다. 예: `m2_000777_1.png`. 그림이 여러 개인 문항은 순번이 1, 2, 3 … 으로 붙습니다.
- **`--no-figures`** 는 이미 잘라 둔 그림을 다시 자르지 않습니다. 손 보정만 바꿔 다시 돌릴 때 시간을 아낍니다.

### 그림 경로와 Storage

문항에는 그림 파일 경로가 `aihub/b/m2_000777_1.png` 처럼 들어갑니다. 이 경로는 두 곳에서 같은 뜻으로 쓰입니다.

| 환경 | 그림을 읽는 곳 |
|---|---|
| test (내 PC) | `data/aihub_normalized/figures/` 폴더 |
| production | Supabase Storage 의 `figures` 버킷, `aihub/b/` 폴더 |

앱은 그림 주소 변수(`FIGURE_BASE_URL`)가 있으면 Storage 에서, 없으면 내 PC 폴더에서 읽습니다(9-3). 배포할 때는 잘라 낸 PNG 를 Storage 의 `aihub/b/` 에 올립니다(12-3). 스크립트 맨 위 설명에도 그 순서가 적혀 있습니다.

```python
DB 반영 (사용자가 직접)
    (1) Storage figures 버킷의 aihub/b/ 에 data/aihub_normalized/figures/*.png 업로드
    (2) python scripts\06_load_supabase.py --file data\aihub_normalized\aihub_B_sel.jsonl --dry-run  (새 문항만 추가, 해설 포함. 확인 뒤 --dry-run 빼고)
    주의: 이후 07_retire_missing.py 는 A·B 두 파일을 쉼표로 함께 줄 것 (B 만 빠지면 B 문항이 모두 퇴역됨)
```

**그림을 먼저 올리고 문항을 넣는** 순서가 중요합니다. 반대로 하면 문항은 있는데 그림이 없는 동안 학생 화면에 빈 그림이 나옵니다.

## 6. B 손 보정: 자동 점검에 걸린 문항을 하나씩

```python
r"""AI Hub B 세트(그림 문항) 손 보정 1차 (2026-12-03): 22_aihub_b_figures.py 가 고른 936개 중 자동 점검에 걸린 135개를 하나씩 판정.
정답·해설은 계산으로 확인. 그림 없이 정답/해설 중 어느 쪽이 맞는지 가릴 수 없는 것, 해설이 끊긴 것, 빈칸 여럿·표·목록형 답은 제외.
    python tools/review/aihub_b_ov1.py   (data/aihub_normalized/review/aihub_b_overrides.jsonl 을 새로 씀)
    python scripts/22_aihub_b_figures.py --no-figures"""
```

**핵심 설명**

- 처음 고른 936개 중 자동 점검에 걸린 135개를 사람이 하나씩 판정했습니다. 그 결과 912개가 남았습니다.
- **정답과 해설이 서로 다를 때**, A 문항이라면 계산해서 어느 쪽이 맞는지 가릴 수 있습니다. 그러나 그림 문항은 그림의 각도나 길이를 봐야 판단할 수 있는 경우가 많습니다. "정답(140°)과 해설(110°)이 다르고 그림 없이 가릴 수 없음" 같은 문항은 **뺐습니다.** 확신할 수 없으면 내지 않는다는 원칙입니다.
- 2차 보정(`aihub_b_ov2.py`)은 운영 중 오류 신고를 처리하며 더했습니다(13-1). 손 보정은 한 번으로 끝나지 않고, 학생이 쓰면서 계속 쌓입니다.

## 직접 해 보기

1. 결과를 다른 곳에 써서 실행하고, 단원별로 남은 문항 수를 봅니다. (`--no-figures` 를 빼면 그림을 새로 자릅니다. 처음이라면 빼고 실행합니다.)

```powershell
python scripts\22_aihub_b_figures.py --units M17 --out data\try\aihub_B_sel.jsonl
```

2. 잘라 낸 그림 하나를 열어, 정답이나 해설이 보이지 않는지 확인합니다.

```powershell
python -c "import json; r = json.loads(open(r'data\try\aihub_B_sel.jsonl', encoding='utf-8').readline()); print(r['source_ref'], r['figure_paths'])"
start data\aihub_normalized\figures\〈위에서 나온 파일 이름〉
```

3. 같은 문항의 원천 이미지를 zip 에서 꺼내 통째로 보고, 잘라 낸 그림과 비교해 봅니다. 원천 이미지 아래쪽에 정답·해설이 찍혀 있는 것을 확인할 수 있습니다.
