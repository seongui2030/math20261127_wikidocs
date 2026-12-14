16-2 의 리허설에서 고1 이 멈춘 이유는 "아직 DB 에 반영하지 않은 수정"이었습니다. 사람은 그런 일을 잊어버립니다. 대화도 끝나면 사라집니다. 그래서 **잠금과 미반영 목록을 파일 하나에 남기는 작은 도구**를 먼저 만들었습니다. 지휘자(16-4)는 이 도구에게 "지금 시작해도 되나?"를 묻습니다.

## 이 쪽에서 배울 것

- 오케스트레이션에서 **상태(state)**를 대화 밖 파일에 두는 이유
- 잠금(R1), 미반영과 겹침(R2), 신고 먼저(R3) 규칙을 코드로 옮기는 방법
- 쓰다가 끊겨도 파일이 깨지지 않는 저장: 임시 파일 → 바꿔 넣기
- 테스트 18개를 먼저 쓰고 구현하기

## 다룰 소스코드

- `tools/review/ops_state.py` — 상태 기록 도구 (새 파일, 약 210줄)
- `tests/test_ops_state.py` — 테스트 18개 (새 파일)
- `tools/ops_orchestration_plan.md` — 계획서 4절(규칙)·6절(설계)

## 1. 상태 파일의 모양

파일은 `data/review/ops_state.json` 하나입니다. `data/` 는 GitHub 에 올라가지 않습니다(3장).

```json
{
  "lock": {"task": "ebsi-add", "area": "ebsi:h1", "since": "2026-12-15T09:10",
           "step": "5 원본 대조", "waiting": "G3"},
  "pending": [
    {"id": "P-20261214-1", "area": "ebsi:h3", "what": "고3 해설 그림 11장 + 2024_06 번호 밀림 4장",
     "kind": "미반영", "files": ["data/ebsi/load/ebsi_h3_update_20261214.jsonl"],
     "user_steps": ["Storage figures/ebsi/h3 에 15장 업로드", "06 … --refresh --batch 50", "19 --grade 3 → 정상 2046"],
     "status": "대기", "created": "2026-12-14T21:51"}
  ],
  "log": [{"time": "2026-12-14T21:51", "event": "미반영 등록 P-20261214-1"}]
}
```

| 칸 | 뜻 |
|---|---|
| `lock` | 지금 데이터를 고치고 있는 작업. 없으면 `null`. `waiting` 은 사람 승인을 기다리는 관문 |
| `pending` | 아직 사람이 DB·Storage 에 반영하지 않은 수정(`미반영`), 또는 사람이 정해야 할 일(`결정`) |
| `area` | 영역. `ebsi:h1` `ebsi:h2` `ebsi:h3` `aihub` `elementary` 다섯 개 |
| `user_steps` | 사람이 실행할 일. 지휘자가 보고할 때 그대로 보여 줌 |
| `log` | 무엇이 언제 바뀌었는지 기록 |

영역을 학년 단위로 나눈 이유는 16-2 의 `split` 이 학년 파일(`ebsi_h1.jsonl`) 단위로 비교하기 때문입니다. 고3 의 미반영 수정은 고1 새 회차를 막을 이유가 없습니다.

## 2. 테스트 먼저

계획서 8절의 테스트 7가지를 18개 테스트로 옮겨 먼저 썼습니다. 처음 실행은 모듈이 없어 실패했습니다.

```text
FAILED (errors=1)
```

규칙마다 대표 테스트를 하나씩 봅니다.

### R1: 잠금이 있으면 무엇도 시작하지 않는다

```python
    def test_lock_blocks_everything(self):                      # R1
        ops.acquire(self.st, "report-triage", "aihub", step="2 검증")
        ok, why = ops.can_start(self.st, "ebsi-add", "ebsi:h1")
        self.assertFalse(ok)
        self.assertTrue(any("report-triage" in w for w in why))
```

신고 처리가 AI Hub 영역에서 돌고 있으면, 영역이 달라도 모의고사 추가를 시작하지 않습니다. 작업자는 한 번에 한 명뿐이기 때문입니다. 거절 이유에 **누가 잡고 있는지**가 들어 있어야 사람이 다음 행동을 정할 수 있습니다.

### R2: 같은 영역의 미반영만 막는다

