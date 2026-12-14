학생이 단원과 시작 난이도를 고르면 **세션**이 시작됩니다. 한 세션은 3~8문제입니다. 엔진은 문제마다 다음 두 가지를 정합니다. 다음 문제를 어느 난이도에서 낼지(사다리), 틀린 문제를 언제 다시 낼지(재도전)입니다. 이 쪽은 그 규칙과, 정답이 학생에게 언제 가는지를 다룹니다.

## 이 장에서 배울 것

- 맞히면 한 단계 위, 같은 난이도에서 2번 연속 틀리면 한 단계 아래
- 틀린 문제는 다른 문제 2개 뒤에 다시, 다시 풀기를 2번 다 틀리면 '반복 오답'
- 세션 종료 규칙(3~8문제)
- 정답 공개 시점(`public_view` / `reveal`)

## 1. 세션 상태

```python
@dataclass
class Session:
    unit_id: str
    requested_level: str
    level: str
    rules: Rules
    asked: list[str] = field(default_factory=list)
    log: list[dict] = field(default_factory=list)
    retry: list[dict] = field(default_factory=list)      # {"qid", "attempts", "since"}
    stuck: list[str] = field(default_factory=list)       # 반복 오답
    recovered: list[str] = field(default_factory=list)   # 재도전으로 해결
    flags: set[str] = field(default_factory=set)         # thin:high 같은 교사용 표시
    streak_wrong: int = 0
    finished: bool = False
    pending: str | None = None                            # 지금 풀고 있는 문항 id
```

| 필드 | 뜻 |
|---|---|
| `level` | 지금 사다리 난이도 |
| `asked` | 이번 세션에 낸 문항(같은 문제를 다시 내지 않기 위해) |
| `retry` | 다시 풀 문제 대기열. `attempts` = 다시 풀어서 틀린 횟수, `since` = 그 뒤 푼 다른 문제 수 |
| `stuck` / `recovered` | 반복 오답 / 다시 풀어서 맞힌 문제 |
| `streak_wrong` | 같은 난이도에서 연속으로 틀린 수 |
| `pending` | 화면에 떠 있는, 아직 답하지 않은 문제 |

세션은 `start_session` 으로 만듭니다(08-3 의 `_nearest_usable` 로 시작 난이도 확인). 한 학생의 한 번 풀이는 `app/tutor.py` 가 Session 하나를 담은 사전으로 들고 다닙니다.

## 2. 다음 문제 고르기: next_question

```python
def next_question(s: Session, pool: Pool, seen: Iterable[str] = (), rng: random.Random | None = None):
    """다음 문제를 (문항, 'ladder' | 'retry') 로 돌려준다. 더 낼 문제가 없으면 None 이고 세션은 끝난 것으로 표시된다."""
    rng = rng or random.Random()
    if s.finished:
        return None
    seen = set(seen)
    if pool.hidden:                                       # 풀던 중에 숨긴 문항(오류 신고)은 내지 않는다
        if s.pending in pool.hidden:
            s.asked.append(s.pending) if s.pending not in s.asked else None
            s.pending = None
        s.retry = [r for r in s.retry if r["qid"] not in pool.hidden]
    if s.pending:                                         # 아직 안 푼 문제가 있으면 그대로 다시 보여 줌
        q = pool.by_id[s.pending]
        return q, ("retry" if any(r["qid"] == s.pending for r in s.retry) else "ladder")

    r = _due_retry(s)
    if r is None and s.retry and not _ladder_candidates(s, pool):   # 낼 새 문제가 없으면 남은 재도전을 앞당긴다
        r = s.retry[0]
    if r is not None:
        s.pending = r["qid"]
        return pool.by_id[r["qid"]], "retry"

    cands = _ladder_candidates(s, pool)
    if not cands:
        s.finished = True
        s.flags.add("pool_exhausted")
        return None
    fresh = [q for q in cands if q["id"] not in seen] or cands          # 예전에 푼 적 없는 문제를 우선
    q = rng.choice(fresh)
    s.pending = q["id"]
    return q, "ladder"
```

고르는 순서는 이렇습니다.

1. **숨긴 문항 정리.** 풀던 중에 다른 학생의 신고로 문항이 숨겨지면, 화면의 문제와 대기열에서 뺍니다.
2. **답하지 않은 문제가 있으면 그대로.** 화면이 `next_question` 을 다시 불러도 같은 문제가 나옵니다. 다시 부르는 것만으로 어려운 문제를 피하지 못하게 하기 위함입니다(테스트 `test_pending_question_is_stable`).
3. **때가 된 재도전 먼저.** `since` 가 `retry_gap`(2) 이상인 문제가 있으면 그것을 냅니다. 새로 낼 문제가 바닥났으면 기다리지 않고 남은 재도전을 앞당깁니다.
4. **사다리 문제.** 지금 난이도에서 아직 안 낸 문항 중 하나를 무작위로 고릅니다. 그 칸이 비었으면 `_ladder_candidates` 가 가까운 난이도(08-3 과 같은 순서)로 옮기고 `level_fallback:` 표시를 남깁니다.

