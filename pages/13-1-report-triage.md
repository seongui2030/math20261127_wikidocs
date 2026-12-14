AI Hub·EBSi 문항 수천 개를 사람이 미리 다 검수할 수는 없습니다. 이 앱은 **학생이 문제를 풀다 찾은 오류를 바로 신고**하게 하고(09-5), 신고가 모이면 그 문항을 학생 출제에서 **자동으로 숨긴** 뒤, 관리자가 원본과 대조해 고칩니다. 이 쪽은 신고가 들어온 뒤의 처리 절차와, 2026-12-08 에 실제로 받은 신고 11개 문항을 처리한 기록입니다.

화면을 누르는 순서는 2권 09-1 에 있습니다. 이 쪽은 **판정하는 법과 고친 것을 운영에 반영하는 순서**에 집중합니다.

## 이 장에서 배울 것

- 자동 숨김 규칙: 관리자가 보기 전에 피해 막기
- 관리자 `/admin/reports` 와 신고 CSV 내려받기
- 원본 문항 찾기 → 직접 풀어 검증 → 판정표(수정·제외·문제 없음·사람 확인 필요)
- 손 보정 파일 → 21/22 재생성 → `06 --refresh` → 07 → Restart → 상태 바꾸기
- AI 코딩 도구(Claude Code 스킬)에 맡길 일과 사람이 할 일

## 다룰 소스코드

앱 저장소(`math20261127`) 기준 경로입니다.

- `app/reports.py` 의 `should_hide`, `submit_report` — 신고 저장·자동 숨김
- `app/dashboards.py` 의 `admin_reports_csv`, `admin_report_action` — 신고 목록 CSV·처리 버튼
- `app/store.py` 의 `set_report_status`, `set_hidden`, `hidden_qids` — 상태·숨김 저장
- `.claude/skills/report-triage/SKILL.md` — 신고 처리 절차(Claude Code 스킬)


## 1. 전체 흐름

```text
 학생 [깃발] 신고 ──▶ question_issue_reports 한 줄 (같은 사람·문항·날 1건)
                 │
                 ├─ 학생 2명 이상 또는 교사 1명? ──예──▶ question_flags 숨김(auto) ──▶ 학생 출제에서 즉시 빠짐
                 └─ 첫 신고·자동 숨김 순간 ──▶ 관리자 Gmail 알림(선택)
 관리자 /admin/reports ──▶ CSV 내려받기 ──▶ report_lookup.py ──▶ 판정표 ──(승인)──▶ 보정 파일
                 ──▶ 21·22 재생성 ──▶ 06 --refresh ──▶ (제외가 있으면) 07 ──▶ Space Restart
                 ──▶ /admin/reports 에서 상태 바꾸기 + 다시 공개
```

화살표의 앞부분(신고·숨김·알림)은 앱이 자동으로, 뒷부분(판정·보정·적재·상태)은 사람이 합니다.


## 2. 자동 숨김: 관리자가 보기 전에 피해 막기

```python
OPEN = ("new", "checking")                 # 아직 처리 중인 신고 (자동 숨김 판단에 셈)
DAILY_MAX = 10                             # 학생 1명이 하루에 보낼 수 있는 신고 수
AUTO_HIDE_STUDENTS = 2                     # 서로 다른 학생 몇 명이 신고하면 자동 숨김


def should_hide(reports: list[dict]) -> bool:
    """처리 중인 신고가 서로 다른 학생 AUTO_HIDE_STUDENTS 명 이상이거나 교사·관리자 1건 이상이면 숨긴다."""
    live = [r for r in reports if r.get("status", "new") in OPEN]
    if any(r.get("reporter_role") in ("teacher", "admin") for r in live):
        return True
    return len({r.get("reporter_id") for r in live if r.get("reporter_role") == "student"}) >= AUTO_HIDE_STUDENTS
```

