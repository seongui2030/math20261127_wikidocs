학생은 글자를 거의 치지 않고 카드를 눌러 문제까지 갑니다. 이 쪽은 `app/main.py` 가 화면 단계를 바꾸는 방법, 카드를 보이고 숨기는 방법, 버튼을 함수에 잇는 방법을 다룹니다.

## 이 장에서 배울 것

- 화면 단계(`view`)와 카드 보이기·숨기기
- 단원·난이도 고르기와 첫 문제 표시
- 제출·다음·건너뛰기 이벤트 연결
- 학생 한 명의 상태를 담는 `gr.State`

## 1. 한 학생의 상태: ctx

```python
with gr.Blocks(**_blocks_kwargs) as demo:
    ctx = gr.State({})
```

`gr.State` 는 **브라우저 탭마다 따로** 있는 값입니다. 학생 100명이 동시에 풀어도 서로의 상태가 섞이지 않습니다. 이 앱은 `ctx` 하나에 사전으로 모두 담습니다.

| 열쇠 | 값 |
|---|---|
| `uid`, `email`, `name`, `role`, `label` | 로그인한 사람 (`on_load` 에서 쿠키로 확인) |
| `area`, `unit` | 고른 영역·단원 |
| `st` | 지금 세션(`Tutor.start` 가 만든 사전: Session, 난수, 시작 시각) |
| `shown_qid` | 화면에 떠 있는 문항 id (오류 신고가 가리킬 문항) |
| `_intent_tutor` | '바로 찾기' 로 연 한 문제짜리 Tutor |

어느 Pool 로 풀지도 `ctx` 의 역할로 정합니다.

```python
def is_teacher(c) -> bool:
    """개발용(로그인 없음)은 교사 시험 모드. 정식 실행에서는 교사·관리자만."""
    return (not AUTH_ON) or (c or {}).get("role") in ("teacher", "admin")


def T(c) -> Tutor:
    return (c or {}).get("_intent_tutor") or TUTORS["teacher" if is_teacher(c) else "student"]
```

교사·관리자는 검수 전 문항까지 든 교사용 Pool 로, 학생은 학생용 Pool 로 풉니다(08-3).

## 2. 화면 단계 바꾸기: view

```python
STEPS = {"welcome": welcome_col, "area": area_col, "unit": unit_col, "level": level_col,
         "quiz": quiz_col, "summary": summary_col}


def view(step: str, area: str | None = None, **kw) -> dict:
    """어느 화면을 보여 줄지 + 바꿀 값들을 한 번에 돌려준다. (dict 로 돌려주면 적은 것만 바뀜. 모르는 step 이면 모두 숨김)"""
    out = {comp: _vis(name == step) for name, comp in STEPS.items()}
    out.update({g: _vis(step == "unit" and aid == area) for aid, g in unit_groups.items()})
    out[msg] = ""
    names = {"ctx": ctx, "who": who_md, "say": say, "msg": msg, "q_md": q_md, "radio": radio, "checks": checks,
             ...
             **{f"lv_{lv}": b for lv, b in level_btns.items()}}
    for k, v in kw.items():
        out[names[k]] = v
    return out
```

모든 이벤트 함수는 `view(...)` 가 만든 **사전**을 돌려줍니다.

- Gradio 는 이벤트 함수가 `{부품: 새 값}` 사전을 돌려주면 **적힌 부품만** 바꿉니다. 그래서 모든 버튼을 같은 출력 목록 `ALL` 에 연결해 두고, 함수마다 바꿀 것만 사전에 넣으면 됩니다.
- `step` 에 해당하는 Column 만 `visible=True`, 나머지는 `False` 입니다. 모르는 이름(예: `"none"`)을 주면 모두 숨겨, 로그인 안내 같은 말풍선만 남습니다.
- `**kw` 의 짧은 이름(`q_md=…`, `next=…`)을 실제 부품으로 바꿔 줍니다. 함수마다 긴 부품 이름을 쓰지 않아도 됩니다.

## 3. 카드 보이기: 문항이 있는 카드만

영역·단원 카드는 앱이 시작할 때 **한 번** 만들어집니다. 교사용 Pool 에서 열리는 단원(08-3 `usable_levels`)마다 버튼을 만듭니다.

