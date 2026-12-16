AI Hub·EBSi 문항 수만 개를 사람이 미리 다 풀어 볼 수는 없습니다. 그래서 문제를 푸는 학생과 교사가 오류를 알릴 수 있게 했습니다. 문제 아래의 작은 버튼 **🚩 문제에 오류가 있어요** 입니다. 이 쪽은 신고 한 건이 저장되고, 문항이 숨겨지고, 관리자에게 메일이 가기까지를 다룹니다. 관리자가 신고를 처리하는 방법은 13-1 에서 봅니다.

## 이 장에서 배울 것

- 학생·교사가 🚩 로 문항 오류 알리기
- 같은 사람·문항·날짜는 1건, 신고가 모이면 임시 숨김
- Apps Script 로 메일 알림 보내기

## 1. 흐름

```
학생: [깃발] → 유형 고르기(지문·그림·정답·수식·기타) → 한 줄 설명(선택) → 신고 보내기
          │
          ▼  app/main.py on_report_send → app/reports.py submit_report
   (1) 저장: question_issue_reports 한 줄
             (같은 사람·문항·날짜는 1건, 학생은 하루 10건까지)
   (2) 숨김: 서로 다른 학생 2명 이상 또는 교사·관리자 1명
             → question_flags + 학생용 Pool.hide
   (3) 알림: 그 문항의 첫 신고 / 자동 숨김 순간에만
             → Apps Script 웹 앱 → 관리자 Gmail
          │
          ▼
학생 화면: "[손 모음] 신고 고마워! 선생님이 확인할게."
           (+ 답하기 전이면 '⏭ 이 문제 건너뛰기' 버튼)
```

파일 맨 위의 설명이 이 흐름을 요약합니다.

```python
"""문항 오류 신고 (db/008_question_reports.sql).

  학생·교사가 문제 풀기 / 반복 오답 다시 풀기 화면에서 '\U0001F6A9 문제에 오류가 있어요'를 누르면
    1) question_issue_reports 에 한 줄 저장 (같은 사람·같은 문항·같은 날 1건, 학생은 하루 DAILY_MAX 건까지)
    2) 서로 다른 학생 AUTO_HIDE_STUDENTS 명 이상 또는 교사·관리자 1명이 신고하면 학생 출제에서 즉시 숨김 (question_flags)
    3) 그 문항의 첫 신고와 자동 숨김 순간에만 관리자 Gmail 로 알림 (Google Apps Script 웹 앱, scripts/gmail_notify.gs)
  ...
  메일에는 학생 이름·이메일을 넣지 않는다(문항 번호·단원·유형·신고 수만).
"""
```

```python
KINDS = {"stem": "\U0001F4DD 지문 오류", "figure": "\U0001F5BC 그림 없음·깨짐", "answer": "\u2705 정답·보기 불일치",
         "math": "\U0001F523 수식 깨짐", "other": "\U0001F4AC 기타"}
OPEN = ("new", "checking")                 # 아직 처리 중인 신고 (자동 숨김 판단에 셈)
NOTE_MAX = 300
DAILY_MAX = 10                             # 학생 1명이 하루에 보낼 수 있는 신고 수
AUTO_HIDE_STUDENTS = 2                     # 서로 다른 학생 몇 명이 신고하면 자동 숨김
```

## 2. 풀이 화면에서: on_report_send

```python
def on_report_send(kind, note, c):
    if not c or "st" not in c or not c.get("shown_qid"):
        return {msg: "\u26a0\ufe0f 신고할 문제를 찾지 못했어요."}
    if not kind:
        return {msg: "\u26a0\ufe0f 어떤 오류인지 먼저 골라 줘."}
    t, qid, sess = T(c), c["shown_qid"], c["st"]["session"]
    answered = sess.pending != qid
    q = t.pool.by_id.get(qid) or {}
    v = public_view(q)
    snap = {"stem": str(v.get("stem_md") or "")[:4000], "choices": list(v.get("choices") or []),
            "figure_paths": list(v.get("figure_paths") or []), "answered": answered,   # 정답·해설은 넣지 않음
            "source": q.get("source") or "", "source_ref": q.get("source_ref") or ""}  # 원본 번호 (보정할 때 찾기용)
    ...
    res = R.submit_report(STORE, TUTORS["student"].pool, {"uid": c.get("uid"), "role": c.get("role", "student")},
                          qid, kind, note, "quiz", snap, send=REPORT_SEND, known=t.pool.by_id)
```

