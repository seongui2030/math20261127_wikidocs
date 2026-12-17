16-5 의 리허설 C 에서 작업자가 찾은 결함을 실제로 고친 기록입니다. **리허설이 찾은 문제 → 범위 조사 → 계획서(세 가지 안 비교) → 승인 → 테스트 먼저 → 실패 확인 → 구현 → 전수 비교 → 실제 데이터 확인 → 기록**의 한 바퀴를 담았습니다. 앱 화면 코드를 고친 일이라 이 장의 다른 쪽보다 15-7 의 TDD 기록에 가깝습니다.

## 이 쪽에서 배울 것

- 결함 하나를 고치기 전에 **같은 모양의 결함이 몇 개인지** 먼저 세는 방법
- 고치는 방법이 여럿일 때 데이터·DB·앞으로의 작업에 미치는 영향으로 고르기
- 화면 코드에서 판단 부분을 **순수 함수**로 떼어 테스트하기
- "바뀌어야 할 것만 바뀌었는지"를 전체 데이터로 확인하기(전수 비교)
- 같은 결함이 앞으로 들어올 데이터에서 다시 생기지 않게 점검 도구에 알림 넣기

## 다룰 소스코드

- `app/images.py` — `choices_are_pictures`, `question_picture_paths` (추가, 약 25줄)
- `app/main.py` — `render_question` 의 그림 고르기 (3줄 교체)
- `tests/test_question_picture.py` — 16개 (새 파일)
- `tools/review/ebsi_add_check.py`, `tests/test_ebsi_add_check.py` — 알림 한 줄, 테스트 2개
- `tools/choice_figure_fix_plan.md` — 계획서

## 1. 결함 다시 보기

고1 `2023_03_hs1_q05` 는 "일일 최저 기온과 난방비의 상관관계를 나타낸 산점도로 가장 적절한 것은?" 이라는 문제입니다. 보기 ①~⑤ 가 모두 산점도 그림입니다. 원본 문항 이미지(`q05.png`)에는 문제 글과 번호 ①~⑤, 그림 다섯 개가 원래 배치대로 들어 있습니다.

그런데 문제 풀기 화면은 원본 이미지 대신 14-5 에서 잘라 낸 그림 조각 두 장을 이어 붙여 보여 주고 있었습니다.

| 그림 조각 | 들어 있는 것 | 번호 |
|---|---|---|
| `q05_fig1.png` | 왼쪽 단의 산점도 세 개 (①③⑤) | 없음 |
| `q05_fig2.png` | 오른쪽 단의 산점도 두 개 (②④) | 없음 |

학생 화면에는 번호 없는 산점도 다섯 개가 위에서부터 ①③⑤②④ 순서로 놓이고, 그 아래에 ①~⑤ 버튼이 있습니다. 어느 그림이 몇 번인지 알 수 없습니다. 정답 ②(음의 상관관계)는 위에서 네 번째 그림입니다.

보기 번호가 그림 조각에 없는 이유는 15번 스크립트(14-5)가 PDF 의 **삽입 이미지**만 그림으로 자르기 때문입니다. 번호 ①~⑤ 는 이미지가 아니라 글자입니다. 나란히 놓인 보기 그림은 단(왼쪽, 오른쪽)마다 하나로 묶입니다.

## 2. 같은 모양이 몇 개인가

고치기 전에 범위부터 셌습니다. q05 의 보기 글자를 보면 이렇습니다.

```text
['\u2460 ', '\u2461 ', '\u2462 ', '\u2463 ', '\u2464 ']          (적재 파일)
['', '', '', '', '']                    (중간 파일 data/ebsi/latex)
```

그래서 "보기가 있는데 모든 보기가 번호뿐인 문항"을 적재 파일 다섯 개 전체에서 찾았습니다.

