03~07장에서는 AI Hub 의 **라벨이 붙은** 문항(JSON)을 앱에 넣었습니다. 이 장에서는 라벨이 **하나도 없는** 자료를 같은 앱의 문항으로 바꿉니다. EBSi 에서 내려받은 전국연합학력평가 수학 **PDF** 입니다. 2026년 11월 말부터 12월 3일까지 고1·고2·고3 PDF 198개(문제지·해설지)를 문항 2,940개로 바꾼 실제 작업을 단계별로 정리했습니다.

AI Hub 문항으로 앱이 이미 돌아간다면 이 장은 건너뛰어도 됩니다. 하지만 "우리 학교가 가진 PDF 시험지도 넣을 수 있을까?"를 생각하는 선생님이라면 이 장의 방법을 그대로 쓸 수 있습니다.

## 이 장에서 배울 것

- EBSi 고1~고3 모의고사 PDF 를 문항 JSONL 로 바꾸는 전체 단계(10~20번 스크립트)
- AI Hub 와 다른 점: 라벨이 없어 PDF 글자 좌표에서 문항·수식·그림을 복원
- 정답·해설 대조, 단원·난이도(배점) 태깅, 적재 파일 만들기
- 변환기를 고친 뒤 이미 적재한 학년이 바뀌지 않았는지 회귀 확인하기
- 이용 허락을 확인하기 전에는 학생에게 보이지 않게 막는 방법

## 다룰 소스코드

앱 저장소(`math20261127`) 기준 경로입니다. 각 쪽에서 발췌할 부분과 함께 핵심 설명을 붙입니다.

- `scripts/rename_ebsi_pdfs.py` — PDF 이름 정리(14-1)
- `scripts/10_ebsi_chunk.py` — 2단 편집 PDF 를 문항으로 나누기(14-2)
- `scripts/11_ebsi_eqmap.py`, `scripts/12_ebsi_latex.py`, `scripts/ebsi_tables.py` — 수식·표 복원(14-3)
- `scripts/13_ebsi_solution.py`, `scripts/14_ebsi_review.py` — 정답·해설 대조(14-4)
- `scripts/15_ebsi_figures.py`, `scripts/18_ebsi_solution_figures.py`, `scripts/19_check_storage.py` — 그림(14-5)
- `scripts/16_ebsi_units.py`, `scripts/17_ebsi_build_load.py`, `scripts/20_coverage_all.py` — 태깅·적재 파일·집계(14-6)
- `db/005_ebsi_search.sql`, `db/006_ebsi_embedding.sql` — EBSi 전용 열(14-6)
- `tools/review/regress.py`, `tools/review/install.py` — 변환기 수정 뒤 회귀 확인(14-6)
- `docs/005_EBSi_처리_설계와_인수인계.md` — 설계와 진행 상태를 한 장으로 모은 문서

## 이 장의 구성

- [14-1. 모의고사 PDF 받기와 이름 정리](14-1-ebsi-pdfs.md)
- [14-2. 문항 나누기: 2단 편집 PDF 청킹](14-2-ebsi-chunk.md)
- [14-3. 수식 복원: 글꼴 코드에서 LaTeX 로](14-3-ebsi-latex.md)
- [14-4. 정답표와 해설 대조](14-4-ebsi-solutions.md)
- [14-5. 문제·해설 그림 자르기](14-5-ebsi-figures.md)
- [14-6. 단원·난이도 태깅과 적재 파일](14-6-ebsi-units-load.md)

## 전체 흐름

스크립트 번호는 **만든 순서**라서 실행 순서와 꼭 같지는 않습니다. 실제로는 아래 순서로 돌립니다. 모든 단계는 내 PC 에서만 돌고, 유료 API 없이 됩니다. 인터넷은 임베딩 모델을 처음 한 번 내려받을 때만 필요합니다.

