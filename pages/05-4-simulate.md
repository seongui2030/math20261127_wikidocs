보정한 문항 파일이 앱에서 제대로 동작할지는 어떻게 알 수 있을까요? 앱을 띄워 직접 풀어 보는 방법도 있지만, 단원이 100개가 넘으면 하나씩 해 보기 어렵습니다. 그래서 **가상 학생**이 한 세션을 푸는 과정을 화면에 찍어 보는 62줄짜리 도구를 만들었습니다. DB 도, 키도, 브라우저도 필요 없습니다.

## 이 장에서 배울 것

- DB·키 없이 가상 학생이 한 세션을 푸는 과정 출력하기
- 난이도별 정답률(`--acc`)로 학습 사다리의 움직임 확인하기
- 문항이 모자란 단원·난이도 찾기
- 실제 앱과 같은 엔진 함수를 쓰는 시뮬레이터 구조

## 1. 실행해 보기

```powershell
python scripts\sim_session.py --file data\aihub_normalized\aihub_A_fixed.jsonl --unit U12 --level low --acc 0.7 0.5 0.3
```

실제 출력입니다.

```
U12 문항 수  하 31 / 중 54 / 상 4  (한 칸이 10개 미만이면 얇은 칸)
  1번째 [사다리] 난이도 하 S3_고등_1_020302       정답 -> 다음 난이도 중
  2번째 [사다리] 난이도 중 S3_고등_1_007046       오답 -> 다음 난이도 중
  3번째 [사다리] 난이도 중 S3_고등_1_020318       정답 -> 다음 난이도 상
  4번째 [사다리] 난이도 상 S3_고등_1_007049       오답 -> 다음 난이도 상
  5번째 [재도전] 난이도 상 S3_고등_1_007046       정답 -> 다음 난이도 상
  6번째 [사다리] 난이도 상 S3_고등_1_007068       정답 -> 다음 난이도 상
  7번째 [재도전] 난이도 상 S3_고등_1_007049       정답 -> 다음 난이도 상
끝: 7문제 중 5문제 정답 | 최종 난이도 상 | 재도전 해결 2 | 반복 오답 0 | 표시 ['thin:high']
```

**출력 읽기**

- 1번째: 하 문제를 맞혀 **중으로 올라갑니다.**
- 2번째: 중 문제를 틀렸지만 **그대로 중**입니다. 같은 난이도에서 두 번 연속 틀려야 내려갑니다(01-1 의 2번 규칙).
- 5번째: 2번째에 틀린 문제(`007046`)가 **두 문제 뒤에 재도전**으로 다시 나옵니다(4번 규칙, `retry_gap=2`). 이번에는 맞혀 "재도전 해결"이 됩니다.
- 끝: 7문제를 풀고, 남은 재도전이 없어 끝났습니다(5번 규칙).
- **`thin:high`**: 상 문항이 4개뿐이라 얇다는 교사용 표시입니다. 이 세션에서 상 문제를 3개 냈으니, 학생 몇 명만 풀어도 상 문제가 금방 반복됩니다. 상 문항을 보충할 단원 후보입니다.

## 2. 문항이 모자란 단원

```powershell
python scripts\sim_session.py --file data\aihub_normalized\aihub_A_fixed.jsonl --unit M33 --level mid
```

```
M33 문항 수  하 2 / 중 0 / 상 0  (한 칸이 10개 미만이면 얇은 칸)
이 단원은 사용할 수 있는 난이도가 없습니다: ['no_usable_level', 'thin:high', 'thin:low', 'thin:mid']
```

A 문항만으로는 M33 단원 전체가 2개라, 세션을 시작할 수조차 없습니다. 05-3 에서 본 것처럼 B 와 EBSi 를 더해 11개가 된 뒤에야 카드가 열렸습니다. 이렇게 시뮬레이터로 단원을 하나씩 확인하면서 어느 단원을 보충해야 할지 찾았습니다.

> 출력 첫 줄의 "(한 칸이 10개 미만이면 얇은 칸)"은 이 도구를 처음 만들 때의 규칙 설명입니다. 지금 엔진은 **단원 전체가 10개 이상이면** 문항이 있는 난이도를 모두 엽니다(8-3). 도구의 안내 문장이 엔진 규칙을 따라가지 못한 예입니다. 판정 자체는 엔진 함수가 하므로 결과는 지금 규칙대로 나옵니다.