```python
ch = r.get('choices') or []
if ch and all(re.sub(r'^[\u2460\u2461\u2462\u2463\u2464]\s*', '', c).strip() == '' for c in ch):
    hit.append(r['source_ref'])
```

```text
data/ebsi/load\ebsi_h1.jsonl 840 빈 보기 문항 2
   ('2020_03_hs1_q14', 3, True, True, 'B')
   ('2023_03_hs1_q05', 2, True, True, 'B')
data/ebsi/load\ebsi_h2.jsonl 840 빈 보기 문항 0
data/ebsi/load\ebsi_h3.jsonl 1260 빈 보기 문항 0
data/aihub_normalized/aihub_A_fixed.jsonl 5555 빈 보기 문항 0
data/aihub_normalized/aihub_B_sel.jsonl 912 빈 보기 문항 0
```

**한 문항이 더 있었습니다.** 고1 `2020_03_hs1_q14` 는 "두 직선 $y = ax + b$ 와 $y = c$ 를 보고 이차함수 $y = ax^2 + bx + c$ 의 그래프로 알맞은 것은?" 이라는 문제입니다. 문제 그림(직선 두 개) 다음에 ①③⑤ 그래프와 ②④ 그래프가 번호 없이 이어졌습니다. 보기 일부만 빈 문항은 하나도 없었습니다.

두 문항의 정답이 맞는지도 원본 이미지로 직접 풀어 확인했습니다.

- q05: 기온이 높을수록 난방비가 줄어든다 → 음의 상관관계 → ②. 저장된 정답 2 와 같습니다.
- q14: 직선 $y = ax + b$ 는 오른쪽 위로 올라가므로 $a > 0$, $y$ 절편이 음수이므로 $b < 0$, 직선 $y = c$ 는 $x$ 축 아래이므로 $c < 0$. 그러면 이차함수는 아래로 볼록이고, 꼭짓점의 $x$ 좌표 $-\frac{b}{2a} > 0$, $y$ 절편 $c < 0$ → ①. 저장된 정답 1 과 같습니다.

## 3. 원인: 화면마다 다른 규칙

그림을 고르는 코드는 두 군데에 있었습니다.

```python
# app/main.py — 문제 풀기 화면 (고치기 전)
    pic, pic_label = load_stack(v.get("figure_paths")), "그림"
    if pic is None and v.get("show_item_image") and v.get("item_image_path"):
        pic, pic_label = load_stack([v["item_image_path"]]), "원본 문항"
```

```python
# app/dashboards.py — 반복 오답 화면
        paths = v.get("figure_paths") or ([v["figure_path"]] if v.get("figure_path") else [])
        if v.get("show_item_image") and v.get("item_image_path"):
            paths = [v["item_image_path"]]
```

문제 풀기 화면은 **그림 조각이 있으면 그림 조각**을 보여 주고, 없을 때만 원본 이미지를 씁니다. 반복 오답 화면은 원본 이미지를 쓸 수 있으면 **언제나 원본 이미지**를 씁니다. 그래서 두 문항은 반복 오답 화면에서는 바르게, 문제 풀기 화면에서만 잘못 보였습니다.

## 4. 계획서: 세 가지 안

`tools/choice_figure_fix_plan.md` 에서 세 가지 고치는 방법을 비교했습니다.

| 안 | 내용 | DB·Storage | 앞으로 넣을 회차 | 위험 |
|---|---|---|---|---|
| **A** | 문제 풀기 화면 규칙에 한 줄: 보기가 모두 번호뿐이면 원본 문항 이미지 | 바꾸지 않음 | 자동 적용 | 작음 |
| B | 두 문항의 그림 목록을 비움 (17번 스크립트에 예외 목록) | `06 --refresh` | 회차마다 손으로 추가 | 고1 미반영 4행과 같은 파일이라 순서 관리 필요(16-3 R2) |
| C | 보기 그림을 번호까지 포함해 다시 자르기 (15번 스크립트) | Storage 다시 업로드 | 자동 | 큼. 2,940문항 그림 전체에 영향 |