```
EBSi PDF (mathA_mun_ER8UB6CG.pdf …)
   │ rename_ebsi_pdfs.py            회차 이름으로 바꾸기 → 2020_03_hs1_problem.pdf    (14-1)
   ▼
data/ebsi/h1, h2, h3/              문제지·해설지 짝
   │ 10_ebsi_chunk.py               2단 편집 → 문항 30개로 자르기                      (14-2)
   ▼
data/ebsi/chunks/
   │ 11_ebsi_eqmap.py               수식 글꼴 코드 → LaTeX 글자 (1단계)                (14-3)
   │ 12_ebsi_latex.py               좌표로 분수·지수·근호·연립 복원 (2단계)
   ▼
data/ebsi/latex/                    문항 본문·보기·배점
   │ 13_ebsi_solution.py            정답표 읽기 + 해설 자르기                          (14-4)
   │ 14_ebsi_review.py              원본 해설 화면과 나란히 보고 사람이 확인
   ▼
data/ebsi/solutions/, review/
   │ 15_ebsi_figures.py             문항 그림·문항 이미지 자르기                       (14-5)
   │ 18_ebsi_solution_figures.py    해설 그림 자르기
   ▼
data/ebsi/figures/
   │ 16_ebsi_units.py               단원 태깅, 난이도 = 배점, 등급 A/B/C               (14-6)
   │ 17_ebsi_build_load.py          questions 한 행씩 + 임베딩(bge-m3 1024차원)
   ▼
data/ebsi/load/ebsi_h1.jsonl …      ──► 06_load_supabase.py --dry-run ──► (선생님이) 적재
                                     20_coverage_all.py  AI Hub 와 합친 단원별 표
```

적재부터는 03~12장에서 만든 길을 그대로 씁니다. `06_load_supabase.py` 가 AI Hub 문항과 같은 `questions` 표에 넣습니다. 앱은 `source` 가 `ebsi` 인지 `aihub` 인지 따지지 않고 같은 영역·단원·난이도 카드로 보여 줍니다.

## AI Hub 와 무엇이 다른가

| | AI Hub (03~07장) | EBSi (이 장) |
|---|---|---|
| 입력 | 문항마다 JSON 라벨(본문·정답·해설·단원) | PDF 뿐. 라벨 없음 |
| 문항 경계 | 파일 하나 = 문항 하나 | 2단 편집 쪽에서 번호 위치로 찾아야 함 |
| 수식 | LaTeX 문자열이 들어 있음 | 한글 수식 글꼴의 **사용자 정의 코드**(U+E000~U+F8FF)로 찍혀 있어 그대로 읽으면 깨진 글자 |
| 정답 | 라벨에 있음 | 해설지 첫 쪽의 정답표(5칸 x 6줄)를 읽어야 함 |
| 단원 | 성취기준 코드로 자동 연결(05장) | 없음. 사람(또는 AI 도우미)이 문항을 읽고 태깅 |
| 난이도 | 라벨의 난이도 | 배점으로 추정(2점 하, 3점 중, 4점 상) |
| 그림 | 그림 파일이 따로 있음 | PDF 안 이미지·선 상자를 잘라야 함 |
| 권리 | AI Hub 이용 약관 | EBSi·교육청 자료 이용 조건을 따로 확인해야 함 |

EBSi 작업은 대부분 두 가지입니다. **PDF 가 잃어버린 구조를 좌표로 되살리는 일**, 그리고 **되살린 결과를 원본과 맞춰 보는 일**입니다.

## 실제 결과

필자가 2026-12-03 까지 만든 결과입니다. 숫자는 저장소의 `data/ebsi/` 산출물에서 다시 세었습니다.

| 학년 | 회차 | 문항 | A(글자로 완비) | B(그림·상자 함께 표시) | C(사용 보류) | 그림 있는 문항 |
|---|---:|---:|---:|---:|---:|---:|
| 고1(h1) | 28 | 840 | 540 | 298 | 2 | 189 |
| 고2(h2) | 28 | 840 | 578 | 262 | 0 | 144 |
| 고3(h3) | 42 | 1,260 | 773 | 487 | 0 | 240 |
| 합계 | 98 | 2,940 | 1,891 | 1,047 | 2 | 573 |