```python
                    for u in _UNITS:
                        pool = TUTORS["teacher"].pool
                        if aid in u["areas"] and pool.usable_levels(u["id"], TUTORS["teacher"].rules):
                            c = pool.counts(u["id"])
                            label = u["name"] + (f"\n하 {c['low']}·중 {c['mid']}·상 {c['high']}" if not AUTH_ON else "")
                            unit_btns[(aid, u["id"])] = gr.Button(label, elem_classes="card")
```

학생은 학생용 Pool 로 풀기 때문에, 교사에게는 열리지만 학생에게는 열리지 않는 단원이 있을 수 있습니다(공개 문항이 10개 미만인 단원). 그래서 로그인할 때 **그 사람의 Pool 기준으로 다시** 보이기·숨기기를 정합니다.

```python
def card_visibility(c) -> dict:
    """이 사용자가 풀 수 있는 문제가 있는 영역·단원 카드만 보이게 한다. 보일 카드가 하나도 없으면 False 도 함께 돌려준다."""
    t = T(c)
    out, any_visible = {}, False
    usable = {u["id"]: bool(t.pool.usable_levels(u["id"], t.rules)) for u in _UNITS}
    for aid, b in area_btns.items():
        show = any(usable[u["id"]] for u in _UNITS if aid in u["areas"])
        out[b] = _vis(show)
        any_visible = any_visible or show
    for (aid, uid), b in unit_btns.items():
        out[b] = _vis(usable[uid])
    return out, any_visible
```

보일 카드가 하나도 없으면 학생에게 "아직 학생에게 공개된 문제가 없어요. 선생님이 준비하는 중이에요." 라고 안내합니다(`on_load`). 문항을 적재하고 공개하기 전의 첫 배포에서 학생이 빈 화면을 보지 않게 하기 위함입니다.

**Gradio 부품은 실행 중에 새로 만들 수 없습니다.** 그래서 "만들 때는 넉넉하게(교사 기준), 보일 때는 사람마다" 로 나눴습니다. 문항을 새로 적재해 단원이 늘면, 앱을 다시 시작해야 새 카드가 생기는 까닭도 이것입니다(12-5).

## 4. 고르기: pick_area → pick_unit → pick_level

```python
def pick_unit(uid, c):
    c = dict(c or {}, unit=uid)
    c.pop("_intent_tutor", None)
    t = T(c)
    n = t.pool.counts(uid)                           # 이 사용자에게 실제로 나오는 문항 수
    usable = set(t.pool.usable_levels(uid, t.rules))
    counts = f"하: {n['low']}, 중: {n['mid']}, 상: {n['high']}"
    vis = {f"lv_{lv}": _vis(lv in usable) for lv in LEVELS}
    return view("level", ctx=c, say=f"## {unit_name(uid)} \U0001F64C &nbsp; <small>{counts}</small>\n"
                                    "좋은 선택이야! 어느 난이도부터 시작해 볼까?", **vis)


def pick_level(lv, c):
    c = dict(c or {})
    if "unit" not in c:
        return go_welcome()
    c["st"] = T(c).start(c["unit"], LEVEL_KO[lv])
    return render_question(c)
```

- `c = dict(c or {}, unit=uid)` 처럼 **새 사전을 만들어** 돌려줍니다. 원래 사전을 고치지 않으므로, 함수가 중간에 실패해도 이전 상태가 망가지지 않습니다.
- 난이도 카드도 그 사람의 Pool 에서 열린 난이도만 보입니다. 문항이 없는 난이도 카드를 숨기면서, "고른 카드와 첫 문제 난이도가 다르다" 는 문제가 해결되었습니다(08-3 의 12-07 변경).
- `pick_level` 은 세션을 시작하고 바로 첫 문제를 그립니다.

## 5. 문제 그리기: render_question