## 3. 코드 읽기

```python
"""학습 엔진 시뮬레이션: 실제 문항 파일(aihub_A.jsonl)로 가상 학생이 한 세션을 푸는 과정을 출력합니다.
DB·키 없이 PC 에서 바로 돌려 볼 수 있습니다.

    python scripts\\sim_session.py --file data\\aihub_normalized\\aihub_A.jsonl --unit U12 --level low --acc 0.7 0.5 0.3
      --acc : 하/중/상 난이도별 가상 학생의 정답률 (기본 0.8 0.6 0.4)
"""
...
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.engine import LEVEL_KO, LEVELS, Pool, Rules, next_question, record_answer, start_session, summary  # noqa: E402


def wrong_answer(q):
    return "9" if q["qtype"] == "multiple_choice" else "__오답__"
```

```python
    rows = [json.loads(l) for l in a.file.open(encoding="utf-8") if l.strip()]
    for r in rows:
        r["id"] = r["source_ref"]
    pool = Pool(rows)
    ...
    rng = random.Random(a.seed)
    s = start_session(pool, a.unit, a.level)
    if s.finished:
        print("이 단원은 사용할 수 있는 난이도가 없습니다:", sorted(s.flags))
        return
    acc = dict(zip(LEVELS, a.acc))
    while True:
        nq = next_question(s, pool, rng=rng)
        if nq is None:
            break
        q, phase = nq
        ok = rng.random() < acc[q["difficulty"]]
        resp = q["answer"] if ok else wrong_answer(q)
        r = record_answer(s, pool, resp)
        print(...)
        if r["done"]:
            break
    sm = summary(s)
```

**핵심 설명**

- **앱과 같은 엔진 함수를 씁니다.** `start_session`, `next_question`, `record_answer`, `summary` 는 실제 앱(`tutor.py`)이 부르는 바로 그 함수입니다. 시뮬레이터에서 본 움직임이 곧 학생 화면의 움직임입니다. 엔진을 DB·화면과 떼어 놓은 덕분에 이런 도구를 60줄로 만들 수 있었습니다(02-2).
- **가상 학생은 확률로 맞힙니다.** 난이도별 정답률(`--acc`)보다 작은 난수가 나오면 정답을, 아니면 오답을 냅니다. `--acc 0.9 0.9 0.9` 로 잘하는 학생, `--acc 0.3 0.1 0.0` 으로 힘들어하는 학생을 흉내 내 사다리가 어떻게 움직이는지 볼 수 있습니다.
- **정답은 문항의 정답을 그대로 냅니다**(`resp = q["answer"]`). 그래서 이 시뮬레이션은 **정답 형식 검사**도 겸합니다. 문항의 정답을 그대로 넣었는데 채점기가 오답이라고 하면, 정답 값이나 채점기에 문제가 있다는 뜻입니다. 실제로 7장에서 초등 3,381문항 전체를 이런 방식으로 자기 채점해 모두 통과하는지 확인했습니다.
- **오답은 절대 정답이 될 수 없는 값**입니다. 객관식은 보기에 없는 `9`, 주관식은 `__오답__` 입니다.
- **`--seed`** 로 난수를 고정합니다. 같은 seed 면 같은 결과가 나오므로, 규칙을 바꾸기 전과 후를 비교할 수 있습니다. 엔진이 "같은 입력이면 같은 결과"인 결정형이라 가능한 일입니다.
- **`r["id"] = r["source_ref"]`**: 파일의 문항에는 DB 번호가 없으므로 `source_ref` 를 번호로 씁니다. 출력에 문항 이름이 찍혀, 이상한 문항을 바로 찾아갈 수 있습니다.

## 4. 여러 단원을 한 번에 점검하기

단원이 많을 때는 반복문으로 돌립니다. 다음은 중학교 단원 몇 개를 차례로 시뮬레이션해 끝 줄만 모아 보는 예입니다.

```powershell
[Console]::OutputEncoding = [Text.Encoding]::UTF8          # 파이썬의 UTF-8 출력을 변수에 담을 때 한글이 깨지지 않게
foreach ($u in "M01", "M04", "M17", "M22", "M33") {
    $last = python scripts\sim_session.py --file data\aihub_normalized\aihub_A_fixed.jsonl --unit $u | Select-Object -Last 1
    "{0}: {1}" -f $u, $last
}
```

