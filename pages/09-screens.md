08장의 엔진은 화면을 모릅니다. 이 장은 엔진 위에 학생이 실제로 누르는 화면을 얹는 부분입니다. 화면은 성격이 다른 두 가지로 나뉩니다.

| 화면 | 주소 | 만든 방법 | 하는 일 |
|---|---|---|---|
| 풀이 화면 | `/app` | **Gradio** `gr.Blocks` (`app/main.py`) | 카드 고르기 → 문제 풀기 → 결과 |
| 대시보드 | `/me`, `/teacher`, `/admin` … | **HTML 을 직접 만들어 돌려주는 라우트** (`app/dashboards.py`) | 기록·통계·명단·신고 처리 |

두 화면은 한 서버(`app/server.py`) 안에 있습니다. 서버는 FastAPI 앱(Starlette 기반)에 로그인·대시보드 주소를 붙이고, Gradio 화면은 `/app` 에 끼워 넣습니다.

```python
    return gr.mount_gradio_app(app, ui.demo, path="/app", **extra)
```

## 이 장에서 배울 것

- Gradio Blocks 로 카드형 풀이 화면 만들기
- 문제·결과·해설 Markdown 과 수식 표시
- 그림 불러오기(로컬 / Storage)
- 학생·교사·관리자 대시보드와 태권도 띠, 오류 신고 버튼

## 왜 풀이 화면만 Gradio 인가

두 화면은 하는 일이 다릅니다.

- **풀이 화면**은 버튼을 누를 때마다 상태(세션)가 바뀌고, 수식(LaTeX)·그림·객관식/주관식 입력이 필요합니다. Gradio 의 `gr.State`, `gr.Markdown(latex_delimiters=…)`, `gr.Image`, `gr.Radio` 가 이 일을 잘합니다.
- **대시보드**는 표·달력·링크가 대부분이고, 주소마다 역할 확인(학생/교사/관리자)이 다릅니다. 표 한 장을 그리는 데 Gradio 부품을 조립하는 것보다, HTML 을 만들어 돌려주는 편이 짧고 빠릅니다. 엑셀로 받을 CSV 내려받기도 일반 주소가 편합니다.

그래서 "상태가 있는 상호작용은 Gradio, 읽기 위주 화면은 HTML" 로 나눴습니다.

## 다룰 소스코드

앱 저장소(`math20261127`) 기준 경로입니다.

- `app/main.py` — `gr.Blocks` 풀이 화면 전체와 버튼 연결
- `app/tutor.py` — 엔진을 화면용으로 감싼 `Tutor` 와 Markdown 만들기
- `app/images.py` — 그림 읽기(로컬 폴더 / Supabase Storage)
- `app/dashboards.py`, `app/store.py`, `app/belts.py` — 대시보드·집계·태권도 띠
- `app/reports.py` — 오류 신고

## 풀이 화면 한눈에

`app/main.py` 의 `gr.Blocks` 안은 화면 단계마다 `gr.Column` 하나입니다.

```
ctx (gr.State)  ← 이 학생의 이름·역할·고른 단원·세션
who_md          ← 맨 위 이름 줄과 메뉴(문제 풀기 · 내 기록 · 교사 · 관리자 · 로그아웃)
say / msg       ← 말풍선 안내와 짧은 알림

welcome_col  0. 인사 (로그인 없는 개발용에서만)
area_col     1. 영역 카드 + [돋보기] 바로 찾기
unit_col     2. 단원 카드 (영역마다 한 묶음)
level_col    3. 난이도 카드 [새싹] 하 · [잎] 중 · [나무] 상
quiz_col     4. 문제 · 그림 · 답 칸 · 기호 입력판 · 제출 · 해설 · 멘토 안내 · [깃발] 신고
summary_col  5. 오늘 풀이 결과
```

한 번에 하나의 Column 만 보이고, 버튼을 누르면 보이는 Column 이 바뀝니다(09-1).

## 동시 접속

```python
# 점심시간에 학생 100여 명이 동시에 누르므로, 같은 동작을 여러 명이 한꺼번에 처리하게 한다 (기본은 한 번에 1명씩)
try:
    demo.queue(default_concurrency_limit=int(os.environ.get("CONCURRENCY", "30")))
except TypeError:                                         # 옛 Gradio 버전
    demo.queue()
```

Gradio 는 기본으로 같은 동작(예: 제출 버튼)을 **한 번에 한 명씩** 처리합니다. 학생 100명이 점심시간에 동시에 제출하면 줄이 길어집니다. 그래서 같은 동작을 30명까지 함께 처리하게 했고, 환경 변수 `CONCURRENCY` 로 바꿀 수 있습니다. 엔진(08장)이 DB·네트워크 없이 밀리초 안에 끝나기 때문에 가능한 설정입니다.

`requirements.txt` 의 Gradio 판은 `gradio==6.32.0` 입니다. 판이 바뀌며 `css` 를 받는 곳이 `gr.Blocks(...)` 에서 `launch()`/`mount_gradio_app()` 로 옮겨 갔기 때문에, `main.py` 는 `inspect.signature` 로 어느 쪽인지 확인해 넘깁니다. 위의 `except TypeError` 도 같은 이유로 옛 판을 위한 것입니다.

## 이 장의 구성

- [09-1. 카드 흐름: 영역 → 단원 → 난이도](https://wikidocs.net/517502)
- [09-2. 문제·결과 표시: tutor.py](https://wikidocs.net/517503)
- [09-3. 그림 불러오기: images.py](https://wikidocs.net/517504)
- [09-4. 학생·교사·관리자 대시보드](https://wikidocs.net/517505)
- [09-5. 오류 신고 버튼](https://wikidocs.net/517506)

## 핵심 설명

- **엔진·표시·화면을 나눴습니다.** 판정과 다음 문제는 `engine.py`, 화면에 보일 글자는 `tutor.py`, 버튼과 Column 은 `main.py` 가 맡습니다. 그래서 `tutor.py` 까지는 Gradio 없이 테스트할 수 있습니다(`tests/test_tutor.py`).
- **화면 종류에 맞는 도구**를 골랐습니다. 상태가 있는 풀이는 Gradio, 표와 링크 위주의 대시보드는 HTML 라우트입니다.
- **학생 화면에는 정답이 없습니다.** 풀이 화면이 받는 문항은 `public_view` 를 거친 것이고, 정답·해설은 제출 뒤 `reveal` 로만 옵니다(08-4).

## 2권에서 더 보기

- 2권 02-2 학생 화면, 02-3 교사 화면 미리 보기, 02-4 관리자 화면 미리 보기