- **학생 한 명의 신고만으로는 숨기지 않습니다.** 잘못 누른 신고, 장난 신고 하나로 멀쩡한 문항이 사라지지 않게 합니다.
- **서로 다른 학생 2명**(`{… reporter_id …}` 로 사람 수를 셈)이면 숨깁니다. 같은 학생이 여러 번 눌러도 한 명입니다. DB 의 `unique (qid, reporter_id, day)` 와 함께, 연타로 숨김을 일으킬 수 없습니다(12-1 5절).
- **교사·관리자는 한 명이면** 숨깁니다. 교사가 풀어 보고 신고했다면 확인할 가치가 충분하다고 봅니다.
- **처리 중(`new`·`checking`)인 신고만** 셉니다. 관리자가 "문제 없음" 으로 닫은 신고는 다시 숨김을 일으키지 않습니다.
- 학생은 하루 10건까지(`DAILY_MAX`)만 신고할 수 있습니다.

숨김은 `question_flags` 표에 저장되어 **Space 를 다시 켜도 유지**됩니다. 서버가 시작할 때 이 표를 읽어 출제에서 뺍니다(11-2 의 `[오류 신고] 숨긴 문항 N개…`).


## 3. 관리자 화면과 CSV

`/admin/reports` 는 신고를 **문항별로 묶어** 보여 줍니다(신고자 수, 유형별 건수, 메모, 숨김 여부). 문항마다 버튼이 있습니다.

```python
            if action in ("hide", "unhide"):
                ok = store.set_hidden(qid, action == "hide", "admin", user["uid"])
                ...
            if action.startswith("status_") and action[7:] in R.STATUS:
                return store.set_report_status(qid, action[7:], note, user["uid"])
```

| 버튼 | 하는 일 |
|---|---|
| 숨기기 / 다시 공개 | 학생 출제에서 빼기 / 되돌리기 (`question_flags`) |
| 확인 중 | 보고 있음 표시 |
| 수정 완료 | 고쳐서 반영함 |
| 문제 없음 | 신고가 잘못됨 |
| 퇴역 예정 | 고칠 수 없어 07 로 퇴역할 것 |

여러 건을 한꺼번에 처리할 때는 **CSV 내려받기**를 씁니다.

```python
        w.writerow(["qid", "source", "source_ref", "unit_id", "difficulty", "status", "hidden", "reporters", "kinds", "notes",
                    "last_at"])
```

`qid` 는 DB 의 무작위 번호(UUID)라 내 PC 의 문항 파일에는 없습니다. 그래서 **원본 번호 `source`·`source_ref`** 를 함께 내보냅니다. 이 두 열로 내 PC 의 JSONL 에서 같은 문항을 찾습니다(15-9 의 3-2: 대리 키와 자연 키). 신고자 이름·이메일은 CSV 에 없습니다.