A 를 추천했습니다. 데이터를 건드리지 않고, 16-2 의 `/ebsi-add` 로 들어올 새 회차에도 저절로 적용되며, 바뀌는 범위를 테스트로 정확히 묶을 수 있기 때문입니다.

두 화면의 규칙을 하나로 합치는 일은 범위에서 뺐습니다. 합치면 그림이 있는 B등급 문항 전체의 보이는 모양이 바뀌기 때문입니다. **고치는 범위는 결함만큼만** 잡습니다.

사람의 답은 이랬습니다.

```text
사람: A안으로 진생, 점검도두 알림도 넣어줘
```

## 5. 테스트 먼저

판단 부분을 화면 코드에서 떼어 `app/images.py` 의 함수 두 개로 만들기로 하고, 그 함수와 화면 연결을 시험하는 테스트 16개를 먼저 썼습니다.

### 5-1. 판단 함수 테스트

```python
BLANK = ["\u2460 ", "\u2461 ", "\u2462 ", "\u2463 ", "\u2464 "]
ITEM = "ebsi/h1/2023_03_hs1/q05.png"
FIGS = ["ebsi/h1/2023_03_hs1/q05_fig1.png", "ebsi/h1/2023_03_hs1/q05_fig2.png"]

    def test_q05_shape_uses_item_image(self):
        self.assertEqual(images.question_picture_paths(view(), BLANK), ([ITEM], "원본 문항"))

    def test_text_choices_keep_figures(self):                    # 지금 동작
        self.assertEqual(images.question_picture_paths(view(), ["\u2460 3", "\u2461 4"]), (FIGS, "그림"))

    def test_short_answer_keeps_figures(self):
        self.assertEqual(images.question_picture_paths(view(), []), (FIGS, "그림"))
```

새 규칙(q05·q14 모양)을 시험하는 테스트보다 **지금 동작이 그대로인지** 시험하는 테스트가 더 많습니다. 글자 보기, 일부만 빈 보기, 주관식(보기 없음), 원본 이미지 없음, 그림 없음, 아무것도 없음이 모두 들어 있습니다. 특히 주관식 테스트가 중요합니다. 보기 목록이 비어 있을 때 "모든 보기가 번호뿐"을 참으로 잘못 판단하면(파이썬의 `all([])` 는 `True`), 그림이 있는 주관식 문항 전체가 원본 이미지로 바뀝니다.

### 5-2. 화면 연결 테스트

판단 함수가 맞아도 화면 코드가 그 함수를 쓰지 않으면 소용없습니다. 그래서 진짜 `render_question` 을 부르고, 그림을 불러오는 `load_stack` 만 가짜로 바꿔 **어떤 경로로 불렸는지** 기록했습니다(15-7 에서 급식 API 를 가짜로 바꾼 것과 같은 방법).

```python
    def render(self, q, loader):
        tutor = Tutor(Pool([q]), UNITS, rules=Rules(min_pool=1))
        m.TUTORS["teacher"] = m.TUTORS["student"] = tutor
        c = {"uid": "s1", "role": "student", "name": "테스트", "unit": "M33", "st": tutor.start("M33", "중", seed=1)}
        calls = []

        def fake_load(paths):
            calls.append(list(paths or []))
            return loader(paths)
        with mock.patch.object(m, "load_stack", side_effect=fake_load):
            out = m.render_question(c)
        return out[m.q_img], calls

    def test_q05_shows_item_image(self):
        img, calls = self.render(question(), lambda p: "IMAGE")
        self.assertEqual(calls, [[ITEM]])
        self.assertEqual((img["value"], img["label"], img["visible"]), ("IMAGE", "원본 문항", True))
```

### 5-3. 먼저 돌려 실패 확인

```text
Ran 16 tests in 0.003s
FAILED (failures=1, errors=13)
```

