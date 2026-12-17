이 쪽은 첫 번째 작업자를 만드는 기록입니다. 14장의 10~19번 스크립트를 **새 회차 하나에만** 안전하게 돌리는 절차를 스킬(`/ebsi-add`)로 적고, 사람이 놓치기 쉬운 셈은 점검 도구(`ebsi_add_check.py`)에 맡겼습니다.

## 이 쪽에서 배울 것

- "PDF 를 올리면 학생이 바로 푸는 에이전트"를 그대로 만들지 않고, 사람이 꼭 봐야 할 곳을 남긴 이유
- 스킬 지시서의 구조: 머리말, 금지 사항(이유와 함께), 단계별 통과 조건
- AI 의 말 대신 **프로그램의 종료 코드**로 다음 단계를 정하는 방법
- 테스트를 먼저 쓰고, **진짜 데이터에 돌려 규칙을 다듬는** 과정
- 이미 처리한 회차로 하는 **리허설**

## 다룰 소스코드

- `.claude/skills/ebsi-add/SKILL.md` — 작업 지시서 (새 파일, 약 130줄)
- `tools/review/ebsi_add_check.py` — 점검 도구 (새 파일, 약 290줄)
- `tests/test_ebsi_add_check.py` — 테스트 23개 (새 파일)
- `tools/ebsi_add_skill_plan.md` — 계획서

## 1. 처음 질문과 답

사람이 물었습니다.

```text
모의고사 시험을 친 후 시험지를 pdf 파일로 업로드하면 학생은 추가된 모의고사 문제를
풀 수 있는 Agent 를 만들 수 있니?
```

도우미의 답 요지는 "만들 수 있다. 하지만 앱의 업로드 버튼 하나로 끝나는 완전 자동은 권하지 않는다"였습니다. 이유는 셋입니다.

1. **정답·해설 정확도.** 14장에서 보았듯 수식 복원·정답표 대조·그림 자르기가 가끔 틀립니다. 같은 날에도 머리글이 붙은 문항 그림, 빠진 해설 그림 11장이 발견됐습니다. 정답이 틀린 채 학생에게 나가는 것이 가장 큰 사고입니다.
2. **Space 의 한계.** 변환에는 PDF 글꼴 표와 내 PC 의 도구가 필요하고 시간도 걸립니다. 무료 Space 에서 돌리기에는 무겁습니다.
3. **외부 쓰기는 사람이.** DB 적재와 Storage 업로드는 지금처럼 사람이 하는 것이 안전합니다.

그래서 **내 PC 에서 도는 Claude Code 스킬**로 만들기로 했습니다. 관리자는 PDF 를 넣고 `/ebsi-add` 를 입력합니다. 변환·대조·그림·태깅·회귀 확인은 에이전트가 하고, 관리자는 에이전트가 표시한 문항만 확인한 뒤 업로드·적재 명령 3줄을 실행합니다.

## 2. 계획서에서 정한 것

AGENTS.md 의 규칙대로 코드를 쓰기 전에 계획서(`tools/ebsi_add_skill_plan.md`)를 먼저 썼습니다. 핵심은 단계마다 **통과 조건**을 정한 표입니다.

| 단계 | 실행 | 통과 조건 (못 넘으면 멈추고 보고) |
|---|---|---|
| 0 사전 점검 | 파일 이름·짝, 이미 적재된 회차인지 | 새 회차임 |
| 1 문항 나누기 | 10 `--pdf` | 문항 30개 |
| 2 수식 코드 | 11 | 변환표에 없는 코드 0 |
| 4 정답·해설 | 13 `--pdf` | 정답표 30/30 |
| 5 원본 대조 | 14 show → 30문항 모두 비교 | 다르면 고친 안을 보이고 승인 뒤 fix |
| 6~7 그림 | 15·18 `--pdf` | 두 조각 문항 이미지 눈으로 확인 |
| 8 태깅 | 16 | 30문항 모두 |
| 9 적재 파일 | `ready` → 17 `--out` → `split` → 06 `--dry-run` | 기존 행 그대로, 새 행 30개 |
| 10 업로드 폴더 | `upload` | 빠진 그림 0 |

