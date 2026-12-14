15-1~15-3 은 데이터가 학생에게 가는 길에서 생긴 일이었습니다. 이번에는 **화면** 입니다. 새로 만든 입력칸에 글자가 써지지 않았습니다. 코드에 오류도 없고 테스트도 모두 통과했는데, 학생은 그 칸을 쓸 수 없었습니다.

## 이 장에서 배울 것

- 증상: 학생 화면의 '자연어로 시작하기' 입력칸에 글자가 써지지 않음
- 원인: 이벤트의 **출력으로만** 쓰인 입력칸을 Gradio 가 읽기 전용(`disabled`)으로 그림
- 확인: 작은 실험 화면을 브라우저로 열어 네 가지 경우를 비교
- 해결: `interactive=True` 와 `intent_query.submit(natural_start, …)` 연결, 그리고 화면 설정을 읽는 테스트
- 교훈: 화면 요소를 만들었으면 '보이는지' 가 아니라 '쓸 수 있는지' 까지 테스트

## 다룰 소스코드

앱 저장소(`math20261127`) 기준 경로입니다. 버튼 연결 전체는 09-1 의 7절, 문장에서 단원·난이도를 찾는 `app/intent.py` 는 14-6 에서 다뤘습니다. 여기서는 입력칸 하나와 그 연결만 봅니다.

- `app/main.py` 의 `intent_query`, `ALL`, `intent_query.submit(natural_start, …)` — 입력칸과 연결
- `tests/test_main_intent.py` 의 `TestIntentInputWiring` — 화면 설정을 읽는 테스트

## 1. 증상

12-07 아침 커밋 `ba036bd` 에서 학생 첫 화면에 '자연어로 시작하기' 를 넣었습니다. "확률 문제를 풀고 싶어", "중학교 확률 하 단계부터" 처럼 적으면 단원·난이도를 찾아 바로 시작하는 기능입니다. 같은 날 사용자가 알려 왔습니다.

> 학생 화면에서 입력상자에 글자가 안 써진다.

| 확인 | 결과 |
|---|---|
| 입력칸이 보이나 | 보임(라벨·안내 글 모두) |
| 클릭하면 | 커서가 들어가지 않음, 글자가 안 써짐 |
| '찾아서 시작' 버튼 | 눌러도 아무 일 없음 |
| 전체 테스트 | 모두 통과 |
| Logs | 오류 없음 |

**오류가 하나도 없는** 고장입니다. 15-1 처럼 Logs 를 봐도 단서가 없습니다. 이런 고장은 "무엇이 있어야 하는데 없는가" 를 찾아야 합니다.

## 2. 원인 찾기: 있어야 할 것이 없다

`ba036bd` 의 `app/main.py` 를 보면 화면 요소와 검색 함수는 모두 있었습니다.

```python
# app/main.py (ba036bd)
        with gr.Row():
            intent_query = gr.Textbox(label="무엇을 공부하고 싶나요?", placeholder="풀고 싶은 단원이나 상황을 적어 주세요", scale=5)
            intent_btn = gr.Button("찾아서 시작", variant="primary", scale=1)
...
ALL = [ctx, who_md, say, msg, *STEPS.values(), intent_query, intent_md, *unit_groups.values(), ...
...
def natural_start(query, c):
```

없는 것은 **연결** 이었습니다. 맨 아래 `with demo:` 블록(09-1 7절)에 `intent_btn.click(...)` 도 `intent_query.submit(...)` 도 없었습니다. `natural_start` 는 만들어 놓고 아무도 부르지 않는 함수였습니다.

그런데 연결이 없으면 버튼이 안 눌리는 것은 이해가 되지만, **글자가 안 써지는 것** 은 왜일까요? 실마리는 `ALL` 에 있습니다. `ALL` 은 거의 모든 이벤트의 **출력 목록** 입니다. 화면을 바꿀 때 입력칸을 비우려고 `intent_query` 를 넣어 두었습니다. 그래서 이 입력칸은 이벤트의 **출력으로만** 쓰이고, 입력으로는 한 번도 쓰이지 않는 칸이 되었습니다.

Gradio 의 `Textbox` 설명에는 이렇게 적혀 있습니다.

```text
interactive: if True, will be rendered as an editable textbox; if False, editing will be disabled.
If not provided, this is inferred based on whether the component is used as an input or output.
```

