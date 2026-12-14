04~05장에서 만든 문항 파일(JSONL)을 Supabase 의 `questions` 표에 넣는 것이 **적재**(load)이고, 파일에서 빠진 문항을 DB 에서 학생 화면에 나오지 않게 표시하는 것이 **퇴역**(retire)입니다. 두 스크립트 모두 외부(Supabase)에 쓰기 때문에, **먼저 미리보기로 결과를 보고 → 사람이 확인한 뒤 → 실제로 반영**하는 순서를 지킵니다.

## 이 장에서 배울 것

- `--dry-run` 으로 네트워크 없이 먼저 확인하기
- insert-only, `--refresh`, `--refresh --with-solution` 의 차이
- 적재 스크립트가 DB 제약 조건을 **미리** 검사하는 까닭
- A·B 두 파일을 **따로** 적재하고, 07 퇴역에는 **함께** 주는 까닭
- `status`(draft/published/retired)·`rights_status` 로 학생 공개 정하기

## 다룰 소스코드

앱 저장소(`math20261127`) 기준 경로입니다.

- `scripts/06_load_supabase.py` 의 `validate`, `read_rows`, `check_key`, `Client.post_rows`, `main` — 적재
- `scripts/07_retire_missing.py` 의 `retire_targets`, `main` — 퇴역(retired) 표시


## 1. 적재 세 단계

```powershell
cd D:\math20261127
.\.venv\Scripts\Activate.ps1
# 1) 미리보기: 네트워크 안 씀, 키 필요 없음
python scripts\06_load_supabase.py --file data\aihub_normalized\aihub_A_fixed.jsonl --dry-run
# 2) 키를 넣고 소량만
$env:SUPABASE_URL = "https://〈프로젝트〉.supabase.co"
$env:SUPABASE_SERVICE_KEY = "〈secret 키〉"
python scripts\06_load_supabase.py --file data\aihub_normalized\aihub_A_fixed.jsonl --limit 50
# 3) 전체
python scripts\06_load_supabase.py --file data\aihub_normalized\aihub_A_fixed.jsonl
```

집필 때(12-11) 실행한 1) 의 결과입니다.

```text
읽음: 적재 대상 5555개 / 제외 0개 / 파일 안 중복 0개
  출처: ['aihub']  학년: {'m1': 1762, 'm2': 1554, 'm3': 1403, 'h1': 836}  난이도: {'mid': 1729, 'low': 3589, 'high': 237}
[dry-run] 네트워크를 사용하지 않았습니다. 이상이 없으면 --dry-run 을 빼고 실행하세요.
```

- **`--dry-run`** 은 파일을 끝까지 읽고 검사만 합니다. 키도 인터넷도 필요 없습니다. 학년·난이도 분포가 예상과 같은지(05장의 보정 결과와 같은지) 여기서 확인합니다.
- **`--limit 50`** 으로 앞의 50개만 먼저 넣어 봅니다. 키·주소·권한 문제는 여기서 드러나고, 실패해도 50개만 영향을 받습니다.
- 실제 적재 때는 "적재 전 DB 의 aihub 문항 수" 를 먼저 출력합니다. 적재 뒤에 Table Editor 나 SQL(`select count(*) from questions where source='aihub'`)로 늘어난 수를 확인합니다.


## 2. DB 에 보내기 전에 검사하기: `validate`

```python
def validate(row: dict) -> str | None:
    """DB 제약(CHECK)에 걸릴 행을 미리 찾아 이유를 돌려준다. 문제 없으면 None."""
    if not row.get("source") or not row.get("source_ref"):
        return "source/source_ref 없음"
    if row.get("qtype") not in QTYPES:
        return f"qtype 이상: {row.get('qtype')!r}"
    if row.get("grade_code") not in GRADES:
        return f"grade_code 이상: {row.get('grade_code')!r}"
    ...
    if not str(row.get("answer") or "").strip():
        return "정답(answer) 없음"
    if row["qtype"] == "multiple_choice" and len(row.get("choices") or []) < 2:
        return "객관식인데 선택지가 2개 미만"
    if row.get("status", "draft") == "published":
        return "published 상태는 적재 스크립트에서 올리지 않음 (검증·이용허락 확인 후 따로 게시)"
    return None
```

`questions` 표의 제약 조건(12-1, 15-9 의 3-4)과 **같은 규칙**을 파이썬으로 한 번 더 씁니다. DB 도 어차피 거부할 텐데 왜 미리 검사할까요?