CSV 는 학생이 쓴 메모가 들어 있으므로 저장소의 `data\review\` 에 둡니다. `data\` 는 GitHub 에 올라가지 않습니다(`.gitignore`).


## 4. 판정

### 4-1. 원본 문항 찾기

```powershell
python tools\review\report_lookup.py data\review\question_reports.csv
```

CSV 의 원본 번호로 내 PC 의 문항 파일에서 지문·보기·정답·허용 답·해설·그림 존재 여부를 모아 `data\review\report_bundle_날짜.md` 로 묶습니다. DB 에 접속하지 않습니다.

### 4-2. 신고 유형별로 확인하는 법

| 신고 유형 | 확인 방법 |
|---|---|
| ✅ 정답·보기 불일치 | 문제를 **두 번 독립적으로** 풀어 정답을 구하고, 저장된 정답·허용 답·해설 결론과 대조. 두 풀이가 다르면 사람 확인 |
| 📝 지문 오류 | 문장 누락·깨진 표·잘못된 숫자. 원본(AI Hub 이미지, EBSi PDF)이 필요하면 사람 확인 |
| 🖼 그림 없음·깨짐 | 내 PC 에 그림이 있나 → Storage 에 있나(12-3) → `FIGURE_BASE_URL`·Logs 의 `[그림 실패]`(12-5) |
| 🔣 수식 깨짐 | `$` 짝, `\frac`·`\sqrt` 같은 명령, 변환 규칙(05장·14-3) |
| 💬 기타 | 메모 내용대로 |

해설은 **100% 정확**해야 합니다. 고친 해설도 처음부터 다시 풀어 검증합니다.

### 4-3. 판정 네 가지

| 판정 | 뜻 | 이후 |
|---|---|---|
| **수정** | 고칠 내용이 확실함 | 손 보정 파일에 고칠 내용을 적음(05-2) |
| **제외** | 고칠 수 없음(원본 훼손·풀 수 없음) | 손 보정 파일에 `exclude` → 07 퇴역 |
| **문제 없음** | 신고가 잘못됨 | 고치지 않음. '문제 없음' + 다시 공개 |
| **사람 확인 필요** | 근거 부족, 원본 필요, 두 풀이가 다름 | 확인할 점을 구체적으로 적어 넘김 |


## 5. 실제 기록: 2026-12-08 신고 11개 문항

운영 2주째에 들어온 신고입니다(문항 11개, 신고 12건). 대부분 중3 **M33 산점도** 단원이었습니다.

| 신고 | 개수 | 처음 짐작 | 실제 원인 |
|---|---|---|---|
| 🖼 "그림이 없어요" | 8 | 그림을 Storage 에 안 올렸다 | 로컬·Storage·DB 는 정상. Space 변수 `FIGURE_BASE_URL` 에 섞인 **공백**, 한 번 실패한 그림을 기억하던 **캐시** (09-3) |
| 💬 "주관식 정답의 원문자 ② 를 빼 주세요" | 2 | 정답 데이터 오류 | 내 PC 의 보정본은 이미 고쳐져 있음. **운영 DB 가 보정 전 상태** (15-3) |
| 💬 "보기 ㄱ, ㄴ, ㄷ, ㄹ 줄 바꾸기" | 1 | 그 문항 하나의 문제 | 같은 모양 문항이 A 94 · B 7 · EBSi 66 = **167개**인 공통 형식 문제 |

### 5-1. 첫 번째 걸림돌: CSV 에 원본 번호가 없었다

처음 내려받은 CSV 에는 `source`·`source_ref` 열이 없었습니다. 내 PC 의 코드에는 이미 두 열을 내보내는 기능이 있었지만, **Space 에 배포된 앱이 그보다 옛 버전**이었습니다. 그래서 단원·난이도·메모로 후보를 좁히고, Supabase SQL Editor 에서 `qid` 로 원본 번호를 조회해 확정했습니다(읽기만 하는 `select`). "내 PC 에서 고쳤다" 와 "학생 앱에 반영됐다" 는 다르다는 것을 확인한 첫 사례입니다(12-5 3-1 의 배포 확인).

### 5-2. 세 가지 원인, 세 가지 고침

| 원인 | 고친 곳 | 학생 앱에 반영 |
|---|---|---|
| 그림 주소 공백·실패 캐시 | `app/images.py` (`_base_url` 의 `.strip()`, 실패는 기억하지 않기, `[그림 실패]` 로그) + 테스트 | 테스트 → 커밋 → `deploy_hf.ps1` |
| 운영 DB 가 보정 전 | 데이터는 그대로, **적재를 다시** | `06 --refresh --with-solution` → Restart |
| 보기 줄 바꿈 167개 | 데이터 대신 **화면 단계**에서 `ㄱ.` 가 있는 지문의 `ㄴ.`·`ㄷ.`… 앞에 줄 바꿈 (`app/tutor.py`) | 테스트 → 커밋 → 배포 |

보기 줄 바꿈은 두 가지 방법이 있었습니다. 데이터(167문항의 지문)를 고쳐 다시 적재하거나, 화면에 보여 줄 때 줄을 바꾸거나. **한 번에 167개를 모두 고치고 DB 재적재가 필요 없는** 화면 쪽을 골랐습니다. 하나의 신고가 167개 문항의 공통 문제를 드러낸 경우입니다.

### 5-3. 신고 밖에서 찾은 결함

신고된 문항의 후보를 직접 풀다가, 신고되지 않은 결함 다섯 개를 더 찾았습니다.

| 원본 번호 | 결함 | 고친 내용 |
|---|---|---|
| A `S3_중등_3_014560` | 보기 ㄹ 에 `=0` 이 빠져 방정식이 아닌 식이 됨. 정답 ③ 은 ㄹ 을 방정식으로 셈 | 지문에 `=0` 넣기 |
| A `S3_중등_3_014357` | 보기 ⑤ 가 "ㄴ, ㄷ, ㄹ ㄹ"(ㄹ 중복), 보기 글자가 옛한글 자모(U+1100) | ⑤ 고치기, 자모를 ㄱ·ㄴ·ㄷ·ㄹ 로 |
| A `S3_중등_3_014384` | 보기 글자가 옛한글 자모 | ㄱ·ㄴ·ㄷ·ㄹ 로 |
| B `S3_중등_3_013156` | 지문 "학생 12중 명" | "학생 12 명" |
| B `S3_중등_3_013138` | 보기 ③ "야원"(해설은 "야윈") | "야윈" |

옛한글 자모 `ᄀ`(U+1100)는 화면에서 `ㄱ`(U+3131)과 똑같아 보이지만 다른 글자입니다. 학생이 주관식으로 `ㄱ` 을 쳐도 정답과 다른 글자라 오답이 될 수 있습니다. 신고는 그 문항만이 아니라 **같은 단원의 이웃 문항**을 다시 볼 기회입니다.

### 5-4. 결과

보정 묶음(A `batch25`, B `b_ov2`) → 21·22 재생성 → `06 --refresh` → Restart 뒤, 숨겨졌던 문항 2개를 다시 공개했습니다. M33 단원 카드는 하 6 · 중 4 · 상 1 문항으로 돌아왔습니다. 처리 과정에서 "숨긴 문항 때문에 단원 카드가 사라지는" 다른 문제도 찾아 고쳤습니다(15-2).


## 6. 고친 것을 운영에 반영하는 순서

```powershell
cd D:\math20261127
# 1) 손 보정 → 재생성 (05-2, 21·22)
python tools\review\aihub_ov_all.py
python scripts\21_aihub_fix.py            # A → aihub_A_fixed.jsonl
python scripts\22_aihub_b_figures.py      # B 를 고쳤으면 → aihub_B_sel.jsonl
python -m unittest discover -s tests
# 2) 내용 갱신: A·B 를 따로, 먼저 미리보기 (12-2 3절)
python scripts\06_load_supabase.py --file data\aihub_normalized\aihub_A_fixed.jsonl --refresh --with-solution --dry-run
python scripts\06_load_supabase.py --file data\aihub_normalized\aihub_A_fixed.jsonl --refresh --with-solution
python scripts\06_load_supabase.py --file data\aihub_normalized\aihub_B_sel.jsonl --refresh --with-solution --dry-run
python scripts\06_load_supabase.py --file data\aihub_normalized\aihub_B_sel.jsonl --refresh --with-solution
# 3) 제외가 있으면 퇴역: A·B 두 파일을 함께. 그냥 실행하면 미리보기, --apply 를 붙여야 실제 퇴역 (12-2 4-2)
python scripts\07_retire_missing.py --file data\aihub_normalized\aihub_A_fixed.jsonl,data\aihub_normalized\aihub_B_sel.jsonl
python scripts\07_retire_missing.py --file data\aihub_normalized\aihub_A_fixed.jsonl,data\aihub_normalized\aihub_B_sel.jsonl --apply
```

4. Space → Settings → **Restart** (문항은 앱 시작 때 읽음)
5. `/admin/reports` 에서 문항별 상태: 수정 → **수정 완료 + 다시 공개**, 제외 → **퇴역 예정**, 문제 없음 → **문제 없음 + 다시 공개**

순서를 지키는 까닭: 상태를 먼저 '수정 완료' 로 바꾸고 다시 공개하면, Restart 전까지 학생에게 **고치기 전 문항**이 다시 나갑니다.


## 7. AI 코딩 도구에 맡기기: `/report-triage`

이 저장소에는 위 절차를 Claude Code 에 맡기는 **스킬**(`.claude/skills/report-triage/SKILL.md`)이 있습니다. VS Code 의 Claude Code 에서 `/report-triage data\review\question_reports.csv` 라고 부르면, 스킬 파일에 적힌 순서대로 일합니다. 핵심은 "하지 않는 것" 입니다.

```markdown
## 절대 하지 않는 것