- **신고 대상은 `shown_qid`**, 즉 지금 화면에 떠 있는 문항입니다. 다음 문제로 넘어간 뒤 신고해도 엉뚱한 문항을 가리키지 않게, 문제를 그릴 때마다(`render_question`) 기록해 둡니다.
- **스냅숏(`snap`)** 은 신고하는 순간 학생이 본 문제 글·보기·그림 경로입니다. 나중에 관리자가 문항을 고친 뒤에도 "그때 학생이 무엇을 봤는지" 를 확인할 수 있습니다. `public_view` 를 거치므로 정답·해설은 들어가지 않습니다.
- `source_ref` 는 원본 데이터의 번호입니다. 관리자가 신고 CSV 를 내려받아 로컬 원본에서 문항을 찾을 때 씁니다(13-1). 12-08 첫 신고 처리 때 이 값이 없어 문항을 찾기 어려웠고, 그 뒤에 더했습니다.
- 숨김은 언제나 **학생용 Pool** 에 적용합니다(`TUTORS["student"].pool`). 교사가 시험 삼아 풀다가 신고해도 학생 출제에서 빠지고, 교사 화면에서는 계속 보입니다.

## 3. 저장과 자동 숨김: submit_report

```python
def submit_report(store, pool, user: dict, qid: str, kind, note="", screen: str = "quiz", snapshot: dict | None = None,
                  send=None, known=None) -> dict:
    """신고 한 건 처리 -> {'code': ok|dup|limit|bad|fail|off, 'hidden': 숨겨졌는지}.
    pool: 학생 출제 문항(숨김을 적용할 곳). known: 그 밖에 신고를 받을 문항 id(교사 시험 풀이의 초안 문항 등)."""
    from app.store import StoreError
    qid = str(qid or "")
    if kind not in KINDS or not (qid in pool.by_id or qid in (known or ())):
        return {"code": "bad", "hidden": False}
    uid, role = user.get("uid"), user.get("role", "student")
    try:
        if store is None or not store.reports_ready():
            return {"code": "off", "hidden": False}
        if role == "student" and store.reports_count_today(uid) >= DAILY_MAX:
            return {"code": "limit", "hidden": False}
        res = store.add_report({"qid": qid, "reporter_id": uid, "reporter_role": role, "kind": kind,
                                "note": clean_note(note), "screen": screen, "snapshot": snapshot or {}})
        if res == "dup":
            return {"code": "dup", "hidden": qid in pool.hidden}
        if res != "ok":
            return {"code": "fail", "hidden": False}
        live = [r for r in store.reports_for(qid) if r.get("status", "new") in OPEN]
        newly = False
        if qid not in pool.hidden and should_hide(live):
            store.set_hidden(qid, True, "auto", uid)
            pool.hide(qid)
            newly = True
    except StoreError:
        return {"code": "fail", "hidden": False}
    reporters = len({r.get("reporter_id") for r in live})
    if reporters <= 1 or newly:
        ...
        (send or notify_async)(subject, body)
    return {"code": "ok", "hidden": qid in pool.hidden}
```

결과 코드마다 화면 안내가 정해져 있습니다.

| 코드 | 학생에게 보이는 말 |
|---|---|
| `ok` | 🙏 신고 고마워! 선생님이 확인할게. (숨겨졌으면 "이 문제는 다른 친구들에게 잠시 숨겼어요." 추가) |
| `dup` | 🙏 오늘 이미 신고한 문제예요. 고마워! |
| `limit` | 오늘은 신고를 더 보낼 수 없어요(하루 10건). 선생님께 직접 알려 줘. |
| `bad` | ⚠️ 이 문제는 신고할 수 없어요. |
| `off` | 지금은 신고 기능을 쓸 수 없어요. |
| `fail` | ⚠️ 신고를 저장하지 못했어요. 잠시 뒤 다시 해 주세요. (신고 창은 열어 둠) |