- **이유를 사람 말로.** DB 는 `violates check constraint "questions_check"` 처럼 알려 주지만, 이 함수는 "객관식인데 선택지가 2개 미만" 이라고 알려 줍니다.
- **나쁜 행만 빼고 나머지는 보냄.** 200개 묶음에 나쁜 행 하나가 섞이면 DB 는 **묶음 전체**를 거부합니다. 미리 걸러 내면 묶음이 실패하지 않습니다. 빠진 행은 `load_failed.jsonl` 에 줄 번호·이유와 함께 남습니다.
- **`published` 는 올리지 않음.** 학생 공개는 검증·이용 허락을 확인한 뒤 사람이 따로 정합니다(5절). 적재 스크립트가 실수로 공개 문항을 만들 수 없게 막아 둡니다.

`read_rows` 는 JSONL 을 한 줄씩 읽고 고장 난 줄은 `None` 으로 표시합니다(15-9 의 2-3). 파일 안에 같은 `(source, source_ref)` 가 두 번 나오면 첫 줄만 씁니다(출력의 "파일 안 중복").

### 2-1. 열쇠 확인: `check_key`

```python
def check_key(key: str) -> None:
    """공개용(anon/publishable) 키를 실수로 넣었는지 확인."""
    if key.startswith("sb_publishable_"):
        sys.exit("[중단] publishable 키입니다. Secret key 또는 service_role 키가 필요합니다. (Settings > API Keys)")
```

`questions` 는 RLS 정책이 없어 secret 키로만 쓸 수 있습니다(12-1 3절). publishable 키를 넣으면 DB 가 권한 오류를 내기 전에 여기서 무엇이 틀렸는지 알려 줍니다.


## 3. 다시 올려도 안전하게: insert-only 와 `--refresh`

```python
    def post_rows(self, rows: list[dict], refresh: bool, retries: int = 3) -> None:
        prefer = "resolution=merge-duplicates,return=minimal" if refresh else "resolution=ignore-duplicates,return=minimal"
        qs = urllib.parse.urlencode({"on_conflict": "source,source_ref"})
        ...
                if e.code in (429, 500, 502, 503, 504) and attempt < retries:
                    time.sleep(2 * attempt)
                    continue
```

| 실행 | `Prefer` | 이미 있는 문항 | 새 문항 |
|---|---|---|---|
| 기본(insert-only) | `ignore-duplicates` | **건드리지 않음** | 넣음 |
| `--refresh` | `merge-duplicates` | **내용 열만** 고침 | 넣음 |
| `--refresh --with-solution` | `merge-duplicates` | 내용 열 + 해설 고침 | 넣음 |

겹침은 `on_conflict=source,source_ref`, 곧 표의 `unique (source, source_ref)` 로 판단합니다(15-9 의 4-3). 그래서 같은 파일로 06 을 몇 번 실행해도 문항이 두 번 들어가지 않습니다.

`--refresh` 가 고치는 열은 정해져 있습니다.

```python
# --refresh 때 보내는 열: 내용만. 검수·게시 상태와 해설은 보내지 않아 기존 값이 유지됨
CONTENT_COLS = ("source", "source_ref", "source_meta", "grade_code", "unit_id", "difficulty", "qtype", "stem_md",
                "choices", "figure_description", "answer", "accepted_answers")
```

`verified`, `status`, `rights_status`, `solution_md`, `figure_path` 는 **보내지 않습니다.** 보내지 않은 열은 DB 의 기존 값이 남습니다. 선생님이 DB 에서 검수하고 공개(`published`)한 문항을, 05장의 보정을 반영하려고 `--refresh` 했다가 다시 `draft` 로 되돌려 버리는 사고를 막습니다. 해설만은 원본 대조로 고칠 일이 있어(14-4) `--with-solution` 을 줄 때만 보냅니다.

`429`(요청이 너무 많음)나 `5xx`(서버 일시 오류)는 2초·4초 기다렸다 다시 보냅니다. 묶음이 끝내 실패하면 **한 줄씩 다시 보내** 문제 행만 골라냅니다.


## 4. A·B 두 파일: 적재는 따로, 퇴역은 함께

### 4-1. 적재는 파일별로 따로

그림 문항 파일(`aihub_B_sel.jsonl`)은 그림 여러 장을 담는 `figure_paths` 열이 더 있습니다. A 와 B 를 한 번에 주면 이렇게 됩니다(집필 때 `--dry-run` 결과).