- **Supabase 쓰기**(06 적재, 07 퇴역, SQL 실행), **`git push`**, **HF 배포**(`deploy_hf.ps1`), `/admin/reports` 상태 변경 → 모두 사용자가 직접 한다. Claude는 명령만 안내한다.
- **승인 없이** 보정 파일을 만들거나 고치지 않는다. 판정표를 먼저 보여 주고 사용자의 "진행해줘"를 기다린다.
- 신고자 정보(reporter_id)는 다루지 않는다. 결과 파일은 `data\review\`에만 쓴다(정답·해설 포함).
- LaTeX가 든 문자열은 bash heredoc으로 쓰지 않는다(백슬래시가 반으로 줄어듦). **Write 도구나 Python 파일**로 쓴다.
```

| AI 도구가 하는 일 | 사람이 하는 일 |
|---|---|
| CSV 읽기, 원본 찾기, 문제를 두 번 풀어 검증, 판정표 작성 | 판정표를 읽고 **승인** |
| 승인 뒤 손 보정 파일 작성, 21·22 재생성, 테스트 | 06·07 실행, Restart, 상태 바꾸기 |
| 실행할 명령 안내 | 외부(Supabase·Space) 쓰기 전부 |

AI 가 문제를 잘못 풀 수도 있으므로 **두 번 독립적으로 풀고, 다르면 사람에게 넘기게** 했습니다. 판정의 최종 책임은 선생님에게 있습니다. 마지막 줄(LaTeX 와 heredoc)은 실제로 겪은 실수에서 나온 규칙입니다(11-3 3절의 덤).

