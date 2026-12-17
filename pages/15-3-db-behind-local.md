15-1·15-2 는 코드가 틀린 경우였습니다. 이번에는 **코드도 데이터도 맞는데, 학생 화면만 틀린** 경우입니다. 고친 것이 운영까지 가지 않았기 때문입니다. 코드는 한 줄도 바꾸지 않았고, 대신 "어디까지 반영됐는가" 를 확인하는 습관이 생겼습니다.

## 이 장에서 배울 것

- 증상: 내 PC 에서 이미 고친 정답이 학생 화면에 그대로 나옴
- 원인: 로컬 파일 → 운영 DB → 배포된 앱, 세 곳 중 뒤의 둘이 뒤처짐
- `06` 의 기본 모드가 "성공" 이라고 말하면서 아무것도 바꾸지 않는 까닭
- `--refresh` 가 보내는 열과 보내지 않는 열
- 얼마나 뒤처졌는지 세고, SQL 표본으로 반영을 확인하는 법

## 다룰 소스코드

앱 저장소(`math20261127`) 기준 경로입니다. 반영 명령의 순서는 13-1 의 6절, `06`·`07` 의 사용법은 12-2 에 있으므로 여기서는 **뒤처짐이 생기는 곳**만 발췌합니다.

- `scripts/06_load_supabase.py` 의 `post_rows`, `CONTENT_COLS`, `main` 끝부분 — 기본 모드와 `--refresh`
- `app/data_source.py` 의 `COLUMNS`·`EBSI_COLUMNS` — 앱이 DB 에서 읽는 열
- `PROJECT_STATUS.md` — '미확인' 으로 남겨 둔 기록

## 1. 증상: 숫자로 적기

12-08 신고 12건 중 2건은 같은 말이었습니다(13-1 5절).

> 💬 "주관식 정답에 원문자 ② 가 붙어 있어요. 정답: ② 음의 상관관계"

중3 '상관관계'(M33) 단원의 AI Hub A `013136`·`013137` 이었습니다. 내 PC 의 파일을 열어 보니 이렇게 달랐습니다.

| 파일 | `013137` 의 `answer` |
|---|---|
| 원본 `aihub_A.jsonl` | ② `음의 상관관계` |
| 보정본 `aihub_A_fixed.jsonl`(21 이 만듦) | `음의 상관관계` |
| 학생 화면(운영 DB) | ② `음의 상관관계` |

보정본은 이미 맞았습니다. 학생 화면은 **원본** 값을 보여 주고 있었습니다. 같은 날 하나가 더 보였습니다. 관리자 화면에서 내려받은 신고 CSV 에 `source_ref` 열이 없었는데, 내 PC 의 코드는 이 열을 이미 내보내고 있었습니다. **배포된 앱도 옛 버전**이었던 것입니다.

## 2. 세 곳: 로컬·DB·배포

이 앱의 문항은 세 곳을 거쳐 학생에게 갑니다.

| 곳 | 무엇이 있나 | 다음 곳으로 옮기는 것 | 누가 |
|---|---|---|---|
| ① 내 PC(로컬) | `aihub_A_fixed.jsonl`, 코드 | `06` 적재 / 커밋·`deploy_hf.ps1` | 교사(사용자) |
| ② 운영 DB(Supabase) | `questions` 표 | 앱 시작 때 읽음 | — |
| ③ 배포된 앱(HF Space) | 실행 중인 코드, 메모리의 문항 | Restart | 교사(사용자) |

학생은 ③만 봅니다. ①에서 고친 것은 **두 번 옮겨야** 학생에게 닿습니다. 데이터는 `06`(①→②)과 Restart(②→③), 코드는 커밋·배포(①→③)입니다. 12-08 에는 두 길 모두 끝까지 가지 않았습니다.

그리고 Claude 는 ①만 고칩니다. ②와 ③에 쓰는 일(적재, 배포, Restart)은 교사가 직접 합니다. 그래서 ①을 고친 순간과 ②·③에 닿는 순간 사이에 **늘 시간 차가 있고**, 그 사이를 기록으로 이어야 합니다.

## 3. 왜 뒤처졌나

### 3-1. 기록은 있었지만 '확인' 이 없었다

12-08 이전의 `PROJECT_STATUS.md` 에는 이 줄이 있었습니다.

```text
4. 운영 확인이 필요한 항목(미확인): Storage `figures/aihub/b/` 그림 950장 업로드 여부,
   `db/007_mentoring.sql` 실행 여부(...), A 세트 23차 보정분 `06 --refresh --with-solution` 반영 여부.
```