```python
def render_question(c):
    t = T(c)
    st = c["st"]
    info = t.current(st)
    if info is None:
        t.save_log(st, who=c.get("name", "teacher"))
        md = format_summary_md(t.finish_summary(st), teacher=is_teacher(c))
        return view("summary", ctx=c, say=f"## 수고했어, {c.get('name', '친구')}! \U0001F389", summary=md)
    ...
    return view("quiz", ctx=c, say="", msg=note,
                ...
                radio=gr.update(choices=labels, value=None, visible=mc and not info["multi"]),
                checks=gr.update(choices=labels, value=[], visible=mc and info["multi"]),
                text=gr.update(value="", visible=not mc), pad=_vis(not mc), preview=gr.update(value="", visible=not mc),
                submit=gr.update(visible=True, interactive=True), result="", next=_vis(False), mentor=_vis(False))
```

- 더 낼 문제가 없으면(`info is None`) 요약을 저장하고 결과 화면으로 갑니다.
- 답 칸은 문제 종류에 따라 하나만 보입니다. 객관식 하나 고르기는 `gr.Radio`, 여러 개 고르기는 `gr.CheckboxGroup`, 주관식은 `gr.Textbox` 와 기호 입력판·미리보기입니다.
- 교사에게는 문제 제목 아래 `ID: …` 를 보여 줍니다. 오류를 발견했을 때 어느 문항인지 바로 말할 수 있게 하기 위함입니다.
- 시작 난이도가 옮겨졌으면(08-3 `start_moved`) 첫 문제에만 "'상' 난이도 문항이 없어 가까운 '중' 난이도로 시작해요." 같은 안내를 붙입니다.

## 6. 제출과 다음 문제

```python
def on_submit(radio_v, checks_v, text_v, c):
    ...
    resp = checks_v if info["multi"] else (radio_v if info["is_mc"] else (text_v or "").strip())
    if not resp:
        return {msg: "\u26a0\ufe0f 답을 먼저 입력하거나 선택하세요."}
    res = t.submit(c["st"], resp)
    t.log_answer(c["st"], res, who=c.get("name", "teacher"))
    if STORE is not None and c.get("role") == "student" and c.get("uid"):     # 교사·관리자의 시험 풀이는 통계에 넣지 않음
        e = c["st"]["session"].log[-1]
        STORE.log_answer(c["uid"], c["st"].get("sid", ""), c["st"]["session"].unit_id, e["qid"], e["phase"],
                         e["level"], e["correct"], res["done"])
    spic = load_stack(res["reveal"].get("solution_figure_paths"))
    out = {msg: "", submit_btn: gr.update(interactive=False), result_md: format_result_md(res),
           sol_img: gr.update(value=spic, visible=spic is not None),
           next_btn: gr.update(visible=True, value="결과 보기" if res["done"] else "다음 문제")}
    ...
```

- 빈 답은 채점하지 않고 알림만 띄웁니다. 실수로 누른 제출이 '오답' 으로 기록되지 않게 하기 위함입니다.
- 제출할 때마다 기록을 남깁니다. 로컬 파일(`data/sessions/날짜.answers.jsonl`)과, 정식 실행에서는 DB 입니다. **교사·관리자가 시험 삼아 푼 것은 DB 통계에 넣지 않습니다.**
- 제출 버튼은 잠그고(`interactive=False`) '다음 문제' 버튼을 보입니다. 마지막 문제면 버튼 글자가 '결과 보기' 입니다.
- 이 답으로 반복 오답이 되었으면 멘토 안내를 붙입니다(08-4, 2권 03장).

## 7. 버튼 연결

```python
with demo:  # 버튼 연결은 반드시 Blocks 안에서 해야 합니다
    demo.load(on_load, None, ALL)
    hello_btn.click(on_hello, [name_box, ctx], ALL)
    intent_query.submit(natural_start, [intent_query, ctx], ALL)   # 바로 찾기: Enter 또는 칸 안 '찾아서 시작' 버튼
    for _aid, _b in area_btns.items():
        _b.click(lambda c, a=_aid: pick_area(a, c), [ctx], ALL)
    for (_aid, _uid), _b in unit_btns.items():
        _b.click(lambda c, u=_uid: pick_unit(u, c), [ctx], ALL)
    for _lv, _b in level_btns.items():
        _b.click(lambda c, l=_lv: pick_level(l, c), [ctx], ALL)
    ...
    submit_btn.click(on_submit, [radio, checks, text, ctx], ALL)
    for _pb, _tok in pad_btns:
        _pb.click(lambda v, t=_tok: (v or "") + t, [text], [text])
    back_btn.click(lambda v: (v or "")[:-1], [text], [text])
    clear_btn.click(lambda v: "", [text], [text])
    text.change(answer_preview, [text], [preview_md])
    next_btn.click(on_next, [ctx], ALL)
    ...
    skip_btn.click(on_skip, [ctx], ALL)
    again_btn.click(on_again, [ctx], ALL)
```