```python
def _due_retry(s: Session) -> dict | None:
    for r in s.retry:
        if r["since"] >= s.rules.retry_gap:
            return r
    return None
```

**`seen` 은 엔진에만 있습니다.** `next_question` 은 예전 세션에서 푼 문제(`seen`)를 피하는 기능이 있지만, 12-10 현재 화면 쪽(`app/tutor.py` 의 `current`)은 `seen` 을 넘기지 않습니다. 그래서 같은 단원을 다시 고르면 지난번에 푼 문제가 다시 나올 수 있습니다. 풀이 기록에서 문항 id 를 모아 넘기면 쓸 수 있는 기능으로 남겨 두었습니다.

## 3. 답 기록: record_answer

```python
def record_answer(s: Session, pool: Pool, response: Any) -> dict:
    """현재 문제에 대한 응답을 채점하고 사다리·재도전 상태를 갱신한다. 정답·해설은 결과에 담겨 나간다."""
    if not s.pending:
        raise RuntimeError("풀고 있는 문제가 없습니다. next_question() 을 먼저 부르세요.")
    q = pool.by_id[s.pending]
    qid = s.pending
    s.pending = None
    ok = grade(q, response)
    entry = next((r for r in s.retry if r["qid"] == qid), None)
    phase = "retry" if entry else "ladder"
    before = s.level
    s.asked.append(qid) if qid not in s.asked else None

    for r in s.retry:                                      # 다른 문제를 하나 푼 것으로 센다
        if r is not entry:
            r["since"] += 1

    if phase == "ladder":
        if ok:
            s.streak_wrong = 0
            i = LEVELS.index(s.level)
            if i < 2:
                nxt = LEVELS[i + 1]
                if nxt in pool.usable_levels(s.unit_id, s.rules):
                    s.level = nxt
                else:
                    s.flags.add(f"thin:{nxt}")
        else:
            s.streak_wrong += 1
            s.retry.append({"qid": qid, "attempts": 0, "since": 0})
            if s.streak_wrong >= s.rules.down_after_wrongs and LEVELS.index(s.level) > 0:
                s.level = LEVELS[LEVELS.index(s.level) - 1]
                s.streak_wrong = 0
    else:
        if ok:
            s.retry.remove(entry)
            s.recovered.append(qid)
        else:
            entry["attempts"] += 1
            entry["since"] = 0
            if entry["attempts"] >= s.rules.max_retry_attempts:
                s.retry.remove(entry)
                s.stuck.append(qid)

    s.log.append({"qid": qid, "phase": phase, "level": before, "correct": ok})
    total = len(s.log)
    if total >= s.rules.max_problems or (total >= s.rules.min_problems and not s.retry):
        s.finished = True
    return {"correct": ok, "phase": phase, "level_before": before, "level_after": s.level,
            "done": s.finished, "reveal": reveal(q)}
```

| 상황 | 사다리 문제(`ladder`) | 다시 풀기(`retry`) |
|---|---|---|
| 맞힘 | 한 단계 위로(위 난이도 카드가 열려 있을 때). '상' 이면 그대로 | 대기열에서 빼고 `recovered` 에 |
| 틀림 | 같은 난이도에 머물고 대기열에 넣음. 연속 2번째 틀림이면 한 단계 아래 | `attempts` +1, `since` 0 으로. 2번째 틀림이면 `stuck` 에 |
| 난이도 | 바뀔 수 있음 | **바뀌지 않음** |

- **다시 풀기는 사다리 난이도를 바꾸지 않습니다.** 다시 풀기는 "아까 그 문제를 이제 아는가" 를 보는 것이지 실력 단계를 재는 것이 아니기 때문입니다.
- 반복 오답이 되려면 같은 문제를 **세 번** 틀려야 합니다. 처음 한 번(사다리), 다시 풀기 두 번(`max_retry_attempts` 2)입니다.
- 위 난이도 카드가 닫혀 있으면(문항 없음) 올라가지 않고 `thin:<난이도>` 표시만 남깁니다.

## 4. 한 세션 따라가기

가짜 문항(하·중·상 각 12개)으로 '중' 에서 시작해, 사다리 문제는 `O X X O O` 순서로 답하고 다시 풀기는 모두 틀리게 한 실제 결과입니다.