할 일은 적혀 있었습니다. 하지만 '미확인' 은 끝내 '확인' 이 되지 않았고, 신고가 그 사실을 알려 주었습니다. **적어 둔 할 일은 확인한 결과로 닫아야** 기록이 제 역할을 합니다.

### 3-2. 기본 모드는 이미 있는 문항을 건드리지 않는다

`06` 을 다시 돌렸더라도 `--refresh` 를 빼먹으면 결과는 같습니다. `06` 의 기본 모드는 **새 문항만 넣는** insert-only 이기 때문입니다.

```python
# scripts/06_load_supabase.py
    def post_rows(self, rows: list[dict], refresh: bool, retries: int = 3) -> None:
        prefer = "resolution=merge-duplicates,return=minimal" if refresh else "resolution=ignore-duplicates,return=minimal"
        qs = urllib.parse.urlencode({"on_conflict": "source,source_ref"})
```

- `on_conflict=source,source_ref` — DB 의 `unique (source, source_ref)` 로 '같은 문항' 을 알아봅니다.
- 기본(`ignore-duplicates`) — 같은 문항이 이미 있으면 **조용히 건너뜁니다.** 오류가 아니므로 응답은 성공입니다.
- `--refresh`(`merge-duplicates`) — 같은 문항이 있으면 보낸 열로 **덮어씁니다.**

기본 모드가 이렇게 만들어진 것은 안전 때문입니다. 실수로 같은 파일을 두 번 올려도 검수 결과가 지워지지 않습니다. 대신 "전송 성공" 이 "반영됨" 을 뜻하지 않습니다. 그래서 `06` 은 끝에 이렇게 알려 줍니다.

```python
# scripts/06_load_supabase.py (main 끝)
    print(f"완료: 전송 성공 {sent}개 / 실패 {failed}개")
    print(f"적재 후 DB 의 {src or '해당'} 문항 수: {after if after is not None else '확인 못 함'}"
          + (f"  (이번에 새로 늘어난 수 {after - before})" if before is not None and after is not None else ""))
    if not a.refresh:
        print("※ 기본 모드는 이미 있는 문항을 건드리지 않습니다. '전송 성공'이 새로 늘어난 수보다 클 수 있습니다.")
```

보정본의 문항이 DB 에 모두 이미 있다면, 기본 모드로 다시 올렸을 때 "전송 성공 5555개 · 새로 늘어난 수 0" 이 나옵니다. **새로 늘어난 수가 0 이면, 아무것도 바뀌지 않은 것입니다.**

### 3-3. `--refresh` 도 모든 열을 보내지는 않는다

`--refresh` 는 '내용' 열만 보냅니다. 검수·게시 상태는 사람이 관리자 화면에서 바꾼 것일 수 있으므로 덮어쓰지 않습니다.

```python
# scripts/06_load_supabase.py
# --refresh 때 보내는 열: 내용만. 검수·게시 상태와 해설은 보내지 않아 기존 값이 유지됨
CONTENT_COLS = ("source", "source_ref", "source_meta", "grade_code", "unit_id", "difficulty", "qtype", "stem_md",
                "choices", "figure_description", "answer", "accepted_answers")
```

| 열 | 기본(새 문항) | `--refresh` | `--refresh --with-solution` |
|---|---|---|---|
| 문제·선택지·정답·단원·난이도(`stem_md`·`choices`·`answer`…) | 보냄 | 보냄 | 보냄 |
| `source_meta`(EBSi 해설 그림 목록 등) | 보냄 | 보냄 | 보냄 |
| 해설 `solution_md` | 보냄 | **안 보냄** | 보냄 |
| `figure_path`(그림 하나) | 보냄 | **안 보냄** | **안 보냄** |
| `verified`·`verify_note`·`status`·`rights_status`·`intent` | 보냄 | **안 보냄** | **안 보냄** |
| `figure_paths` 등 005·006 열(파일에 있을 때) | 보냄 | 보냄 | 보냄 |

여기서 두 가지를 알 수 있습니다.

- **해설을 고쳤다면 `--with-solution` 까지 붙여야 합니다.** 보정본은 원본보다 해설이 1,049행 바뀌어 있습니다(4절).
- **`figure_path` 는 `--refresh` 로 바뀌지 않습니다.** 앱은 `figure_paths` 가 있으면 그것을, 없으면 `figure_path` 를 씁니다(`app/data_source.py` 의 `_finish`). 운영처럼 `SUPABASE_EBSI_COLUMNS=on` 이면 `figure_paths` 를 읽으므로 그림 목록은 `--refresh` 로 반영됩니다. 이 변수가 꺼진 DB 라면 이미 있는 문항의 그림 경로는 `--refresh` 로 고칠 수 없습니다. 이 쪽을 쓰며 코드로 확인한 내용이고, 12-08 의 그림 신고(15-1)와는 관계가 없었습니다(그때 DB 의 그림 경로는 정상).