5단계에 대해 도우미가 앞서 한 말을 바로잡은 부분도 계획서에 남겼습니다. 처음에는 "관리자는 의심 문항만 보면 된다"고 했는데, 지금 적재된 2,940문항은 모두 **해설 원본 대조 100%**를 거쳐 `verified=true` 가 붙었습니다. 새 회차도 같은 기준이어야 합니다. 그래서 **30문항 전체 대조는 에이전트가 하고, 관리자는 에이전트가 다르다고 표시한 문항만** 보도록 고쳤습니다.

계획서 5절에는 그날 발견했지만 아직 고치지 않은 문제 4건을 어떻게 다룰지도 적었습니다. 예를 들어 18번 스크립트는 회차 폴더의 해설 그림을 모두 지우므로, 스킬은 언제나 `--pdf` 로 새 회차 파일만 처리하게 고정했습니다.

## 3. 스킬 지시서

스킬은 프로그램이 아니라 **Claude 가 읽는 글**입니다. 맨 위 머리말이 언제 이 스킬을 쓸지 정합니다.

```markdown
---
name: ebsi-add
description: 새 EBSi 모의고사 회차(고1·고2·고3)의 문제지·해설 PDF 를 학생이 풀 수 있는
  문항 적재 파일로 만든다. … "모의고사 추가", "새 회차 넣기", "/ebsi-add" 요청에 쓴다.
---
```

- `name` 이 `/ebsi-add` 라는 명령 이름이 됩니다.
- `description` 은 Claude 가 사용자의 말을 듣고 "이 스킬을 꺼낼 때인가?"를 판단하는 기준입니다.

가장 공을 들인 부분은 **하지 말 것**입니다. 금지만 적지 않고 **이유**를 함께 적었습니다. 이유를 알아야 비슷한 다른 상황에서도 바르게 판단합니다.

```markdown
- **`--dir` 실행 금지.** 10·12·13·15·18 은 언제나 `--pdf` 로 새 회차 파일만 처리한다.
  18 은 회차 폴더의 `s*_fig*.png` 를 지우므로 `--dir` 로 돌리면 2021_11_hs3·2023_11_hs3 의
  손으로 자른 해설 그림이 사라진다.
- **정답·해설을 추측으로 고치지 않는다.** 원본 PDF 그림과 다르다는 근거가 있을 때만,
  고친 안을 보여 주고 사용자 승인 뒤 `14 fix`.
```

단계마다 Claude 의 말("다 잘 됐어요")이 아니라 **점검 도구가 낸 종료 코드**로 다음 단계로 갈지 정합니다.

```markdown
- `ready` 가 종료 코드 1 이면 17 을 돌리지 않는다.
- 17 은 **반드시 `--out` 으로** 새 파일에 쓴다(기존 `ebsi_h<N>.jsonl` 을 덮지 않게).
```

17번은 그 학년의 **모든 회차**를 다시 만들기 때문에, 기존 적재 파일을 덮으면 비교할 원본이 사라집니다. 그래서 새 파일(`_new_ebsi_hN.jsonl`)에 쓰게 하고, 비교가 통과한 뒤에만 바꿔 넣습니다.

## 4. 점검 도구: 세고, 비교하고, 막기

AI 는 "30문항 다 있어요"라고 말할 수 있지만, 세는 일은 프로그램이 더 정확합니다. 점검 도구에는 명령이 다섯 개 있습니다.

```text
python tools\review\ebsi_add_check.py new --grade 1      새 회차(문제지·해설 짝) 찾기
python tools\review\ebsi_add_check.py items 2026_03_hs1  번호·정답·대조·태그 보고 (멈추지 않음)
python tools\review\ebsi_add_check.py ready 2026_03_hs1  17 전 관문 (막을 것 있으면 종료 코드 1)
python tools\review\ebsi_add_check.py split --old … --new … --exams … --out …   기존 행 비교, 새 행만 뽑기
python tools\review\ebsi_add_check.py upload --add … --out …                    그림을 업로드 폴더로
```

### 4-1. 번호 세기

```python
def check_numbers(rows, expect=N_ITEMS):
    """번호가 1~expect 를 빠짐·중복 없이 채우는지."""
    nums = [int(r["number"]) for r in rows]
    problems = []
    missing = [n for n in range(1, expect + 1) if n not in nums]
    if missing:
        problems.append(f"빠진 번호: {missing}")
    dup = sorted({n for n in nums if nums.count(n) > 1})
    if dup:
        problems.append(f"중복 번호: {dup}")
```