## 핵심 설명

- **숨김은 자동, 고침은 사람.** 학생 2명·교사 1명 신고로 즉시 숨겨 피해를 막고, 판정·수정은 관리자가 원본과 대조해 합니다.
- **원본 번호로 이어 찾는다.** DB 의 `qid`(UUID) 대신 `source`·`source_ref` 로 내 PC 의 문항을 찾습니다.
- **신고는 증상, 원인은 따로.** 12-08 의 "그림이 없어요" 8건은 데이터가 아니라 설정·코드 문제였고, "정답 원문자" 는 배포·적재가 늦은 문제였고, "줄 바꿈" 은 167문항의 공통 문제였습니다.
- **반영 순서.** 보정 → 재생성 → 테스트 → `06 --refresh` → 07 → Restart → 상태·다시 공개.
- **외부 쓰기는 사람이.** AI 도구는 판정표와 보정 파일까지, 승인을 받은 뒤에만.

## 직접 해 보기

1. 체험 모드(2권 02장)에서 학생 두 명으로 같은 문항을 신고해, 두 번째 신고에서 그 문항이 출제에서 빠지는지 확인합니다.
2. 관리자 계정으로 `/admin/reports` 의 CSV 를 내려받아 `source_ref` 로 내 PC 의 JSONL 에서 그 문항을 찾아봅니다.
3. (생각) `AUTO_HIDE_STUDENTS` 를 1 로 바꾸면 무엇이 좋아지고 무엇이 나빠질까요?

## 2권에서 더 보기

- 2권 09-1 "오류 신고 처리": 학생 신고 화면, 관리자 목록·상세, `report_lookup.py` 실행 결과, Gmail 알림 설정.