## 4. 얼마나 뒤처졌나 세기

"DB 가 뒤처졌다" 를 알았으면 다음은 **얼마나** 입니다. 예전 파일과 새 파일을 비교하면 DB 에 가야 할 변화의 크기가 나옵니다. 네트워크를 쓰지 않는 작은 스크립트(저장소 밖, `check_sql.py`)를 만들었습니다.

```python
# check_sql.py (저장소 밖, 핵심 부분)
COLS = ("stem_md", "choices", "answer", "accepted_answers", "solution_md", "unit_id", "difficulty", "qtype")

def load(path):
    with open(path, encoding="utf-8") as f:
        return {(r["source"], r["source_ref"]): r for r in map(json.loads, f)}

old, new = load(sys.argv[1]), load(sys.argv[2])
both = old.keys() & new.keys()
changed = Counter()
for k in both:
    changed.update(c for c in COLS if old[k].get(c) != new[k].get(c))
...
keys = sorted(k for k in both if old[k].get(col) != new[k].get(col))
random.seed(0)
sample = random.sample(keys, min(n, len(keys)))
...
print(f"select source_ref, {col} from questions\nwhere source = '{sample[0][0]}' and source_ref in ({refs})\norder by source_ref;")
```

- 문항을 `(source, source_ref)` 로 짝짓습니다. DB 의 `unique` 와 같은 열쇠입니다.
- 열마다 바뀐 행 수를 셉니다.
- 바뀐 행 중 몇 개를 **표본**으로 뽑아, 기대값과 확인용 SQL 을 함께 출력합니다. `random.seed(0)` 이라 몇 번을 돌려도 같은 표본이 나옵니다.

2026-12-14 에 원본과 보정본을 비교한 결과입니다.

```powershell
python check_sql.py data\aihub_normalized\aihub_A.jsonl data\aihub_normalized\aihub_A_fixed.jsonl answer 5
```

```text
예전 5674행, 새것 5555행, 새것에만 0, 예전에만 119
둘 다 있는 행에서 바뀐 열: {'solution_md': 1049, 'stem_md': 762, 'answer': 363, 'accepted_answers': 355, 'choices': 101, 'qtype': 7}

'answer' 이 바뀐 363행 중 표본 5개. 기대값:
  S3_중등_2_001486: '4 a^{2}-a+1'   (예전 '(1)4 a^{2}-a+1')
  S3_중등_2_001510: '3 x'   (예전 '(4) 3 x')
  S3_고등_1_006666: '-1'   (예전 '(2)-1')
  S3_중등_1_006223: '2'   (예전 '(1)2')
  S3_중등_2_004046: 'a^{5} b^{2}'   (예전 '(1) a^{5} b^{2}')

-- Supabase SQL Editor 에 붙여 넣기 (읽기만)
select source_ref, answer from questions
where source = 'aihub' and source_ref in ('S3_중등_2_001486', 'S3_중등_2_001510', 'S3_고등_1_006666', 'S3_중등_1_006223', 'S3_중등_2_004046')
order by source_ref;
```

숫자가 말해 주는 것이 있습니다.

- **정답이 바뀐 문항이 363개**입니다. 신고는 2건이었지만, DB 가 원본 상태로 남은 만큼 학생이 원문자 붙은 정답을 볼 수 있는 문항은 수백 개까지 될 수 있었습니다. 그때 DB 가 원본에서 몇 행이나 뒤처졌는지는 기록이 없어 알 수 없습니다. 그래서 반영 뒤 표본 확인이 필요합니다. 신고는 빙산의 일각입니다.
- 표본 다섯 개가 모두 같은 모양(①·②·④ 가 붙은 주관식 정답)입니다. 12-08 신고와 같은 종류입니다.
- '예전에만 119' 는 보정 과정에서 뺀 문항입니다. 이것은 `--refresh` 로 사라지지 않습니다. `07` 퇴역의 몫입니다(12-2).

SQL 결과가 기대값과 같으면 반영된 것이고, 예전 값이 나오면 `06 --refresh --with-solution` 이 필요합니다. **확인은 '명령을 돌렸다' 가 아니라 'DB 에서 값을 읽었다' 로 합니다.** 15-1 에서 "변수가 있다" 가 아니라 "값이 맞다" 를 확인했어야 했던 것과 같은 이야기입니다.

## 5. 반영과 확인