```
1번 mid-2    ladder mid->high O 재도전대기 [] 끝 False
2번 high-9   ladder high->high X 재도전대기 [('high-9', 0, 0)] 끝 False
3번 high-1   ladder high->mid  X 재도전대기 [('high-9', 0, 1), ('high-1', 0, 0)] 끝 False
4번 mid-5    ladder mid->high O 재도전대기 [('high-9', 0, 2), ('high-1', 0, 1)] 끝 False
5번 high-9   retry  high->high X 재도전대기 [('high-9', 1, 0), ('high-1', 0, 2)] 끝 False
6번 high-1   retry  high->high X 재도전대기 [('high-9', 1, 1), ('high-1', 1, 0)] 끝 False
7번 high-2   ladder high->high O 재도전대기 [('high-9', 1, 2), ('high-1', 1, 1)] 끝 False
8번 high-9   retry  high->high X 재도전대기 [('high-1', 1, 2)] 끝 True
stuck ['high-9'] recovered [] final high flags []
```

(대기열 표기: `(문항, attempts, since)`)

| 번 | 일어난 일 |
|---|---|
| 1 | '중' 을 맞혀 '상' 으로 |
| 2 | '상' 에서 틀림 → '상' 에 머물고 high-9 를 대기열에 |
| 3 | '상' 에서 연속 2번째 틀림 → '중' 으로 내려가고 high-1 도 대기열에 |
| 4 | '중' 을 맞혀 다시 '상' 으로. high-9 는 그 뒤 2문제를 풀어 `since` 2 |
| 5 | high-9 다시 풀기(때가 됨). 틀려서 `attempts` 1 |
| 6 | high-1 다시 풀기. 틀려서 `attempts` 1 |
| 7 | 사다리 문제 '상' 을 맞힘. 이미 '상' 이라 그대로 |
| 8 | high-9 세 번째 틀림 → **반복 오답**. 8문제를 채워 세션 끝 |

8번에서 `max_problems` 에 닿아 세션이 끝났으므로 high-1 은 대기열에 남은 채 끝납니다. 세션 요약의 `pending_retry` 에 high-1 이 남아, 교사는 "다시 풀 기회를 다 쓰지 못한 문제" 도 볼 수 있습니다.

## 5. 끝내는 규칙

```python
    total = len(s.log)
    if total >= s.rules.max_problems or (total >= s.rules.min_problems and not s.retry):
        s.finished = True
```

- 3문제 이상 풀었고 다시 풀 문제가 없으면 끝납니다. 처음 세 문제를 모두 맞히면 3문제로 끝납니다.
- 다시 풀 문제가 남아 있으면 3문제를 넘겨서도 계속합니다. 틀린 문제를 확인하지 않고 끝내지 않게 하려는 것입니다.
- 8문제가 되면 남은 재도전이 있어도 무조건 끝납니다. 한 번에 너무 오래 붙잡아 두지 않기 위함입니다.
- 낼 문제가 바닥나도 끝납니다(`pool_exhausted`).

## 6. 정답은 언제 학생에게 가는가

```python
PUBLIC_FIELDS = ("id", "qtype", "stem_md", "choices", "figure_description", "figure_path",
                 "figure_paths", "item_image_path", "show_item_image")     # 문제 그림·문항 이미지(정답 없음)


def public_view(q: dict) -> dict:
    """학생 화면용: 정답·해설·출처·검수 정보는 빼고 보낸다. multi=True 면 복수 선택 문제."""
    v = {k: q.get(k) for k in PUBLIC_FIELDS}
    v["multi"] = q.get("qtype") == "multiple_choice" and "," in str(q.get("answer", ""))
    return v


def reveal(q: dict) -> dict:
    """채점이 끝난 뒤에만 내보내는 정보."""
    return {"answer": q.get("answer"), "answer_display": q.get("answer_display"),
            "solution_md": q.get("solution_md") or None,
            "solution_ready": bool(q.get("solution_md")),
            "solution_figure_paths": list(q.get("solution_figure_paths") or [])}   # 해설 그림은 채점 뒤에만
```

- `public_view` 는 **보낼 열을 적어 두는 방식**(허용 목록)입니다. "정답 열을 빼고 보낸다" 가 아니라 "이 열들만 보낸다" 입니다. 나중에 문항에 새 열이 생겨도 저절로 학생에게 가지 않습니다.
- `multi` 는 정답에 쉼표가 있는지만 알려 줍니다. 몇 번이 정답인지는 알려 주지 않습니다.
- 정답·해설·해설 그림은 `record_answer` 의 결과(`reveal`)에만 담깁니다. 학생이 답을 내기 전에는 화면 코드도 정답을 갖고 있지 않습니다.