```python
    def test_pending_same_area_blocks(self):                    # R2
        ops.add_pending(self.st, "P-1", "ebsi:h1", "stale 4행")
        ok, why = ops.can_start(self.st, "ebsi-add", "ebsi:h1")
        self.assertFalse(ok)

    def test_pending_other_area_allows(self):
        ops.add_pending(self.st, "P-1", "ebsi:h3", "해설 그림")
        self.assertEqual(ops.can_start(self.st, "ebsi-add", "ebsi:h1"), (True, []))

    def test_decision_item_does_not_block(self):
        ops.add_pending(self.st, "D-1", "ebsi:h1", "머리글 그림 고칠지", kind="결정")
        self.assertEqual(ops.can_start(self.st, "ebsi-add", "ebsi:h1"), (True, []))
```

세 테스트가 함께 경계를 정합니다. 같은 영역은 막고, 다른 영역은 허용하고, "고칠지 말지 결정 대기" 같은 항목은 목록에만 보이고 막지 않습니다. 막는 규칙은 **너무 넓어도(일을 못 함) 너무 좁아도(사고가 남)** 안 됩니다. 그래서 허용해야 하는 경우도 테스트로 적습니다.

### R3: 같은 영역이면 신고 수정이 먼저

```python
    def test_triage_before_add_in_same_area(self):
        tasks = [("ebsi-add", "ebsi:h1"), ("report-triage", "ebsi:h1")]
        self.assertEqual(ops.order(tasks), [("report-triage", "ebsi:h1"), ("ebsi-add", "ebsi:h1")])

    def test_other_areas_keep_order(self):
        tasks = [("ebsi-add", "ebsi:h1"), ("report-triage", "aihub")]
        self.assertEqual(ops.order(tasks), tasks)
```

### 저장이 실패해도 원래 파일은 그대로

```python
    def test_failed_save_keeps_old_file(self):
        p = tmp_file()
        ops.save(p, {"lock": None, "pending": [], "log": [{"event": "처음"}]})
        before = p.read_text(encoding="utf-8")
        with mock.patch.object(ops.json, "dump", side_effect=RuntimeError("디스크 꽉 참")):
            with self.assertRaises(RuntimeError):
                ops.save(p, {"lock": None, "pending": [], "log": [{"event": "나중"}]})
        self.assertEqual(p.read_text(encoding="utf-8"), before)
        self.assertEqual([x.name for x in p.parent.iterdir()], [p.name])   # 임시 파일도 안 남음
```

`mock.patch.object` 는 저장 중간에 일부러 오류를 일으킵니다(15-7 에서 급식 API 를 가짜로 바꾼 것과 같은 방법). 16-2 6-3 절에서 점검 도구 파일이 빈 파일이 된 사고를 겪은 뒤라 이 테스트를 꼭 넣었습니다. 상태 파일이 깨지면 "무엇이 아직 DB 에 안 갔는지"를 잃어버립니다.

## 3. 구현

### 3-1. 규칙 검사: can_start

```python
def can_start(state, task, area):
    """(시작 가능?, 이유 목록)."""
    _check_area(area)
    why = []
    lock = state.get("lock")
    if lock:                                                                     # R1
        wait = f", {lock['waiting']} 승인 대기" if lock.get("waiting") else ""
        why.append(f"잠금: {lock['task']}({lock['area']}) 가 '{lock.get('step', '')}' 단계{wait} — 먼저 끝내거나 취소")
    for p in state.get("pending", []):                                           # R2
        if p["area"] == area and p["status"] == "대기" and p.get("kind", "미반영") == "미반영":
            why.append(f"미반영 {p['id']}: {p['what']} — 사용자 할 일: {', '.join(p.get('user_steps') or []) or '기록 없음'}")
    return (not why, why)
```

- 돌려주는 값은 **(가능한가, 이유 목록)** 두 개입니다. 가능 여부만 돌려주면 사람은 왜 막혔는지 모릅니다.
- 이유 문장에 사람이 할 일(`user_steps`)을 그대로 넣었습니다. 지휘자가 이 문장을 사용자에게 그대로 보여 주면 됩니다.
- `_check_area` 는 `ebsi:h4` 처럼 없는 영역이 오면 바로 오류를 냅니다. 오타로 만든 영역은 아무것도 막지 못하기 때문입니다.

### 3-2. 순서 정하기: order

```python
def order(tasks):
    """[(task, area)...] 를 R3 에 맞게 정렬. 같은 영역 안에서만 신고 수정을 앞으로, 나머지 순서는 유지."""
    first_area = {}
    for i, (_, area) in enumerate(tasks):
        first_area.setdefault(area, i)
    return sorted(tasks, key=lambda t: (first_area[t[1]], 0 if t[0] in FIRST else 1))
```