12-08 에는 13-1 의 6절 순서대로 반영했습니다. 짧게 다시 적습니다.

1. 미리보기: `06 --file …aihub_A_fixed.jsonl --refresh --with-solution --dry-run`
2. 적재: 같은 명령에서 `--dry-run` 을 뺌. A 와 B 를 따로
3. 뺀 문항이 있으면 `07` 미리보기 → `--apply`(A·B 두 파일을 함께)
4. 코드도 바뀌었으면 커밋 → `deploy_hf.ps1`
5. Space Restart(앱은 시작할 때 문항을 읽습니다)
6. **SQL 표본 확인**, 학생 계정으로 신고된 문항 확인
7. `/admin/reports` 에서 신고 상태를 '수정 완료' 로

1번 미리보기는 네트워크를 쓰지 않습니다. 2026-12-14 에 다시 돌린 결과입니다.

```text
읽음: 적재 대상 5555개 / 제외 0개 / 파일 안 중복 0개
  출처: ['aihub']  학년: {'m1': 1762, 'm2': 1554, 'm3': 1403, 'h1': 836}  난이도: {'mid': 1729, 'low': 3589, 'high': 237}
[dry-run] 네트워크를 사용하지 않았습니다. 이상이 없으면 --dry-run 을 빼고 실행하세요.
```

`PROJECT_STATUS.md` 의 12-08 마무리 기록에는 "끝남: 06 적재, 07 미리보기(퇴역 0)…" 가 남았습니다. 3-1 의 '미확인' 줄이 이렇게 '끝남' 으로 닫혔습니다.

## 6. 지금도 있는 뒤처짐(2026-12-14)

뒤처짐은 한 번 고치고 끝나는 문제가 아닙니다. 로컬을 고칠 때마다 생깁니다. 이 쪽을 쓰는 날에도 하나가 있습니다.

14-5 에서 고3 해설 그림이 빠진 것을 찾아 로컬을 고쳤습니다. 바뀐 행만 모은 갱신 파일 `data/ebsi/load/ebsi_h3_update_20261214.jsonl`(13행)을 만들었고, Storage 업로드와 `06 --refresh` 는 교사가 할 일로 남겨 두었습니다. 로컬과 반영 전 파일을 비교하면 이렇습니다.

| 문항 | 해설 그림 수: 반영 전 | 로컬(새 파일) |
|---|---|---|
| `2024_06_hs3_q20` | 4 | 6 |
| `2026_11_hs3_q21` | 5 | 6 |

반영됐는지는 이렇게 확인합니다(읽기만). EBSi 해설 그림 목록은 `source_meta` 안에 있습니다.

```sql
select source_ref, jsonb_array_length(source_meta->'solution_figure_paths') as n
from questions
where source = 'ebsi' and source_ref in ('2024_06_hs3_q20', '2026_11_hs3_q21')
order by source_ref;
```

두 줄 모두 6 이 나오면 반영된 것입니다. 4·5 가 나오면 아직입니다. `PROJECT_STATUS.md` 에는 이 일을 '사용자 남은 일' 로 적어 두었고, 위 SQL 로 확인한 뒤에 닫습니다.

## 7. 돌아보기

| 단계 | 이번 일에서 |
|---|---|
| 증상 | 신고된 정답이 원본 값(② `음의 상관관계`) |
| 확인 | 로컬 보정본은 이미 고쳐짐, 신고 CSV 에 새 열 없음 |
| 원인 | 로컬 → DB(`06 --refresh`), 로컬 → 앱(배포) 둘 다 미반영 |
| 크기 | 원본 대비 1,367행(정답 363·해설 1,049 등)이 바뀐 보정본 |
| 반영 | 06 → 07 → 배포 → Restart |
| 확인 | SQL 표본, 학생 화면 |
| 재발 방지 | '미확인' 기록은 SQL 결과로 닫기, 갱신 파일에는 확인 SQL 을 함께 |

## 핵심 설명

- **고친 곳과 학생이 보는 곳은 다르다.** 로컬·DB·배포 앱 세 곳을 따로 생각하고, 고친 것이 어디까지 갔는지 적습니다.
- **'성공' 과 '반영' 은 다르다.** insert-only 의 성공은 "오류 없음" 일 뿐입니다. 새로 늘어난 수와 DB 의 실제 값을 봅니다.
- **`--refresh` 가 보내는 열을 안다.** 해설은 `--with-solution`, 검수·게시 상태와 `figure_path` 는 보내지 않습니다.
- **변화의 크기를 센다.** 예전·새 파일 비교로 몇 행이 가야 하는지 알면, 신고 2건 뒤의 363행이 보입니다.
- **확인은 표본 SQL 로.** 기대값을 미리 적고 DB 에서 읽어 비교합니다.
- **기록은 확인으로 닫는다.** '미확인' 이 쌓이면 다음 신고가 그것을 대신 알려 줍니다.