**같은 사람·문항·날짜는 1건**: 이 규칙은 파이썬이 아니라 **DB 가** 지킵니다. 008 SQL 의 표 정의에 `unique (qid, reporter_id, day)` 가 있고, 같은 줄을 또 넣으면 Supabase 가 409 를 돌려줍니다. `store.add_report` 는 409 를 `"dup"` 으로 바꿉니다. 학생이 버튼을 빠르게 두 번 눌러 요청 두 개가 동시에 와도 하나만 저장됩니다. 파이썬에서 "먼저 찾아보고 없으면 넣기" 로 하면 이 경우를 막지 못합니다.

### 자동 숨김 규칙

```python
def should_hide(reports: list[dict]) -> bool:
    """처리 중인 신고가 서로 다른 학생 AUTO_HIDE_STUDENTS 명 이상이거나 교사·관리자 1건 이상이면 숨긴다."""
    live = [r for r in reports if r.get("status", "new") in OPEN]
    if any(r.get("reporter_role") in ("teacher", "admin") for r in live):
        return True
    return len({r.get("reporter_id") for r in live if r.get("reporter_role") == "student"}) >= AUTO_HIDE_STUDENTS
```

- 학생 **한 명**의 신고로는 숨기지 않습니다. 장난이나 착각으로 멀쩡한 문항이 사라지지 않게 하기 위함입니다.
- 서로 다른 학생 **두 명**이 신고하거나, 교사·관리자가 한 번 신고하면 바로 숨깁니다. 잘못된 문항을 다른 학생이 계속 푸는 것을 막기 위함입니다.
- 관리자가 '문제 없음'·'수정 완료' 로 처리한 신고(`OPEN` 밖)는 세지 않습니다.
- 숨긴 문항은 `question_flags` 표에도 적어 두므로, 앱을 다시 시작해도 `load_hidden()` 이 다시 숨깁니다.

```python
def load_hidden() -> int:
    """앱 시작 때 DB 의 숨김 문항(question_flags)을 학생 출제에 적용한다."""
    ...
    for qid in ids:
        TUTORS["student"].pool.hide(qid)
    return len(ids)
```

숨김이 단원 카드를 없애지 않도록 한 08-3 의 규칙(합계에는 숨긴 문항도 셈)도 이 기능과 함께 생겼습니다.

## 4. 신고한 문제 건너뛰기

신고가 `ok` 나 `dup` 이면 신고 버튼을 잠그고, **답하기 전이었다면** '⏭ 이 문제 건너뛰기' 버튼을 보여 줍니다. 오류가 있는 문제를 억지로 풀게 하지 않기 위함입니다. 건너뛴 문제는 기록 없이 넘어가고 이번 세션에서 다시 나오지 않습니다(09-1 8절).

## 5. 관리자 메일: Apps Script 웹 앱

앱이 직접 메일을 보내려면 메일 서버 계정과 비밀번호가 필요합니다. 대신 **Google Apps Script 웹 앱**을 썼습니다. 관리자 구글 계정으로 만든 작은 스크립트가 요청을 받아, 그 계정의 Gmail 로 메일을 보냅니다.

```javascript
function doPost(e) {
  var data = {};
  try {
    data = JSON.parse((e && e.postData && e.postData.contents) || "{}");
  } catch (err) {
    return ContentService.createTextOutput("bad request");
  }
  var token = PropertiesService.getScriptProperties().getProperty("TOKEN");
  if (!token || data.token !== token) {
    return ContentService.createTextOutput("forbidden");
  }
  var subject = String(data.subject || "[수학튜터 오류신고]").slice(0, 200);
  var body = String(data.body || "").slice(0, 5000);
  MailApp.sendEmail(Session.getEffectiveUser().getEmail(), subject, body);
  return ContentService.createTextOutput("ok");
}
```

- **받는 주소를 어디에도 적지 않습니다.** `Session.getEffectiveUser().getEmail()` 은 스크립트를 배포한 사람의 주소입니다. 코드나 앱 설정에 관리자 이메일이 남지 않습니다.
- 웹 앱은 "모든 사용자" 가 호출할 수 있게 배포해야 앱 서버가 부를 수 있습니다. 대신 **TOKEN 이 맞는 요청만** 메일을 보냅니다. TOKEN 은 Apps Script 의 스크립트 속성과 HF Space 의 Secret `REPORT_NOTIFY_TOKEN` 에 같은 값으로 넣습니다.
- 개인 구글 계정의 하루 메일 한도(약 100통)를 넘지 않도록, 앱은 **문항의 첫 신고와 자동 숨김 순간에만** 보냅니다(`reporters <= 1 or newly`).