```text
PS> python scripts\06_load_supabase.py --file data\aihub_normalized\aihub_A_fixed.jsonl data\aihub_normalized\aihub_B_sel.jsonl --dry-run
읽음: 적재 대상 5555개 / 제외 912개 / 파일 안 중복 0개
  ...
  제외 이유 - 추가 열 구성이 다른 행과 다름: 912
```

```python
        extra = tuple(c for c in EXTRA_COLS if c in row)
        if extra_cols is None:
            extra_cols = extra
        elif extra != extra_cols:
            why["추가 열 구성이 다른 행과 다름"] += 1
            ...
        good.append({c: row.get(c) for c in cols + extra_cols})   # 모든 행이 같은 열을 가지도록 (PostgREST 요구사항)
```

PostgREST 는 한 번에 보내는 JSON 배열의 **모든 객체가 같은 키**를 가져야 합니다. 첫 행(A)에 `figure_paths` 가 없으니, 그 열이 있는 B 행은 모두 빠집니다. 그래서 **파일별로 따로** 실행합니다. B 를 실행하면 "추가 열(005/006 SQL 필요): figure_paths" 가 나오므로 005 를 먼저 실행해야 합니다(12-1).

```text
PS> python scripts\06_load_supabase.py --file data\aihub_normalized\aihub_B_sel.jsonl --dry-run
읽음: 적재 대상 912개 / 제외 0개 / 파일 안 중복 0개
  출처: ['aihub']  학년: {'m1': 412, 'm2': 486, 'm3': 5, 'h1': 9}  난이도: {'mid': 506, 'low': 354, 'high': 52}
  추가 열(005/006 SQL 필요): figure_paths
```

B 를 적재하기 **전에** 그 그림을 Storage 에 올려 둡니다(12-3).

### 4-2. 퇴역: 지우지 않고 표시만

05장의 보정으로 어떤 문항이 A 파일에서 빠지면(등급이 B·C 로 내려감 등), DB 에는 그 문항이 남아 학생에게 계속 나옵니다. 07 은 이런 문항을 `status = 'retired'` 로 바꿉니다.

```python
def retire_targets(db_rows: list[dict], keep_refs: set[str], keep_grades: set[str]) -> list[str]:
    """DB 문항 중 퇴역시킬 source_ref: 주어진 파일의 학년(grade_code)에 속하면서 파일에는 없는 것."""
    return sorted(r["source_ref"] for r in db_rows
                  if r.get("grade_code") in keep_grades and r["source_ref"] not in keep_refs)
```

- **지우지 않습니다.** `answer_log` 의 풀이 기록이 그 문항을 가리키고 있으므로, 지우면 기록의 뜻이 사라집니다. 앱은 `draft`·`published` 만 읽으므로 `retired` 문항은 화면에서만 사라집니다.
- **"파일에 없는 것" 을 퇴역**시키므로, DB 에 있는 문항의 파일을 **모두** 줘야 합니다. A 만 주면 B 912개가 "파일에 없다" 고 판정되어 **모두 퇴역**됩니다. 그래서 07 에는 두 파일을 쉼표로 **함께** 줍니다.
- **주어진 파일의 학년만** 봅니다(`keep_grades`). A·B(중1~고1)만 주면 초등(e3~e6) 문항은 건드리지 않습니다. 초등을 더한 뒤 생긴 안전장치입니다.

```powershell
# 미리보기 (DB 를 읽기만 함)
python scripts\07_retire_missing.py --file data\aihub_normalized\aihub_A_fixed.jsonl,data\aihub_normalized\aihub_B_sel.jsonl
# 숫자를 확인한 뒤 반영
python scripts\07_retire_missing.py --file data\aihub_normalized\aihub_A_fixed.jsonl,data\aihub_normalized\aihub_B_sel.jsonl --apply
```

미리보기는 "퇴역 대상 N개" 와 앞의 20개를 보여 줍니다. **N 이 예상보다 크면 멈춥니다.** 파일 하나를 빠뜨렸을 가능성이 큽니다. 이 실수가 일어나기 전에 B·초등을 넣으며 안전장치를 더한 과정은 15-5 에 있습니다.

`--apply` 를 붙이지 않으면 아무것도 바꾸지 않는 것은 06 의 `--dry-run` 과 같은 생각입니다. **외부에 쓰는 명령은 기본이 미리보기**입니다.