- 1부터 30까지 "있나?"를 하나씩 확인해 빠진 번호를 찾고, 두 번 나온 번호도 찾습니다.
- `int(r["number"])` 로 바꾸는 이유는 파일에 따라 번호가 숫자 `5` 이기도 하고 글자 `"5"` 이기도 하기 때문입니다. 파이썬에서 둘은 서로 다른 값입니다.
- 이 함수는 고치지 않고 **문제 목록만** 돌려줍니다. 판단은 사람과 지휘자가 합니다.

### 4-2. 가장 중요한 안전장치: 기존 행 비교

```python
def split_rows(old_rows, new_rows, new_exams, expect=N_ITEMS):
    problems = []
    old = {r["source_ref"]: r for r in old_rows}       # 문항 이름 → 행
    new = {r["source_ref"]: r for r in new_rows}
    for ref, r in old.items():                          # (1) 기존 행은 그대로여야 함
        if ref not in new:
            problems.append(f"{ref}: 기존 행이 새 파일에서 사라짐")
            continue
        diff = _diff_keys(r, new[ref])
        if diff:
            problems.append(f"{ref}: 기존 행이 바뀜 ({', '.join(diff)})")
    add = [r for ref, r in new.items() if ref not in old]   # 예전에 없던 행 = 새 회차
```

- 예전 파일과 새 파일을 문항 이름(`2025_10_hs1_q05` 같은 `source_ref`)으로 짝지어 한 행씩 비교합니다.
- `_diff_keys` 는 어느 열이 다른지 알려 줍니다. 그래서 "answer 가 바뀜", "source_meta 가 바뀜"처럼 정확히 보고됩니다.

비교에서 하나만 뺐습니다.

```python
IGNORE = ("embedding",)   # 임베딩은 계산 오차가 있을 수 있어 비교에서 뺌
```

임베딩은 문장을 숫자 1024개로 바꾼 것(14-6)인데, 다시 계산하면 소수점 끝자리가 다를 수 있습니다. 그런 차이로 매번 멈추면 도구를 쓸 수 없습니다.

함수 끝에서는 17번이 놓치는 것을 막습니다.

```python
    stale = [r["source_ref"] for r in add
             if (r.get("source_meta") or {}).get("visual_check") not in ("verified", "fixed")]
    if stale:                       # (4) 17 은 stale 이어도 만들므로 여기서 막음
        problems.append(f"원본 대조 안 끝난 행: {stale}")
```

17번은 해설을 원본과 대조하지 않았어도 적재 파일을 만듭니다(14-4 에서 발견). 17번을 고치지 않고 **뒤에서 한 번 더 확인하는 관문**을 둔 것입니다.

### 4-3. 그림 경로 모으기

```python
def image_paths(r):
    meta = r.get("source_meta") or {}
    cand = [r.get("item_image_path"), r.get("figure_path"), *(r.get("figure_paths") or []),
            *(meta.get("solution_figure_paths") or [])]
    out = []
    for p in cand:
        if p and p not in out:      # 빈 값·중복 빼기
            out.append(p)
    return out
```

한 문항의 그림 주소는 네 군데(문항 전체 그림, 대표 그림, 그림 목록, 해설 그림)에 흩어져 있습니다. 하나라도 업로드에서 빠지면 학생 화면에 그림 실패가 뜹니다(15-1). 그래서 넷을 한 줄로 모아 빠짐없이 복사하고, 복사한 뒤 다시 확인합니다.

## 5. 테스트 먼저

구현 전에 테스트 파일을 먼저 쓰고 돌렸습니다. 모듈이 없으니 당연히 실패합니다.

```text
Ran 1 test in 0.000s
FAILED (errors=1)
```

테스트는 진짜 데이터를 건드리지 않고 임시 폴더에 가짜 행을 만들어 시험합니다.

```python
def row(exam, n, **kw):
    """적재 파일 한 행을 흉내 낸 것."""
    r = {"source_ref": f"{exam}_q{n:02d}", "answer": "1", "stem_md": f"문항 {n}", …}
    r.update(kw)        # 테스트마다 바꾸고 싶은 칸만 덮어쓰기
    return r
```