13개는 함수가 아직 없어서 난 오류(ERROR)입니다. 눈여겨볼 것은 실패(FAIL) 1개입니다.

```text
FAIL: test_q05_shows_item_image
AssertionError: Lists differ: [['ebsi/h1/2023_03_hs1/q05_fig1.png', 'ebsi/h1/2023_03_hs1/q05_fig2.png']]
                           != [['ebsi/h1/2023_03_hs1/q05.png']]
```

고치기 전 화면 코드가 원본 이미지 대신 그림 조각 두 장을 불러온다는 것, 즉 **결함 그 자체**를 테스트가 재현했습니다. 같은 화면 테스트 가운데 "글자 보기면 그림 조각"과 "그림을 못 읽으면 원본으로 한 번 더"는 고치기 전에도 통과했습니다. 이 둘은 지켜야 할 지금 동작이기 때문입니다.

## 6. 구현

### 6-1. 판단 함수 (`app/images.py`)

```python
CIRCLED_ONLY = re.compile(r"^\s*[\u2460\u2461\u2462\u2463\u2464\u2465\u2466\u2467\u2468\u2469]?\s*$")


def choices_are_pictures(choices) -> bool:
    """보기가 있고, 모든 보기가 번호뿐(글자 없음)이면 True — 보기 자체가 그림인 문항."""
    return bool(choices) and all(CIRCLED_ONLY.match(str(c or "")) for c in choices)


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

- 정규식 `^\s*[\u2460…\u2469]?\s*$` 는 "빈칸, 번호 하나, 빈칸"만 있는 글자와 맞습니다. `'\u2460 '`, `'\u2460'`, `''` 가 모두 맞고, `'\u2460 3'` 은 맞지 않습니다.
- `bool(choices) and …` 가 5-1 절의 `all([])` 함정을 막습니다.
- 첫 `if` 한 줄이 새 규칙이고, 나머지 두 `if` 는 고치기 전 동작을 그대로 옮긴 것입니다.

### 6-2. 화면 코드 (`app/main.py`)

```python
    # 보기가 그림이면 원본 문항 이미지(번호 있음), 아니면 그림, 그림이 없는 B등급이면 원본 문항 이미지 (app/images.py)
    paths, pic_label = question_picture_paths(v, info["choices"])
    pic = load_stack(paths)
    if pic is None and pic_label == "그림" and v.get("show_item_image") and v.get("item_image_path"):
        pic, pic_label = load_stack([v["item_image_path"]]), "원본 문항"     # 그림을 못 읽으면 원본으로 한 번 더
```

세 줄이 네 줄이 됐습니다. 마지막 `if` 는 "그림 조각을 못 읽으면(Storage 오류 등, 15-1) 원본 이미지로 한 번 더 시도"하는 고치기 전 동작을 지킵니다.

```text
Ran 16 tests in 0.001s
OK
```

## 7. 점검 도구 알림

앞으로 `/ebsi-add` 로 새 회차를 넣을 때 이런 문항이 나오면, 앱은 이제 원본 이미지를 보여 줍니다. 그러니 **원본 이미지가 바르게 잘렸는지**(번호와 보기 그림이 모두 들어 있는지)가 중요해집니다. 그래서 16-2 의 점검 도구 `items` 에 알림 한 줄을 넣었습니다. 테스트 2개를 먼저 쓰고(1개 실패 확인) 구현했습니다.

```python
        pic = [int(r["number"]) for r in rows["latex"]
               if r.get("choices") and all(not str(c or "").strip() for c in r["choices"])]
        if pic:          # 앱은 이런 문항에 원본 문항 이미지를 보여 줌 (app/images.py)
            info.append(f"보기가 그림인 문항(보기 글자 없음): {pic} -> 원본 문항 이미지 qNN.png 에 번호 (1)~(5) 와 보기 그림이 모두 들어 있는지 확인")