`interactive` 를 주지 않으면, **입력으로 쓰이는지 출력으로 쓰이는지 보고 정한다** 는 뜻입니다. 출력으로만 쓰이는 칸은 "결과를 보여 주는 칸" 으로 보고 읽기 전용으로 그립니다.

12-07 의 `PROJECT_STATUS.md` 에는 원인을 이렇게 적었습니다(커밋 `e181a31`).

```text
1. **자연어로 시작하기 입력상자가 학생 화면에서 입력되지 않음** (사용자 보고, 원인 확인됨)
   - `app/main.py` 의 `intent_query`(입력상자)·`intent_btn`(찾아서 시작)이 어떤 이벤트에도 연결돼 있지 않음. `natural_start()` 함수는 있으나 호출되는 곳이 없음.
   - Gradio 는 출력으로만 쓰이는 입력상자를 읽기 전용으로 만든다(확인: `interactive=None`, 입력으로 받는 이벤트 0개, 버튼 이벤트 0개).
   - 수정 계획은 사용자 승인 대기 중.
```

원인을 확인하고 기록한 뒤, 고치기 전에 **승인을 받았습니다.** 앱 코드를 바꾸는 일이기 때문입니다.

## 3. 확인 실험: 네 가지 입력칸

"출력으로만 쓰이면 읽기 전용" 이 정말인지, 2026-12-14 에 저장소 밖에서 작은 화면을 만들어 확인했습니다(Gradio 6.32.0).

```python
# gr_serve.py (저장소 밖)
import gradio as gr
with gr.Blocks() as demo:
    a = gr.Textbox(label="A_none", elem_id="A")                            # 연결 없음
    b = gr.Textbox(label="B_outonly", elem_id="B")                         # 출력으로만
    c = gr.Textbox(label="C_input", elem_id="C")                           # 입력으로 연결
    d = gr.Textbox(label="D_out_true", elem_id="D", interactive=True)      # 출력으로만 + interactive=True
    btn = gr.Button("go")
    btn.click(lambda: ("", ""), None, [b, d])
    c.submit(lambda s: s, c, None)
demo.launch(server_port=7891)
```

먼저 같은 네 칸의 파이썬 쪽 설정(`get_config_file()` 의 `props`)을 읽어 보면 차이가 없습니다(라벨만 우리말로 바꾼 같은 실험 `gr_inter.py`).

```text
A 연결 없음                             interactive=None
B 출력으로만                             interactive=None
C 입력으로 연결                           interactive=None
D 출력으로만 + interactive=True          interactive=True
```

`None` 은 "아직 정하지 않음" 입니다. 실제로 읽기 전용인지는 **브라우저에서 화면을 그릴 때** 정해집니다. 그래서 크롬을 화면 없이(headless) 띄워 그려진 HTML 을 받았습니다.

```powershell
& "C:\Program Files\Google\Chrome\Application\chrome.exe" --headless=new --disable-gpu --virtual-time-budget=8000 --dump-dom http://127.0.0.1:7891/ > gr_dom.html
```

각 칸의 `<textarea>` 입니다(필요한 부분만).

```text
A <textarea data-testid="textbox" ... rows="1" class="...">
B <textarea data-testid="textbox" ... rows="1" disabled="" class="...">
C <textarea data-testid="textbox" ... rows="1" class="...">
D <textarea data-testid="textbox" ... rows="1" class="...">
```

| 칸 | 쓰임 | `interactive` | 브라우저 |
|---|---|---|---|
| A | 연결 없음 | 안 줌 | 쓸 수 있음 |
| B | **출력으로만** | 안 줌 | **`disabled`** |
| C | 입력으로 연결 | 안 줌 | 쓸 수 있음 |
| D | 출력으로만 | `True` | 쓸 수 있음 |

`ba036bd` 의 입력칸은 B 와 같았습니다. 두 가지를 더 알 수 있습니다.

- **연결이 아예 없는 칸(A)은 쓸 수 있습니다.** 그러니 "연결이 없어서" 가 아니라 "출력으로만 쓰여서" 가 정확한 원인입니다. `app/main.py` 의 주석은 "연결 없으면 Gradio 가 읽기 전용으로 그림" 이라고 줄여 적었는데, 이 실험으로 보면 "출력으로만 쓰이면" 이 맞습니다(앱 코드는 고치지 않았습니다).
- **입력으로 한 번만 연결해도(C) 쓸 수 있게 됩니다.** 그래서 `.submit` 연결만으로도 고쳐졌을 것입니다. `interactive=True` 는 연결이 나중에 바뀌어도 읽기 전용이 되지 않게 하는 **이중 안전장치** 입니다.