- `버튼.click(함수, 입력 목록, 출력 목록)` 이 기본 모양입니다.
- **`lambda c, a=_aid: …` 의 `a=_aid` 가 중요합니다.** 반복문 안에서 `lambda c: pick_area(_aid, c)` 라고 쓰면 모든 버튼이 **마지막** `_aid` 를 가리킵니다(파이썬의 늦은 바인딩). 기본값 인자로 그때의 값을 붙잡아 두어야 버튼마다 자기 영역을 엽니다.
- 기호 입력판 버튼은 서버의 다른 상태를 건드리지 않고 답 칸 글자 끝에 기호만 붙입니다. `text.change` 가 그때마다 `answer_preview` 로 미리보기를 바꿉니다(08-2 `to_latex`).
- 운영 중에 "바로 찾기 입력칸에 글자가 안 쳐진다" 는 문제가 있었습니다. 입력칸이 이벤트의 출력 목록(`ALL`)에만 있고 어떤 이벤트의 입력도 아니어서 Gradio 가 읽기 전용으로 그렸기 때문이고, 커밋 `851d6bd` 에서 `interactive=True` 와 `intent_query.submit(...)` 연결로 고쳤습니다(`c0d931b`·`53044ed` 는 그 뒤 모양 변경). 찾아간 과정은 15-4 에 있습니다.

## 8. 건너뛰기

```python
def on_skip(c):
    if not c or "st" not in c:
        return go_welcome()
    if T(c).skip(c["st"]) is None:
        return {msg: "이미 답을 낸 문제는 건너뛸 수 없어요. '다음 문제'를 눌러 줘."}
    out = render_question(c)
    out[msg] = "\u23ed 신고한 문제는 건너뛰었어요. 다음 문제로 가자!"
    return out
```

'건너뛰기' 버튼은 **오류 신고를 보낸 뒤에만** 나타납니다(09-5). 건너뛴 문제는 기록 없이 넘어가고(`engine.skip_question`), 다시 나오지 않습니다. 아무 때나 건너뛸 수 있으면 어려운 문제를 피하는 데 쓰일 수 있어서, 신고와 묶었습니다.

## 핵심 설명

- **상태는 `gr.State` 하나에.** 학생마다 따로 있는 사전 하나에 로그인 정보·고른 단원·세션을 담고, 이벤트 함수는 새 사전을 만들어 돌려줍니다.
- **출력은 모두 `ALL`, 바꿀 것만 사전에.** 버튼마다 출력 목록을 따로 관리하지 않아도 되고, `view` 하나로 화면 단계를 바꿉니다.
- **카드는 만들 때 넉넉하게, 보일 때 사람마다.** Gradio 부품은 실행 중에 만들 수 없으므로, 교사 기준으로 모두 만들고 로그인할 때 그 사람의 Pool 로 숨깁니다.

## 직접 해 보기

1. 로그인 없이 앱을 띄우고(2권 02-1) 단원 카드를 눌러, 카드 글자의 `하 n·중 n·상 n` 과 난이도 화면 제목의 숫자가 같은지 확인해 보세요.
2. 7절의 `lambda c, a=_aid:` 에서 `a=_aid` 를 빼면 어떤 일이 생길지, 아래 짧은 코드로 늦은 바인딩을 확인해 보세요.

   ```powershell
   python -c "fs=[lambda: i for i in range(3)]; print([f() for f in fs]); gs=[lambda i=i: i for i in range(3)]; print([g() for g in gs])"
   ```

3. 교사 계정으로 문제를 푼 뒤 관리자 통계를 보면 그 풀이가 들어 있지 않습니다. 6절의 어느 줄 때문인지 찾아보세요.

## 2권에서 더 보기

- 2권 02-2 학생 화면: 카드로 풀기
- 2권 02-5 체험 모드는 어떻게 동작하나