```

알림은 막는 문제(`block`)가 아니라 참고(`info`)입니다. 원본 대조(16-2 5단계) 때 함께 보라는 뜻입니다.

```text
[2023_03_hs1 참고]
  - 보기가 그림인 문항(보기 글자 없음): [5] -> 원본 문항 이미지 qNN.png 에 번호 (1)~(5) 와 보기 그림이 모두 들어 있는지 확인
```

98회차 전체에서 이 알림은 `2020_03_hs1`(14번)과 `2023_03_hs1`(5번) 두 곳에만 나왔습니다. 2절에서 센 결과와 같습니다.

## 8. 바뀌어야 할 것만 바뀌었는가

테스트는 가짜 문항으로 규칙을 확인합니다. 진짜 9,407문항에서 **보이는 그림이 달라지는 문항이 정확히 두 개뿐인지**는 따로 확인해야 합니다. 고치기 전 규칙을 그대로 함수로 적고, 새 규칙과 나란히 돌렸습니다.

```python
def old(v):
    if v.get('figure_paths'): return list(v['figure_paths']), '그림'
    if v.get('show_item_image') and v.get('item_image_path'): return [v['item_image_path']], '원본 문항'
    return [], ''

for q in 모든_적재_파일의_행:
    v = public_view(_finish(q))       # 앱이 읽는 모양으로: source_meta 의 show_item_image 를 위로 올림(app/data_source.py)
    if images.question_picture_paths(v, v.get('choices') or []) != old(v):
        diff.append(q['source_ref'])
```

```text
전체 9407 바뀌는 문항 ['2020_03_hs1_q14', '2023_03_hs1_q05']
```

마지막으로 진짜 문항과 진짜 그림 파일로 문제 화면을 만들어, 원본 이미지가 그대로 나오는지 크기까지 비교했습니다.

```text
2023_03_hs1_q05 원본 문항 (908, 1187) 원본 (908, 1187)
2020_03_hs1_q14 원본 문항 (922, 1756) 원본 (922, 1756)
```

```text
Ran 541 tests in 17.356s
OK
```

전체 541개(이전 523 + 새 18)가 통과했습니다.

## 9. 결과와 남은 일

| 항목 | 결과 |
|---|---|
| 고친 문항 | 2개 (q05 산점도, q14 이차함수 그래프) |
| 바꾼 코드 | `app/images.py` 함수 2개, `app/main.py` 3줄 교체, 점검 도구 알림 한 줄 |
| 바꾸지 않은 것 | 데이터, 적재 파일, DB, Storage, `scripts/`, 반복 오답 화면 |
| 테스트 | 새 18개, 전체 541개 통과 |
| 사람이 할 일 | 커밋 → `deploy_hf.ps1` → 학생 계정으로 고1 M33(중) q05 확인 → 12-08 신고가 q05 로 확인되면 `/admin/reports` 수정 완료 |

DB 를 바꾸지 않았기 때문에 이 수정은 운영 비서의 미반영 목록(16-3)에 들어가지 않습니다. 배포만 하면 끝납니다. 고치는 방법을 고를 때 **"사람이 나중에 해야 할 일을 늘리지 않는 안"**을 고른 덕분입니다.

## 직접 해 보기

```powershell
cd D:\math2026113-_pdf\math20261127
$env:PYTHONIOENCODING = "utf-8"
python -m unittest tests.test_question_picture -v
python tools\review\ebsi_add_check.py items 2020_03_hs1
```

- `choices_are_pictures` 의 `bool(choices) and` 를 지우고 테스트를 돌려 보세요. 어떤 테스트가 실패하는지, 그 실패가 학생 화면에서는 어떤 모습일지 설명해 보세요. 확인한 뒤에는 원래대로 되돌립니다.
- 4절의 안 B 를 골랐다면, 16-3 의 운영 비서 규칙 가운데 어느 것이 작동했을까요?