가장 중요한 테스트는 **기존 문항의 정답이 몰래 바뀌는 사고**입니다.

```python
    def test_existing_row_changed_is_blocked(self):
        self.new_rows[4] = dict(self.new_rows[4], answer="2")   # 기존 회차 5번 정답이 바뀜
        add, problems = ck.split_rows(self.old, self.new_rows, ["2026_03_hs1"])
        self.assertTrue(any("2025_10_hs1_q05" in p and "answer" in p for p in problems))
```

일부러 사고를 만들고(5번 정답 1 → 2), 도구가 "q05 의 answer 가 바뀜"이라고 **정확히 짚는지** 봅니다. 진짜 사고가 나기 전에 가짜 사고로 경보기를 시험하는 셈입니다.

구현 뒤 처음 결과는 17개 통과였습니다.

```text
Ran 17 tests in 0.030s
OK
```

## 6. 진짜 데이터에 돌려 규칙 다듬기

가짜 데이터로 만든 규칙은 진짜 데이터에 돌려 봐야 다듬어집니다. 읽기만 하는 명령으로 실제 98회차를 점검했고, 생각하지 못한 경우가 두 번 나왔습니다.

### 6-1. 11월 홀수형 보조 파일

```text
적재된 회차 42개 (ebsi_h3.jsonl)
[확인할 것]
  - 2021_11_hs3_problem_odd.pdf: 이름 규칙(YYYY_MM_hsN_problem.pdf / _solution.pdf)과 다름
  - 2021_11_hs3_solution_.pdf: 이름 규칙(…)과 다름
  …
```

고3 폴더에는 이미 적재된 11월 회차의 보조 PDF(홀수형)가 함께 있습니다. 새 회차를 찾는 데 방해만 되므로, **적재된 회차에 딸린 파일은 건너뛰는** 테스트를 먼저 추가하고 고쳤습니다.

```python
        if p.name[:11] in loaded:          # 적재된 회차의 보조 파일(예: 11월 _problem_odd.pdf)
            continue
```

### 6-2. 정답표와 해설 마지막 값이 다른 6문항

```text
98 exams; blocked: {'2020_03_hs2': ['정답표와 해설 결론이 다름(answer_check=mismatch): [25]'],
                    '2021_10_hs3': [… [22]], '2023_09_hs2': [… [29]], '2023_09_hs3': [… [30]],
                    '2024_09_hs3': [… [20]], '2026_06_hs2': [… [30]]}
```

이미 대조가 끝난 회차인데 막혔습니다. 세 문항을 열어 보니 이유가 같았습니다.

```text
2020_03_hs2 25 integer 36 … verified | … $= 36$ [보충 설명] $x = 7$, $y = - 2$, $z = \frac{3}{2}$일 때 주어진 식이 성립한다.
2021_10_hs3 22 integer 108 … verified | … 최고차항의 계수가 $1$이므로 모순이다.
```

해설 끝에 [보충 설명]이나 경우 나누기가 붙어 있어서, 13번이 자동으로 뽑은 "마지막 값"이 정답과 달랐던 것입니다. 모두 사람이 원본 대조를 마친 문항이었습니다. 그래서 mismatch 는 **막는 문제가 아니라 대조 때 꼭 볼 참고**로 옮겼습니다.

```python
        if mis:                  # 참고용 신호: 해설 끝 [보충 설명] 때문에 생기기도 함
            info.append(f"정답표와 해설 마지막 값이 다름(answer_check=mismatch): {mis} -> 대조 때 … 꼭 비교")
```

이 결정은 테스트로 고정했습니다. 나중에 누가 실수로 다시 막는 문제로 옮기면 이 테스트가 실패합니다.

```python
    def test_mismatch_is_info_not_block(self):
        block, info = self.make({25: {"answer_check": "mismatch"}})
        self.assertEqual(block, [])                                        # 막지 않음
        self.assertTrue(any("mismatch" in x and "25" in x for x in info))  # 하지만 알려 줌
```

다시 돌린 결과는 이렇습니다.

```text
98 회차, 막힘: {}
```

### 6-3. 작업 중 실수 하나