파이썬 설정만 보는 테스트로는 A·B·C 를 구분할 수 없습니다. 그래서 테스트는 '읽기 전용인가' 를 직접 보는 대신 **그렇게 되지 않을 조건 두 가지**(4절)를 봅니다.

## 4. 해결과 테스트

12-07 낮, 승인 뒤 커밋 `851d6bd` 에서 두 곳을 고쳤습니다.

```diff
# app/main.py (851d6bd)
-            intent_query = gr.Textbox(label="무엇을 공부하고 싶나요?", placeholder="풀고 싶은 단원이나 상황을 적어 주세요", scale=5)
+            intent_query = gr.Textbox(label="무엇을 공부하고 싶나요?", placeholder="풀고 싶은 단원이나 상황을 적어 주세요", scale=5,
+                                      interactive=True)          # 학생이 글자를 칠 수 있게 (연결 없으면 Gradio 가 읽기 전용으로 그림)
...
 with demo:  # 버튼 연결은 반드시 Blocks 안에서 해야 합니다
     demo.load(on_load, None, ALL)
     hello_btn.click(on_hello, [name_box, ctx], ALL)
+    intent_btn.click(natural_start, [intent_query, ctx], ALL)      # 자연어로 시작하기: '찾아서 시작' 버튼
+    intent_query.submit(natural_start, [intent_query, ctx], ALL)   #                    입력상자에서 Enter
```

같은 커밋에서 `tests/test_main_intent.py`(100줄)를 새로 만들었습니다. 핵심은 **화면 설정을 읽는 테스트** 입니다. 브라우저 없이, Gradio 가 브라우저에 보내는 설정(`get_config_file`)을 읽어 연결을 확인합니다.

```python
# tests/test_main_intent.py (지금 모양)
class TestIntentInputWiring(unittest.TestCase):
    """화면 설정: 입력상자가 입력 가능하고, '찾아서 시작' 버튼과 Enter 가 검색에 연결돼 있어야 한다."""

    @classmethod
    def setUpClass(cls):
        cfg = m.demo.get_config_file() if hasattr(m.demo, "get_config_file") else m.demo.config
        cls.comp = next(x for x in cfg["components"] if x["id"] == m.intent_query._id)
        cls.deps = cfg["dependencies"]

    def _deps_for(self, comp_id, event):
        return [d for d in self.deps if [comp_id, event] in [list(t) for t in d.get("targets", [])]]

    def test_textbox_is_interactive(self):
        self.assertTrue(self.comp["props"].get("interactive"), "입력상자가 읽기 전용이면 학생이 글자를 칠 수 없음")

    def test_button_inside_box_runs_search_with_query(self):
        # '찾아서 시작'은 입력칸 안쪽 버튼(submit_btn) -> 누르면 Enter 와 같은 submit 이벤트
        self.assertEqual(self.comp["props"].get("submit_btn"), "찾아서 시작")
        deps = self._deps_for(m.intent_query._id, "submit")
        self.assertEqual(len(deps), 1, "'찾아서 시작' 버튼(입력칸 안)에 연결된 동작이 없음")
        self.assertIn(m.intent_query._id, deps[0]["inputs"])
        self.assertIn(m.ctx._id, deps[0]["inputs"])

    def test_enter_key_runs_search_with_query(self):
        deps = self._deps_for(m.intent_query._id, "submit")
        self.assertEqual(len(deps), 1, "입력상자에서 Enter 를 눌러도 검색되지 않음")
        self.assertIn(m.intent_query._id, deps[0]["inputs"])
```

- `cfg["components"]` 에서 입력칸의 `props` 를 찾아 `interactive` 가 참인지 봅니다. 3절의 D 조건입니다.
- `cfg["dependencies"]` 는 이벤트 연결 목록입니다. `targets` 에 `[입력칸 id, "submit"]` 이 있는 연결이 **정확히 하나** 있고, 그 `inputs` 에 입력칸과 `ctx` 가 들어 있는지 봅니다. 3절의 C 조건입니다.
- 같은 파일의 `TestNaturalStart` 는 `natural_start` 를 직접 불러 "확률 문제를 풀고 싶어" → 난이도 카드, "보름달과 관련된 문제" → 그 문항(해설은 숨김) 같은 **동작** 을 봅니다.