- 정답·해설은 2,940문항 **모두** 원본 해설 화면과 대조했습니다(`14_ebsi_review.py status` → `전체 2940/2940`). 그중 566문항(약 19%)은 자동 변환한 해설을 사람이 고쳤습니다. 자동 변환만 믿었다면 다섯 문항 중 하나꼴로 틀린 해설이 학생에게 갔을 것입니다. 대조한 뒤 변환 규칙이 바뀌어 글이 달라진 9문항도 있었습니다. 이 책을 쓰며 찾아 2026-12-14 에 다시 대조했고, 9문항 모두 원본과 같았습니다. 그 과정은 14-4 6절에 그대로 적었습니다.
- 단원 태깅도 2,940/2,940 끝냈습니다. 확신도는 high 2,492, mid 437, low 11 입니다. low 는 따로 목록(`unit_tags_low.csv`)으로 빼서 다시 봤습니다.
- 난이도는 배점에서 정하므로 세 학년 모두 하 10%, 중 47%, 상 43% 로 같습니다(고1 84/392/364).
- 고3 은 해마다 학력평가·모의평가·수능 7회씩 6년이라 42회차입니다. 수능은 홀수형 문제지(`_problem_odd.pdf`)를 썼습니다.
- 고1·고2 1,680문항은 2026-12-01~02 에, 고3 1,260문항은 그 뒤에 운영 DB 에 적재했습니다. 2026-12-14 에 SQL 로 다시 세어 보니 세 학년 2,940문항이 모두 들어 있었습니다(h1 840·h2 840·h3 1,260, 해설·임베딩 빠짐 없음). 이렇게 세는 SQL 은 14-6 에서 다룹니다.

## 핵심 코드: 학생에게 바로 보이지 않게

EBSi 문항을 `questions` 한 행으로 만드는 곳은 `scripts/17_ebsi_build_load.py` 입니다. 자세한 설명은 14-6 에서 하고, 여기서는 이 장 전체를 지키는 규칙 몇 줄만 봅니다.

```python
# scripts/17_ebsi_build_load.py (발췌)
LEVEL = {2: "low", 3: "mid", 4: "high"}
...
            rows.append({
                "source": "ebsi", "source_ref": f"{e}_q{n:02d}",
                ...
                "rights_status": "unreviewed", "grade_code": f"h{a.grade}", "unit_id": t["unit_id"],
                "difficulty": LEVEL[q["points"]], "score": q["points"],
                ...
                "verified": True,
                "verify_note": "정답표 판독 + 해설 원본 화면 대조 완료(2026-12-01), 단원은 Claude 태깅(확신도 source_meta)",
                "status": "draft",
                ...
            })
```

- **`status: "draft"`, `rights_status: "unreviewed"`** — 모든 EBSi 문항은 "검수 전·권리 미확인" 상태로 들어갑니다. 앱이 문항을 누구에게 보여 줄지는 아래 함수가 정합니다. 그래서 이 두 값이면 학생 화면에는 나오지 않습니다.

```python
# app/data_source.py (발췌)
def _visible(row: dict, mode: str) -> bool:
    status = row.get("status", "draft")
    if mode == "teacher":
        return status in ("draft", "published")
    return status == "published" and row.get("rights_status") == "cleared"
```

  교사는 draft 문항까지 미리 볼 수 있고, 학생은 `published` 이면서 `cleared` 인 문항만 봅니다. 이용 조건을 확인한 뒤 공개로 바꾸는 일은 **사람이** 합니다. `STUDENT_POOL=draft` 를 설정하면 학생에게도 draft 문항을 보여 줄 수 있는데, 이것도 선생님이 결정할 일입니다.