```python
    def test_no_leak(self):
        v = public_view(mc("a", ans="1,5"))
        self.assertNotIn("answer", v)
        self.assertNotIn("solution_md", v)
        self.assertNotIn("source_meta", v)
        self.assertTrue(v["multi"])
        self.assertFalse(public_view(mc("b", ans="2"))["multi"])
```

세션이 끝나면 `summary` 가 교사용 요약을 만듭니다. 여기에도 정답과 문제 본문은 없습니다(테스트 `test_summary_has_no_answers`).

```python
def summary(s: Session) -> dict:
    """교사·학생 요약용. 정답이나 문제 본문은 담지 않는다."""
    return {
        "unit_id": s.unit_id, "requested_level": s.requested_level, "final_level": s.level,
        "answered": len(s.log), "correct": sum(1 for x in s.log if x["correct"]),
        "recovered": list(s.recovered), "stuck": list(s.stuck),
        "pending_retry": [r["qid"] for r in s.retry], "flags": sorted(s.flags), "log": list(s.log),
    }
```

엔진의 `stuck` 은 풀이 화면에서 바로 쓰입니다. `app/main.py` 의 `on_submit` 은 방금 낸 답으로 문제가 `stuck` 에 들어가면, 그 문제 아래에 같은 반 멘토를 안내합니다(09-1, 2권 03장).

```python
    if last and not last["correct"] and last["qid"] in sess.stuck:          # 방금 '반복 오답'이 됨
        out.update(mentor_offer(c, sess.unit_id, last["qid"]))
```

**주의: 담임 화면의 '반복 오답' 은 이 `stuck` 과 다른 계산입니다.** 세션 요약은 한 세션 단위의 기록이고, 담임·학생 대시보드의 반복 오답은 `app/store.py` 의 `stuck_items` 가 DB 의 풀이 기록 전체에서 다시 셉니다.

```python
def stuck_items(rows: list[dict], min_wrong: int = 2, active: set | None = None) -> dict[tuple, int]:
    """(학생, 문항) 중 틀린 횟수가 min_wrong 이상이고, 마지막 제출이 오답인 것 -> 틀린 횟수. (맞힌 뒤에는 해결된 것으로 본다)
```

| | 엔진 `stuck` | 대시보드 `stuck_items` |
|---|---|---|
| 범위 | 한 세션 안 | 그 학생의 모든 풀이 기록 |
| 조건 | 사다리 1번 + 다시 풀기 2번 모두 틀림 | 틀린 횟수 2 이상이고 마지막 제출이 오답 |
| 해결 | 없음(세션 끝) | 나중에 한 번 맞히면 목록에서 빠짐 |

세션이 여러 번에 걸쳐도 학생이 같은 문제를 계속 틀리고 있으면 교사가 알 수 있게, 대시보드는 기록 전체로 셉니다(09-4, 2권 04-2).

## 핵심 설명

- **사다리는 실력을, 재도전은 이해를 봅니다.** 사다리 문제의 정답 여부만 난이도를 바꾸고, 다시 풀기는 같은 문제를 이제 아는지만 확인합니다.
- **반복 오답은 교사에게 넘기는 신호입니다.** 세션 안에서는 같은 문제를 세 번 틀리면 더 내지 않고, 대시보드는 기록 전체에서 아직 해결하지 못한 문제를 모아 교사(또는 멘토)가 도와줄 차례라고 보여 줍니다.
- **정답은 허용 목록으로 막습니다.** 학생에게 가는 열을 적어 두면, 새 열이 생겨도 실수로 정답이 새지 않습니다.

## 직접 해 보기

1. 위 4절의 따라가기에서 다시 풀기를 모두 **맞히면** 어떻게 될지 표로 예측해 보세요. 몇 번째 문제에서 세션이 끝날까요?
2. `Rules(retry_gap=1)` 로 바꾸면 2번에서 틀린 high-9 가 몇 번째에 다시 나올지 예측해 보세요.
3. 2절의 `seen` 을 화면에서 쓰려면 무엇이 필요할까요? 풀이 기록(`data/sessions/*.answers.jsonl` 또는 DB 의 풀이 기록)에서 어떤 값을 모아 `next_question` 에 넘겨야 하는지 적어 보세요. (코드를 고치는 것은 이 프로젝트의 규칙대로 계획 → 승인 → 테스트 먼저입니다.)

## 2권에서 더 보기

- 2권 02-2 학생 화면: 다시 풀기와 정답 공개
- 2권 04-2 반복 오답 살피기