### 12-08: 모양을 바꿔도 테스트는 남는다

다음 날 첫 화면을 정리하며 입력칸 모양을 두 번 바꿨습니다(`c0d931b` 13:40, `53044ed` 13:49). 마지막 모양은 '찾아서 시작' 을 입력칸 **안쪽** 버튼(`submit_btn`)으로 넣은 것입니다.

```python
# app/main.py (지금)
        # '찾아서 시작'은 입력칸 안쪽 오른쪽 버튼(submit_btn). 누르면 Enter 와 같은 submit 이벤트
        intent_query = gr.Textbox(label="\U0001F50E 바로 찾기: 풀고 싶은 단원이나 문제, 그냥 말해 줘",
                                  placeholder="예: 주사위 문제, 확률 문제, 중학교 확률 하 단계부터",
                                  submit_btn="찾아서 시작",
                                  interactive=True)              # 학생이 글자를 칠 수 있게 (연결 없으면 Gradio 가 읽기 전용으로 그림)
...
    intent_query.submit(natural_start, [intent_query, ctx], ALL)   # 바로 찾기: Enter 또는 칸 안 '찾아서 시작' 버튼
```

버튼이 따로 없어졌으니 `intent_btn.click` 연결도 없어지고, 테스트도 "버튼 click" 에서 "`submit_btn` 글자 + submit 연결" 로 바뀌었습니다. 모양이 바뀌어도 **"쓸 수 있고, 누르면 검색된다"** 는 약속은 테스트에 그대로 남았습니다. 15장 첫 쪽의 표에 커밋이 셋 적힌 까닭입니다. 고친 것은 `851d6bd` 하나이고, 뒤의 둘은 그 약속을 지키며 모양을 바꾼 것입니다.

## 5. 고친 곳을 되돌려 보기

2026-12-14 에 저장소 밖 사본(`app/`·`configs/`·`tests/test_main_intent.py`)에서 해 보았습니다. 사본에는 데이터가 없으므로 `LOCAL_QUESTIONS` 로 저장소의 `aihub_A_fixed.jsonl` 을 가리켰습니다. 원래 상태는 11개 모두 통과입니다.

```text
Ran 11 tests in 0.015s
OK
```

**되돌리기 ① — `interactive=True` 를 지움**

```text
FAIL: test_textbox_is_interactive (tests.test_main_intent.TestIntentInputWiring.test_textbox_is_interactive)
AssertionError: None is not true : 입력상자가 읽기 전용이면 학생이 글자를 칠 수 없음
Ran 11 tests in 0.015s
FAILED (failures=1)
```

3절에서 본 대로, 이때도 `.submit` 연결이 남아 있으므로 브라우저에서는 쓸 수 있습니다(C 와 같음). 그래도 테스트는 빨강입니다. 이 테스트는 "지금 쓸 수 있는가" 보다 **엄격하게** "연결이 바뀌어도 쓸 수 있게 해 두었는가" 를 봅니다. 안전장치를 지키는 테스트입니다.

**되돌리기 ② — `intent_query.submit(...)` 한 줄을 지움**

```text
FAIL: test_button_inside_box_runs_search_with_query (tests.test_main_intent.TestIntentInputWiring.test_button_inside_box_runs_search_with_query)
AssertionError: 0 != 1 : '찾아서 시작' 버튼(입력칸 안)에 연결된 동작이 없음
FAIL: test_enter_key_runs_search_with_query (tests.test_main_intent.TestIntentInputWiring.test_enter_key_runs_search_with_query)
AssertionError: 0 != 1 : 입력상자에서 Enter 를 눌러도 검색되지 않음
Ran 11 tests in 0.016s
FAILED (failures=2)
```

이번에는 `interactive=True` 가 남아 있어 **글자는 써지지만, 눌러도 아무 일도 일어나지 않는** 화면이 됩니다. 처음 증상과는 다른, 더 헷갈리는 고장입니다. 테스트 두 개가 이것을 잡습니다. 원래대로 돌리면 다시 11개가 통과합니다.

## 6. 왜 처음에 못 잡았나