- **`verified: True` 와 `verify_note`** — "정답이 맞다"는 표시는 정답표 판독과 화면 대조를 **다 끝낸 뒤**에만 붙입니다. 무엇을 근거로 맞다고 했는지도 문장으로 남겼습니다. 나중에 신고가 들어오면(13-1) 어디부터 의심할지 알 수 있습니다.
- **`difficulty = LEVEL[배점]`** — 난이도는 추정값이라 `source_meta.difficulty_source = "배점 추정"` 을 함께 남깁니다. 추정한 값과 확인한 값을 구별해 두는 것이 이 장 전체의 습관입니다.

## 이 장에서 지킨 원칙

1. **정답은 100% 정확해야 한다.** 객관식은 "정답표 번호 = 해설이 고른 번호 = 보기 순서"를, 주관식은 "정답표 숫자 = 해설 마지막 값"을 문항마다 확인했습니다(14-4). 채점은 정답표 기준의 결정적 비교이고, AI 가 채점하지 않습니다.
2. **모르면 추측하지 않고 표시한다.** 변환기가 읽지 못한 수식·표에는 `needs_review` 와 검토 사유를 남깁니다. 그런 문항은 등급 C 로 빼거나, 문항 이미지를 함께 보여 주는 B 로 둡니다.
3. **고친 것은 덮어쓰이지 않는 곳에 남긴다.** 사람이 고친 해설·본문은 `data/ebsi/review/*_overrides.jsonl` 에 따로 쌓습니다. 변환기를 다시 돌려도 이 파일 내용이 우선합니다. 그래서 변환기를 고쳐도 사람이 확인한 결과는 사라지지 않습니다.
4. **변환기를 고치면 회귀부터 본다.** 변환기를 고칠 때마다 `tools/review/regress.py` 로 이미 적재한 학년의 결과를 다시 만들어 비교했습니다. 의도하지 않은 변화는 **0** 이어야 합니다. 의도한 변화도 있었습니다. 고2 를 처리하며 12번 변환기에 일반 규칙(시험지 끝 '※ 확인 사항' 안내문 지우기, 빈칸 '(가)' 괄호 정리)을 넣었더니 이미 적재한 고1 도 33행(본문 32·해설 4, 겹침 포함)이 좋아졌습니다. 이렇게 바뀐 행만 모아 갱신 파일(`ebsi_h1_update.jsonl`)을 만들고 `06 --refresh --with-solution` 으로 반영했습니다(14-6).
5. **외부 쓰기는 사람이.** Storage 업로드, DB 적재, 공개 전환은 선생님이 직접 합니다. AI 코딩 도구는 적재 파일과 `--dry-run` 결과까지만 만듭니다.

## 직접 해 보기

EBSi 원본 PDF 와 `data/ebsi/` 산출물은 저작권 때문에 GitHub 저장소에 들어 있지 않습니다(`.gitignore`). 아래 출력은 필자 PC 에서 실행한 결과입니다. 각 쪽의 "직접 해 보기"는 여러분이 EBSi 에서 직접 받은 PDF 로 따라 할 수 있게 썼습니다.

```powershell
cd D:\math2026113-_pdf\math20261127
python scripts\14_ebsi_review.py status     # 해설 화면 대조 진행 상황
python scripts\16_ebsi_units.py status      # 단원 태깅 진행 상황
```

```
2020_03_hs1: 30/30 (수정 2)
2020_03_hs2: 30/30 (수정 5)
...
2026_11_hs3: 30/30 (수정 11)
전체 2940/2940

전체 2940/2940  확신도 {'high': 2492, 'mid': 437, 'low': 11}
```

`30/30` 이 아닌 회차가 있으면 그 회차에 아직 확인하지 않은 문항이 남았다는 뜻입니다. 두 명령 모두 읽기만 하므로 언제 돌려도 안전합니다.

> PowerShell 에서 한글이 깨져 보이면 `$env:PYTHONIOENCODING="utf-8"` 을 먼저 실행하세요.

## 2권에서 더 보기

- 2권 07장 "실제 데이터": AI Hub 실제 데이터로 04 → 21 → 22 → 06 을 따라 하는 실습입니다. 적재는 EBSi 와 같은 06 단계를 씁니다.