규칙을 고치는 중에 도우미가 Python 한 줄을 잘못 써서(`open()` 의 `newline` 인자에 잘못된 값) 점검 도구 파일이 **빈 파일**이 됐습니다. 파일을 쓰기 모드로 연 뒤 오류가 나서 내용이 지워진 것입니다. 테스트가 곧바로 실패해 바로 알 수 있었고, 같은 내용을 다시 쓴 뒤 테스트를 모두 다시 통과시켰습니다.

교훈은 두 가지입니다. **테스트가 있으면 사고를 바로 안다.** 그리고 **긴 수정은 한 줄짜리 셸 명령보다 파일 편집 도구로** 하는 편이 안전합니다.

## 7. 리허설: 이미 있는 회차를 새 회차인 척

진짜 새 회차가 없으니, 이미 적재된 회차 하나를 "없던 것"으로 치고 9~10단계를 돌렸습니다. 결과가 지금 적재 파일의 그 회차 30행과 똑같으면 통과입니다. 저장소 파일은 하나도 바꾸지 않고 스크래치 폴더에만 썼습니다.

```python
stored = ck.read_jsonl(f'data/ebsi/load/ebsi_h{g}.jsonl')
old = [r for r in stored if ck.exam_of(r) != ex]          # 이 회차가 아직 없던 때인 척
new = ck.read_jsonl(f'{S}/new_h{g}.jsonl')                  # 17 --out 으로 다시 만든 것
add, probs = ck.split_rows(old, new, [ex])
```

```text
1 2025_10_hs1 문제: ['2021_11_hs1_q30: 기존 행이 바뀜 (source_meta)', …] | 새 행 30 | 저장본과 같음 30
3 2024_06_hs3 문제: [] | 새 행 30 | 저장본과 같음 30
복사 61장 -> …\reh\up
```

- **고3**: 문제 0, 새 30행이 저장본과 모두 같음, 그림 61장 복사, 06 `--dry-run` 정상. 통과입니다.
- **고1**: 새 30행은 같았지만 기존 4행이 바뀌었다고 멈췄습니다. 무엇이 다른지 확인했습니다.

```text
2021_11_hs1_q30 {'visual_check': ('stale', 'verified')}
2022_09_hs1_q30 {'visual_check': ('stale', 'verified')}
2023_11_hs1_q15 {'visual_check': ('stale', 'verified')}
2023_11_hs1_q30 {'visual_check': ('stale', 'verified')}
```

해설을 다시 대조해 `stale` 을 `verified` 로 바꿨지만 아직 적재 파일과 DB 에 반영하지 않은 4행입니다. 도구가 맞게 잡았습니다. 이 결과가 16-1 4절에서 말한 "두 일이 부딪히는 지점"이고, 다음 쪽의 상태 기록(ops_state)을 만든 직접적인 이유입니다.

## 8. 결과

| 항목 | 결과 |
|---|---|
| 새 테스트 | 23개 (번호 2, 새 회차 찾기 4, 대조 상태 1, 기존 행 비교 6, 그림 3, 두 조각 1, 파일 1, 회차 보고 5) |
| 전체 테스트 | 505개 통과 (이전 482 + 23) |
| 실제 98회차 | 막힘 0 |
| 리허설 | 고3 통과, 고1 은 미반영 4행으로 멈춤(옳은 멈춤) |
| 앱 코드 | 바뀌지 않음 |

## 직접 해 보기

```powershell
cd D:\math2026113-_pdf\math20261127
$env:PYTHONIOENCODING = "utf-8"
python -m unittest tests.test_ebsi_add_check -v
python tools\review\ebsi_add_check.py new --grade 1
python tools\review\ebsi_add_check.py items 2024_06_hs3
```

- 테스트는 `Ran 25 tests … OK` 입니다. 8절 표의 23개에 16-7 에서 더한 2개(보기 그림 알림)가 붙었습니다(1권 실습 압축파일 12-15 판으로 확인).
- 마지막 명령을 돌리면 참고에 "두 조각 문항 이미지: 22번, 23번"이 나옵니다. 14-5 에서 말한 머리글 그림 문제를 도구가 찾아낸 것입니다.
- `tools/review/ebsi_add_check.py` 에서 `IGNORE = ("embedding",)` 를 `IGNORE = ()` 로 바꾸면 테스트 가운데 무엇이 실패할지 먼저 예상한 뒤 돌려 보세요(답: `test_embedding_difference_ignored`). 확인한 뒤에는 원래대로 되돌립니다.