앱 쪽에서 보내는 함수입니다.

```python
def notify(subject: str, body: str, url: str | None = None, token: str | None = None, post=None) -> bool:
    """관리자 Gmail 알림 (Apps Script 웹 앱으로 HTTPS POST). 설정이 없거나 실패해도 예외를 내지 않는다."""
    url = os.environ.get("REPORT_NOTIFY_URL", "") if url is None else url
    token = os.environ.get("REPORT_NOTIFY_TOKEN", "") if token is None else token
    if not url.startswith("https://") or not token:
        return False
    ...


def notify_async(subject: str, body: str) -> None:
    """화면이 기다리지 않게 메일은 뒤에서 보낸다."""
    threading.Thread(target=notify, args=(subject, body), daemon=True).start()
```

- **메일은 뒤에서** 보냅니다(별도 스레드). Apps Script 는 응답에 몇 초 걸릴 수 있는데, 학생이 그동안 기다리지 않게 하기 위함입니다.
- 설정이 없거나(`REPORT_NOTIFY_URL` 없음) 보내기에 실패해도 **신고 저장은 그대로**입니다. 메일은 알림일 뿐이고, 신고는 관리자 화면 `/admin/reports` 에 모두 남습니다.

### 집필 중 확인한 한계

Apps Script 웹 앱은 TOKEN 이 틀려도 HTTP 상태 200 으로 `forbidden` 이라는 글자를 돌려줍니다. 앱의 `notify` 는 상태 코드(200~399)만 보고 성공으로 판단하므로, **TOKEN 이 서로 다르면 메일은 오지 않는데 Logs 에 `[알림 실패]` 도 찍히지 않습니다.** 신고 메일이 오지 않으면 다음 순서로 확인합니다(12-10 기준 코드는 그대로).

1. Apps Script 편집기에서 `testMail` 을 실행해 시험 메일이 오는지
2. HF Secret `REPORT_NOTIFY_TOKEN` 과 Apps Script 스크립트 속성 `TOKEN` 이 글자 하나까지 같은지(앞뒤 공백 포함)
3. Apps Script 의 '실행' 기록에 `doPost` 가 찍혔는지

## 6. 테스트

`tests/test_reports.py` 와 `tests/test_main_report.py` 가 가짜 저장소로 규칙을 확인합니다. 학생 1명 신고로는 숨기지 않음, 2명이면 숨김, 교사 1명이면 숨김, 같은 날 두 번은 `dup`, 하루 10건 제한, 메일은 첫 신고와 숨김 때만, 메일 본문에 학생 이름·이메일 없음 등입니다.

```powershell
python -m unittest tests.test_reports tests.test_main_report
```

```
Ran 29 tests in 0.335s

OK
```

## 핵심 설명

- **한 명은 기록, 두 명은 숨김.** 학생 한 명의 신고로는 숨기지 않고, 서로 다른 두 명이나 교사 한 명이면 바로 숨깁니다. 장난과 실제 오류 사이의 균형입니다.
- **중복은 DB 가 막습니다.** "같은 사람·문항·날짜 1건" 을 표의 `unique` 제약으로 두어, 동시에 온 요청도 하나만 저장됩니다.
- **알림은 덤, 기록이 본체.** 메일이 실패해도 신고는 저장되고, 학생 화면은 메일을 기다리지 않습니다. 메일에는 학생 정보가 없습니다.

## 직접 해 보기

1. 체험 모드(2권 02-1)에서 학생 두 명으로 같은 문항을 신고해, 두 번째 신고 뒤 그 문항이 숨겨지는지 확인해 보세요(2권 09-1 의 순서대로).
2. `AUTO_HIDE_STUDENTS` 를 3 으로 바꾸고 싶다면, 함께 바뀌어야 하는 테스트를 `tests/test_reports.py` 에서 찾아보세요.
3. 5절의 한계를 고친다면 어떻게 하면 좋을지 생각해 보세요. (예: 응답 본문이 `ok` 일 때만 성공으로 보기. 고칠 때는 테스트 먼저.)

## 2권에서 더 보기

- 2권 09-1 오류 신고 처리: 학생 신고부터 다시 공개까지(그림 포함)