## 5. 학생에게 공개하기: `status` 와 `rights_status`

적재한 문항은 모두 `status = 'draft'`(검수 전), `rights_status = 'unreviewed'`(이용 허락 확인 전)입니다. 학생 화면은 기본적으로 **`published` 이고 `cleared` 인** 문항만 보여 줍니다(11-1 5절). 둘 중 하나를 고릅니다(`DEPLOY.md` 6절).

| 방법 | 하는 일 | 감수할 것 |
|---|---|---|
| A. 빠른 방법 | Space Variable `STUDENT_POOL=draft` | 검수 전 문항이 학생에게 그대로 나감 |
| B. 권장 방법 | 확인한 단원만 SQL 로 공개 | 단원마다 검수·이용 허락 확인 시간이 듦 |

B 의 SQL 입니다. **범위(`unit_id in (…)`)를 좁혀서** 실행합니다.

```sql
update questions set verified = true, status = 'published', rights_status = 'cleared'
where source = 'aihub' and status = 'draft' and unit_id in ('U01','U02')   -- ← 열 단원만
  and coalesce(solution_md, '') <> '';  -- verified·해설 조건: questions 의 게시 CHECK(001) 때문에 status 만 바꾸면 실패함
```

- `status` 만 `published` 로 바꾸면 실패합니다. 12-1·15-9 에서 본 **게시 CHECK**(단원·난이도·검증·이용 허락·해설이 모두 있어야 게시)가 막기 때문입니다. 그래서 `verified`·`rights_status` 를 함께 바꾸고, 해설이 있는 문항만 고릅니다.
- 이용 허락 확인(`cleared`)은 **선생님이 직접** 해야 하는 판단입니다. AI Hub 이용 조건을 읽고 학교 수업에 쓸 수 있는지 확인한 뒤에 실행합니다.
- 공개한 뒤에는 Space 를 **Restart** 해야 반영됩니다. 앱은 시작할 때 문항을 읽어 둡니다.

이 앱은 첫 운영 때 A 를 골랐습니다(`STUDENT_POOL=draft`). 대신 오류 신고 버튼(09-5, 13-1)으로 학생이 찾은 결함을 빨리 고치는 방식으로 운영합니다.

## 핵심 설명

- **미리보기가 기본.** 06 은 `--dry-run`, 07 은 `--apply` 없이 실행하면 아무것도 바꾸지 않습니다. 숫자를 사람이 보고 나서 반영합니다.
- **DB 규칙을 앞에서 한 번 더.** `validate` 가 제약 조건을 미리 검사해 이유를 사람 말로 알려 주고, 나쁜 행만 빼고 보냅니다.
- **다시 올려도 안전.** `on_conflict=source,source_ref` 로 겹침을 판단하고, `--refresh` 는 내용 열만 고쳐 검수·공개 상태를 지킵니다.
- **적재는 따로, 퇴역은 함께.** 열 구성이 다른 A·B 는 따로 적재하고, "파일에 없는 것" 을 고르는 07 에는 DB 에 있는 파일을 모두 줍니다.
- **지우지 않고 퇴역.** 풀이 기록이 가리키는 문항은 남겨 두고 `retired` 로 화면에서만 뺍니다.

## 직접 해 보기

1. 1절의 `--dry-run` 을 실행해 학년·난이도 분포를 05장의 보정 결과와 비교합니다.
2. A·B 를 한 번에 주는 `--dry-run` 을 실행해 4-1 의 "추가 열 구성이 다른 행과 다름: 912" 를 직접 봅니다.
3. JSONL 한 줄의 `qtype` 을 `essay` 로 바꾼 **복사본**을 만들어 `--dry-run` 하고, `load_failed.jsonl` 에 남은 이유를 확인합니다.
4. (생각) 07 에 A 파일만 주고 `--apply` 했다면 어떤 일이 생기고, 어떻게 되돌릴 수 있을까요? (힌트: 두 파일로 06 을 다시 실행하면 `status` 가 바뀔까요? 3절의 `CONTENT_COLS` 를 보세요.)

## 2권에서 더 보기

- 2권 08-5 "문항과 그림 올리기": 실습 압축파일의 예시 문항으로 같은 순서를 따라 합니다.
- 2권 09-2 "문항 수정 반영과 재시작": 보정 → 21 → `06 --refresh --with-solution` → 07 → Restart.