`ba036bd` 에도 테스트가 있었습니다(`tests/test_main_levels.py`, 난이도 카드). 하지만 `natural_start` 를 부르는 테스트도, 화면 설정을 읽는 테스트도 없었습니다. 함수는 있었지만 그 함수가 **화면에 이어져 있는지** 는 아무도 보지 않았습니다.

| 테스트가 보는 것 | `ba036bd` | `851d6bd` 뒤 |
|---|---|---|
| 함수가 맞게 동작하나(`natural_start`) | 없음 | `TestNaturalStart` |
| 화면 요소가 쓸 수 있게 설정됐나(`interactive`) | 없음 | `test_textbox_is_interactive` |
| 화면 요소가 함수에 이어졌나(`dependencies`) | 없음 | `test_..._runs_search_with_query` 2개 |

Gradio 화면에서 고장은 대개 세 번째 줄에서 납니다. 함수도 맞고 칸도 보이는데, 둘 사이의 선이 빠진 것입니다.

## 7. 돌아보기

| 때(커밋 기준) | 한 일 |
|---|---|
| 12-07 09:15 `ba036bd` | 자연어 시작 화면·함수 추가, 연결 빠짐 |
| 12-07 (사용자 보고) | "입력상자에 글자가 안 써짐" |
| 12-07 12:37 `e181a31` | 원인 기록(출력으로만 쓰이는 칸 → 읽기 전용), 승인 대기 |
| 12-07 12:56 `851d6bd` | `interactive=True`·연결 2개, 테스트 파일 추가 |
| 12-08 13:40·13:49 | 모양 변경 두 번, 테스트는 약속을 유지 |
| 12-14 | 브라우저 실험으로 원인 재확인, 되돌리기 실험 |

## 핵심 설명

- **오류가 없는 고장은 '없는 것' 을 찾는다.** 함수는 있는데 부르는 곳이 없었습니다. `grep` 으로 함수 이름이 정의 말고 어디에 나오는지 보면 금방 압니다.
- **Gradio 는 쓰임새로 칸의 성격을 정한다.** `interactive` 를 안 주면 출력으로만 쓰이는 칸은 읽기 전용입니다. 입력칸이면 `interactive=True` 를 적어 둡니다.
- **파이썬 설정과 브라우저 결과는 다를 수 있다.** 설정은 `None` 이어도 브라우저는 `disabled` 를 붙입니다. 확인이 필요하면 실제로 그려 봅니다.
- **화면 테스트는 '선' 을 본다.** `get_config_file()` 의 `components` 와 `dependencies` 로 칸의 설정과 연결을 브라우저 없이 확인할 수 있습니다.
- **고치기 전에 원인을 적고 승인을 받는다.** `PROJECT_STATUS.md` 의 기록이 그대로 고치는 계획이 되었습니다.
- **모양은 바뀌어도 약속은 테스트로 남긴다.** 버튼 위치가 바뀌어도 "쓸 수 있고 누르면 검색된다" 는 그대로 확인됩니다.

## 직접 해 보기

저장소 밖 폴더에서 합니다. 앱은 건드리지 않습니다.

1. `D:\연습\grtest\gr_serve.py` 로 3절의 코드를 저장하고 실행하세요.

```powershell
cd D:\연습\grtest
python gr_serve.py
```

2. 브라우저에서 `http://127.0.0.1:7891` 을 열어 네 칸에 글자를 쳐 보세요. 어느 칸이 안 써지나요?
3. 창을 닫고 `gr_serve.py` 의 `btn.click(...)` 출력 목록에서 `b` 를 빼고(`[d]` 만 남기고, 함수는 `lambda: ""` 로) 다시 실행해 보세요. B 칸은 어떻게 되나요?
4. 실행 중인 서버는 PowerShell 창에서 `Ctrl+C` 로 끕니다.

<details>
<summary>2·3번 답</summary>

2번: B 칸만 안 써집니다. B 는 버튼 이벤트의 출력으로만 쓰였기 때문입니다.

3번: B 가 어떤 이벤트에도 쓰이지 않게 되어 A 와 같아지므로 글자가 써집니다. 같은 칸이라도 **어디에 연결되었는가** 에 따라 읽기 전용이 되기도 하고 아니기도 합니다. 앱의 `intent_query` 가 바로 이 경우였습니다. 화면을 바꾸려고 출력 목록(`ALL`)에 넣은 순간 읽기 전용이 된 것입니다.

</details>