첫 줄이 없으면 숫자는 맞아도 한글이 `?` 로 깨질 수 있습니다. 01-2 대로 `$env:PYTHONIOENCODING = "utf-8"` 을 켠 창에서는 파이썬이 UTF-8 로 내보내는데, Windows PowerShell 5.1 은 명령 출력을 변수(`$last`)에 담을 때 옛 한글 인코딩(cp949)으로 읽기 때문입니다. 화면에 바로 찍을 때는 문제가 없고, 이렇게 출력을 받아 다시 쓸 때만 생깁니다.

실제 출력입니다.

```
M01: 끝: 8문제 중 4문제 정답 | 최종 난이도 중 | 재도전 해결 1 | 반복 오답 0 | 표시 ['level_fallback:high->mid', 'thin:high']
M04: 끝: 7문제 중 5문제 정답 | 최종 난이도 상 | 재도전 해결 2 | 반복 오답 0 | 표시 ['thin:high']
M17: 이 단원은 사용할 수 있는 난이도가 없습니다: ['no_usable_level', 'thin:high', 'thin:low', 'thin:mid']
M22: 이 단원은 사용할 수 있는 난이도가 없습니다: ['no_usable_level', 'thin:high', 'thin:low', 'thin:mid']
M33: 이 단원은 사용할 수 있는 난이도가 없습니다: ['no_usable_level', 'thin:high', 'thin:low', 'thin:mid']
```

M01 의 `level_fallback:high->mid` 는 상 문항이 떨어져 가장 가까운 중으로 이어졌다는 표시입니다. M17, M22, M33 은 05-3 에서 B 문항을 처리한 바로 그 단원들입니다. 처음에 B 를 처리할 단원 8개를 고를 때도 이렇게 찾았습니다.

`이 단원은 사용할 수 있는 난이도가 없습니다` 가 나오는 단원은 A 만으로는 카드가 열리지 않는 단원입니다. B 문항(05-3)이나 다른 출처로 채울 후보입니다.

## 5. 이 장을 마치며: 보정의 흐름 정리

```
04 정규화 결과
  │
  ├─ 21: 규칙 R1~R6 ─┐
  │                  ├─ 손 보정 묶음(aihub_ov_batch*.py) → aihub_overrides.jsonl
  ├─ 22: B 고르기 ───┘   (판단과 근거를 파일에 남김, 언제든 다시 만들기)
  │      + 그림 자르기
  │
  ├─ sim_session: 가상 학생으로 단원별 동작 확인, 얇은 단원 찾기
  │
  └─ 결과: aihub_A_fixed.jsonl 5,555 + aihub_B_sel.jsonl 912 + 그림 PNG
           → 12장에서 DB 에 적재
```

선생님이 자기 학교에 맞는 앱을 만들 때도 이 흐름은 같습니다. 먼저 필요한 단원만 고르고, 그 단원의 문항부터 규칙과 손 보정으로 다듬고, 시뮬레이터로 확인한 뒤 배포합니다. 모든 문항을 완벽하게 만든 다음 배포할 필요는 없습니다. 이 앱도 운영을 시작한 뒤 학생의 오류 신고로 문항을 계속 고치고 있습니다(13장).

## 직접 해 보기

1. 같은 단원을 정답률만 바꿔 세 번 돌려 보고, 최종 난이도가 어떻게 달라지는지 비교합니다.

```powershell
python scripts\sim_session.py --file data\aihub_normalized\aihub_A_fixed.jsonl --unit U12 --acc 0.95 0.9 0.8
python scripts\sim_session.py --file data\aihub_normalized\aihub_A_fixed.jsonl --unit U12 --acc 0.6 0.4 0.2
python scripts\sim_session.py --file data\aihub_normalized\aihub_A_fixed.jsonl --unit U12 --acc 0.2 0.1 0.0
```

2. 정답률을 모두 0 으로 주고(`--acc 0 0 0`) 재도전과 반복 오답이 어떻게 표시되는지 봅니다. 교사 대시보드의 "반복 오답 학생"이 이런 세션에서 나옵니다.

3. 2번의 결과에서 세션이 몇 문제 만에 끝나는지 세어 보고, `app/engine.py` 의 `Rules`(`max_problems=8`, `max_retry_attempts=2`)와 맞는지 확인합니다.
