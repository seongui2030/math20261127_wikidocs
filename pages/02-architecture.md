01장에서는 도구를 준비하고 저장소를 받았습니다. 이 장에서는 코드를 한 줄씩 읽기 전에 **전체 지도**를 먼저 그립니다. 이 앱은 크게 두 부분으로 나뉩니다.

```
(1) 데이터 파이프라인 (내 PC 에서, 가끔)
    AI Hub zip ─04→ aihub_A/B/C.jsonl ─21·22→ A_fixed / B_sel.jsonl ─06→ DB
    EBSi PDF ─10~17→ ebsi_h1~h3.jsonl ─06→ DB
        │
        │ questions 표
        ▼
(2) 앱 (서버에서, 매일)
    브라우저 ─▶ 서버(server.py) ─▶ 화면(main.py, dashboards.py)
    화면 ─▶ 엔진(engine.py) ◀─ 문항(data_source.py)
    화면 ─▶ 기록(store.py) ─▶ Supabase answer_log
```

**① 데이터 파이프라인**은 원본 자료를 앱이 쓸 문항으로 바꾸는 일입니다. 내 PC 에서 스크립트로 하고, 데이터를 새로 받거나 오류를 고칠 때만 다시 돌립니다. **② 앱**은 학생이 매일 쓰는 프로그램입니다. 서버에서 계속 돌아갑니다. 두 부분은 **데이터베이스의 `questions` 표 하나로만** 이어집니다.

## 이 장에서 배울 것

- 데이터 파이프라인(받기 → 정규화 → 보정 → 적재)의 흐름과 단계별 파일
- 앱의 네 층: 서버·화면·엔진·저장소
- test 환경(내 PC)과 production 환경(Hugging Face Space + Supabase)의 차이
- 같은 코드가 두 환경에서 다르게 동작하게 만드는 방법: 환경변수

## 두 부분을 나눈 이유

처음에는 앱이 시작할 때 AI Hub zip 을 직접 읽어 문항을 만드는 방식도 생각했습니다. 그렇게 하지 않은 이유는 세 가지입니다.

1. **원본 데이터는 서버에 올릴 수 없습니다.** AI Hub 이용 조건상 원본을 공개 서버에 두면 안 되고, 크기도 수 GB 입니다. 정리된 문항만 DB 에 넣습니다.
2. **정리 작업은 느리고 사람이 개입합니다.** 1만 문항을 정규화하고 품질을 점검하는 데 몇 분이 걸립니다. 결과를 사람이 확인하고 손 보정도 합니다. 학생이 접속할 때마다 할 수 있는 일이 아닙니다.
3. **앱은 단순해야 오래 갑니다.** 앱은 "깨끗한 문항이 이미 있다"고 믿고, 고르고 채점하는 일만 합니다. 문항 품질 문제는 파이프라인에서 해결합니다.

## 문항 출처를 고르는 입구: load_questions

앱 쪽에서 문항을 읽는 곳은 단 하나입니다. `app/data_source.py` 의 `load_questions` 입니다.

```python
def load_questions(mode: str = "teacher", source: str | None = None) -> list[dict]:
    source = source or os.environ.get("DATA_SOURCE", "local")
    return load_supabase(mode) if source == "supabase" else load_local(mode=mode)
```

**핵심 설명**

- **문항 출처가 두 가지입니다.** `local` 은 내 PC 의 JSONL 파일, `supabase` 는 운영 DB 입니다. 환경변수 `DATA_SOURCE` 하나로 고릅니다.
- **두 출처가 같은 모양의 문항을 돌려줍니다.** JSONL 파일의 한 줄은 DB `questions` 표의 한 행과 열 이름이 같습니다. 06 스크립트가 파일을 그대로 DB 에 넣기 때문입니다. 그래서 화면과 엔진 코드는 문항이 어디서 왔는지 몰라도 됩니다.
- **기본값이 `local` 입니다.** 키 없이, 인터넷 없이 바로 화면을 띄워 볼 수 있습니다. 운영 서버는 `Dockerfile` 에서 `DATA_SOURCE=supabase` 로 바꿉니다(02-3).
- `mode` 는 누가 보는지(`teacher` / `student`)입니다. 01-1 에서 본 `_visible` 규칙이 여기서 적용됩니다.

이 함수 덕분에 test 환경에서 확인한 문항과 production 환경의 문항이 같다고 믿을 수 있습니다. 같은 파일에서 나왔기 때문입니다.

## 이 장의 구성

- [02-1. 데이터 파이프라인: 받기에서 적재까지](https://wikidocs.net/517467)
- [02-2. 앱 구조: 서버·화면·엔진·저장소](https://wikidocs.net/517468)
- [02-3. test 환경과 production 환경](https://wikidocs.net/517469)