정렬 기준은 두 단계입니다. 먼저 **영역이 처음 나온 순서**(다른 영역끼리는 요청한 순서 그대로), 그다음 같은 영역 안에서 **신고 수정(`FIRST`)이 앞**입니다. 파이썬의 `sorted` 는 기준이 같으면 원래 순서를 지키므로(안정 정렬), 나머지는 건드리지 않습니다.

### 3-3. 안전한 저장: save

```python
def save(path, state):
    """임시 파일에 다 쓴 뒤 바꿔 넣는다. 쓰다가 오류가 나면 원래 파일이 그대로 남는다."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".ops_", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            json.dump(state, f, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise
```

1. 같은 폴더에 임시 파일을 만들고 거기에 **끝까지** 씁니다.
2. 다 쓰면 `os.replace` 로 원래 파일과 바꿔 넣습니다. 이 바꿔 넣기는 한 번에 일어나서, 중간 상태(반쯤 쓴 파일)가 남지 않습니다.
3. 쓰는 중에 오류가 나면 임시 파일만 지우고 오류를 다시 올립니다. 원래 파일은 손대지 않았으니 그대로입니다.

16-2 의 사고(파일을 쓰기 모드로 열자마자 내용이 지워짐)와 정반대 방식입니다.

### 3-4. 잠금 잡기: acquire

```python
def acquire(state, task, area, step=""):
    ok, why = can_start(state, task, area)
    if state.get("lock"):
        raise OpsError(why[0])
    state["lock"] = {"task": task, "area": area, "since": now(), "step": step, "waiting": None}
    _log(state, f"잠금 {task} {area} {step}".strip())
    return why        # R2 경고는 지휘자가 이미 물어본 뒤일 수 있으므로 돌려만 줌
```

잠금이 이미 있으면(R1) 오류로 멈춥니다. 하지만 미반영과 겹침(R2)은 **막지 않고 경고만** 돌려줍니다. 지휘자가 사용자에게 "먼저 반영 / 알고 진행"을 물었고 사용자가 "알고 진행"을 골랐을 수 있기 때문입니다. 판단은 사람이 하고, 도구는 사실을 알립니다.

## 4. 명령으로 쓰기

지휘자와 사람이 모두 같은 명령을 씁니다.

```powershell
python tools\review\ops_state.py status
python tools\review\ops_state.py check ebsi-add ebsi:h1
python tools\review\ops_state.py lock take ebsi-add ebsi:h1 --step "0 사전 점검"
python tools\review\ops_state.py lock step "5 원본 대조" --waiting G3
python tools\review\ops_state.py lock clear
python tools\review\ops_state.py pending add P-20261214-2 ebsi:h1 "h1 stale 4행" --step "06 --refresh"
python tools\review\ops_state.py pending done P-20261214-2 --note "06 실행함"
```

`check` 는 시작 가능하면 종료 코드 0, 아니면 1 을 냅니다. 16-2 의 `ready` 와 같은 약속이라서 지휘자 지시서에 "종료 코드 1 이면 멈춘다" 한 줄로 쓸 수 있습니다.

## 5. 결과

```text
Ran 18 tests in 0.018s
OK
Ran 523 tests in 17.278s
OK
```

| 항목 | 결과 |
|---|---|
| 새 테스트 | 18개 (파일 3, 시작 가능 7, 잠금 2, 미반영 3, 순서 2, 명령 1) |
| 전체 | 523개 통과 (505 + 18) |

## 직접 해 보기

스크래치 폴더의 상태 파일로 해 보면 실제 `data/review/ops_state.json` 을 건드리지 않습니다.

```powershell
cd D:\math2026113-_pdf\math20261127
$env:PYTHONIOENCODING = "utf-8"
$f = "$env:TEMP\ops_try.json"
python tools\review\ops_state.py --file $f pending add P-1 ebsi:h1 "연습용 미반영" --step "06 --refresh"
python tools\review\ops_state.py --file $f check ebsi-add ebsi:h1
python tools\review\ops_state.py --file $f check ebsi-add ebsi:h3
python tools\review\ops_state.py --file $f pending done P-1
python tools\review\ops_state.py --file $f check ebsi-add ebsi:h1
```

- 두 번째 명령은 멈춤(종료 코드 1), 세 번째는 시작 가능, 마지막은 시작 가능이 나와야 합니다. 왜 그런지 R1·R2 로 설명해 보세요.
- `test_decision_item_does_not_block` 을 지우면 어떤 잘못된 동작을 놓치게 될까요?