## 직접 해 보기

네트워크를 쓰지 않습니다. 저장소는 읽기만 합니다.

1. 4절의 `check_sql.py` 전체를 `D:\연습\check_sql.py` 로 저장하세요. 아래가 전체입니다.

```python
"""두 JSONL(예전 것, 새 것)을 비교해 '바뀐 행'을 세고, DB 에 반영됐는지 볼 SQL 을 만든다.
네트워크를 쓰지 않는다. 나온 SQL 을 Supabase SQL Editor 에 붙여 넣어 '기대값' 과 비교한다.
사용: python check_sql.py 예전.jsonl 새것.jsonl [열 이름(기본 answer)] [표본 수(기본 5)]
"""
import json
import random
import sys
from collections import Counter

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

COLS = ("stem_md", "choices", "answer", "accepted_answers", "solution_md", "unit_id", "difficulty", "qtype")


def load(path):
    with open(path, encoding="utf-8") as f:
        return {(r["source"], r["source_ref"]): r for r in map(json.loads, f)}


old, new = load(sys.argv[1]), load(sys.argv[2])
col = sys.argv[3] if len(sys.argv) > 3 else "answer"
n = int(sys.argv[4]) if len(sys.argv) > 4 else 5

both = old.keys() & new.keys()
changed = Counter()
for k in both:
    changed.update(c for c in COLS if old[k].get(c) != new[k].get(c))
print(f"예전 {len(old)}행, 새것 {len(new)}행, 새것에만 {len(new.keys() - old.keys())}, 예전에만 {len(old.keys() - new.keys())}")
print("둘 다 있는 행에서 바뀐 열:", dict(changed.most_common()))

keys = sorted(k for k in both if old[k].get(col) != new[k].get(col))
random.seed(0)
sample = random.sample(keys, min(n, len(keys)))
print(f"\n'{col}' 이 바뀐 {len(keys)}행 중 표본 {len(sample)}개. 기대값:")
for s, ref in sample:
    print(f"  {ref}: {new[(s, ref)].get(col)!r}   (예전 {old[(s, ref)].get(col)!r})")
refs = ", ".join("'" + ref.replace("'", "''") + "'" for _, ref in sample)
print("\n-- Supabase SQL Editor 에 붙여 넣기 (읽기만)")
print(f"select source_ref, {col} from questions\nwhere source = '{sample[0][0]}' and source_ref in ({refs})\norder by source_ref;")
```

2. 앱 저장소 폴더에서 4절처럼 실행해 같은 숫자(363행)가 나오는지 보세요.

```powershell
cd D:\math2026113-_pdf\math20261127
python D:\연습\check_sql.py data\aihub_normalized\aihub_A.jsonl data\aihub_normalized\aihub_A_fixed.jsonl answer 5
```

3. 열 이름과 표본 수를 `choices 3` 으로 바꿔 다시 돌려 보세요. 선택지가 바뀐 행은 몇 개이고, 표본은 어떻게 바뀌었나요?
4. (교사 PC 에서, 선택) 나온 SQL 을 Supabase SQL Editor 에 붙여 넣어 기대값과 같은지 확인하세요. `select` 만 있는 읽기 명령입니다.

<details>
<summary>3번 답</summary>

101개입니다(4절 출력의 `'choices': 101`). 표본 셋은 이렇게 바뀌었습니다.

| 문항 | 예전 | 새것 |
|---|---|---|
| `S3_중등_2_016181` | ① `\frac{2}{56}` | ① `\frac{1}{14}` |
| `S3_중등_3_015521` | ③ `(2 x+y)(4 x+y)` | ③ `(8 x+y)(x+y)` |
| `S3_중등_2_017432` | ⑤ `25 a^{6} b^{3}` | ⑤ `15 a^{6} b^{3}` |

셋 다 **선택지 두 개가 같은 값**이던 것을 고친 것입니다. ①의 2/56 은 ②의 1/28 과 같고, ③은 ①과, ⑤는 ③과 같았습니다. 정답 칸만 보고는 찾을 수 없는 결함이라, DB 에 반영되지 않으면 학생은 같은 답 두 개 앞에서 헤맵니다. 실행할 때마다 같은 표본이 나오는 것은 `random.seed(0)` 때문입니다(표본 수를 바꾸면 뽑히는 문항도 바뀝니다).

</details>
