`configs/curriculum_units.yaml` 은 이 앱의 **단원 마스터**입니다. 영역 9개와 단원 125개, 단원 사이의 선수 관계, 단원을 찾는 단서(키워드)가 모두 이 한 파일에 있습니다.

## 이 장에서 배울 것

- 영역과 단원의 관계(한 단원이 여러 영역에 속할 수 있음)
- 단원 필드: `id`, `name`, `level`, `pilot`, `areas`, `prerequisites`, `keywords`
- id 규칙(U/M/E)과 `pilot` 이 화면에 미치는 영향
- 앱이 이 파일을 읽는 방법

## 1. 파일 맨 위: 고치는 사람을 위한 안내

파일은 주석으로 시작합니다. 이 파일을 고치는 사람이 알아야 할 것을 파일 안에 적어 두었습니다.

```yaml
# k12-math-rag-tutor 교육과정 단원 마스터 (단원 125개 = 고등 42 + 중학교 35 + 초등 48 / 영역 9개)
# - 이 파일이 단원 정보의 '단일 출처'입니다. DB 시드와 태깅 코드가 이 파일을 읽습니다.
# - 고치면: python scripts/gen_seed_units.py  ->  db/002_seed_units.sql 재생성 후 Supabase 에서 재실행
# - level  : high(고등) / middle(중학교 복습용) / elementary(초등). id 는 U01~U42(고등), M01~M35(중학교), E01~E48(초등) 로 고정입니다.
# - 초등 단원(E01~E48)은 scripts/23_elementary_units.py 가 아래 '초등 단원' 구역을 자동으로 다시 씁니다(직접 고치지 마세요).
# - pilot  : true 인 단원이 시범 운영 범위입니다. (고등 공통수학 19개 + 중학교 35개, 행렬은 문제 0개라 제외)
```

## 2. 영역

```yaml
areas:
  - {id: common, name: "공통수학", sort_order: 1}
  - {id: math1, name: "대수", sort_order: 2}
  - {id: math2, name: "미적분Ⅰ", sort_order: 3}
  - {id: stats, name: "확률과 통계", sort_order: 4}
  - {id: middle, name: "중학교 복습", sort_order: 5}
  - {id: e3, name: "초등 3학년", sort_order: 6}
  - {id: e4, name: "초등 4학년", sort_order: 7}
  - {id: e5, name: "초등 5학년", sort_order: 8}
  - {id: e6, name: "초등 6학년", sort_order: 9}
```

- 학생이 처음 보는 **영역 카드**가 이 목록입니다. `sort_order` 순서로 나옵니다.
- `id` 는 바꾸지 않고 `name` 만 바꿉니다. "수학I" → "대수", "수학II" → "미적분I" 로 이름을 바꿀 때도 `math1`, `math2` 는 그대로 두었습니다. id 는 문항·기록·통계에 쓰이므로, id 를 바꾸면 지난 기록과 이어지지 않습니다.

영역별 단원 수(영역 소속 기준)입니다.

| 영역 | 단원 수 |
|---|---|
| 공통수학 `common` | 20 |
| 대수 `math1` | 8 |
| 미적분I `math2` | 8 |
| 확률과 통계 `stats` | 7 |
| 중학교 복습 `middle` | 35 |
| 초등 3·4·5·6학년 `e3`~`e6` | 각 12 |

모두 더하면 126 으로 단원 수 125 보다 1 많습니다. '순열과 조합'(`U20`)이 공통수학과 확률과 통계 **두 영역**에 속하기 때문입니다.

## 3. 단원 하나

```yaml
  - id: U05
    name: "이차방정식"
    level: high
    pilot: true
    areas: [common]
    prerequisites: ["복소수", "이차방정식 (중3)"]
    keywords: ["이차방정식", "판별식", "근과 계수의 관계", "실근", "허근"]
```

| 필드 | 뜻 | 규칙 |
|---|---|---|
| `id` | 단원 번호 | 고등 `U`, 중학교 `M`, 초등 `E` + 두 자리. 한번 정하면 바꾸지 않음 |
| `name` | 화면에 보이는 이름 | 단원끼리 겹치지 않게. 같은 이름이 학교급마다 있으면 `이차방정식 (중3)` 처럼 구분 |
| `level` | 학교급 | `high` / `middle` / `elementary` |
| `pilot` | 시범 운영 범위인가 | `true` 면 문항이 없어도 단원 카드 후보 |
| `areas` | 속한 영역 | 여러 개 가능. 중학교는 `[middle]`, 초등은 학년 하나 |
| `prerequisites` | 선수 단원 이름 | 다른 단원의 `name` 을 그대로 적음 |
| `keywords` | 단원을 찾는 단서 | 성취기준 코드가 없는 EBSi 문항을 태깅할 때 씀(14장) |

**선수 단원을 id 가 아니라 이름으로 적은 이유**: 이 파일은 선생님이 직접 읽고 고칠 수 있어야 합니다. `prerequisites: [U04, M16]` 보다 `["복소수", "이차방정식 (중3)"]` 이 훨씬 읽기 쉽습니다. 이름이 틀리면 생성기가 바로 잡아 줍니다(06-3).

### 고등 단원이 중학교 단원을 선수로

`U05 이차방정식` 의 선수 단원에 `이차방정식 (중3)`(M16)이 있습니다. 고등 단원에서 막힌 학생에게 "중학교 복습" 의 어느 단원을 보면 되는지 알려 주기 위한 관계입니다. 이런 고등 → 중학교 관계가 20건 있습니다. 파일 주석에 적은 대로 이 관계는 교육과정 순서를 보고 정한 **초안**이라, 학교에서 판단해 고쳐 쓰도록 했습니다. 거꾸로 중학교 단원이 고등 단원을, 초등 단원이 중·고등 단원을 선수로 요구하는 것은 생성기가 막습니다(06-3).

## 4. pilot 과 단원 카드

`pilot: true` 인 단원은 102개입니다. 고등은 공통수학 19개만 시범이고(행렬은 AI Hub 문항이 0개라 제외), 대수·미적분I·확률과 통계 단원은 `pilot: false` 입니다.

앱은 단원 카드 후보를 이렇게 고릅니다.

```python
def load_units(with_questions: set | None = None) -> list[dict]:
    """시범 단원(pilot) + 문항이 있는 단원. [{'id','name','level','areas'}...]
    with_questions: 문항이 들어 있는 단원 id 모음. EBSi 고2·고3(수학Ⅰ·Ⅱ, 확률과 통계)처럼 pilot 이 아니어도
    문항이 있으면 카드가 생긴다. (AI Hub 만 있을 때는 비시범 단원 문항이 0개라 화면이 지금과 같음)"""
    extra = set(with_questions or ())
    return [{"id": u["id"], "name": u["name"], "level": u["level"], "areas": list(u.get("areas") or [])}
            for u in _yaml()["units"] if u.get("pilot") or u["id"] in extra]
```

`app/data_source.py` 입니다. 앱이 시작할 때 `app/main.py` 가 불러온 모든 문항의 `unit_id` 를 모아 넘깁니다.

```python
_UNITS = load_units({r.get("unit_id") for r in _ALL_ROWS})              # 시범 단원 + 문항이 있는 단원
```

- **시범 단원이거나 문항이 있는 단원**만 카드 후보가 됩니다. EBSi 고2 문항(14장)을 넣었을 때 `pilot: false` 인 대수·미적분I 단원에도 카드가 생긴 것이 이 덕분입니다. YAML 을 고치지 않아도 문항이 들어오면 카드가 열립니다.
- 후보가 된 단원도 문항이 10개 미만이면 카드가 열리지 않습니다(08-3 의 얇은 단원 규칙).
- 앱은 DB 의 `units` 표가 아니라 **YAML 을 직접 읽습니다.** 그래서 YAML 을 고치면 Space 를 다시 배포해야 화면에 반영됩니다(12-5). DB 의 `units` 표는 문항과 풀이 기록이 있는 단원만 가리키게 하는 외래 키 역할입니다(06-3).

## 5. 시험으로 지키기

영역 이름을 바꿀 때 만든 테스트입니다(`tests/test_area_names.py`).

```python
    def test_area_names_and_order(self):
        self.assertEqual([(a["id"], a["name"]) for a in load_areas()],
                         [("common", "공통수학"), ("math1", "대수"), ("math2", "미적분Ⅰ"),
                          ("stats", "확률과 통계"), ("middle", "중학교 복습"),
                          ("e3", "초등 3학년"), ("e4", "초등 4학년"), ("e5", "초등 5학년"), ("e6", "초등 6학년")])

    def test_units_keep_area_ids(self):
        units = load_units({f"U{i}" for i in range(21, 37)})
        self.assertEqual(sum(1 for u in units if "math1" in u["areas"]), 8)
        self.assertEqual(sum(1 for u in units if "math2" in u["areas"]), 8)
```

```powershell
python -m unittest tests.test_area_names
```

```
Ran 5 tests in 0.117s

OK
```

다섯 테스트는 영역 이름과 순서, 이름을 바꿔도 영역 id 와 소속 단원이 그대로인지, 옛 이름이 화면에서 사라졌는지, 학생이 "수학1 할래" 라고 말해도 고등 단원을 고르는지, 생성된 시드 SQL 에 새 이름이 들어 있는지를 확인합니다.

## 핵심 설명

- **이름은 바꿔도 id 는 바꾸지 않습니다.** 화면 글자는 언제든 바뀔 수 있지만, 기록을 잇는 열쇠는 그대로여야 합니다.
- **사람이 읽을 수 있는 형식(YAML)** 을 단일 출처로 고른 것은, 단원 체계를 정하는 사람이 개발자가 아니라 수학 교사이기 때문입니다.
- **자동으로 만드는 구역은 손대지 않습니다.** 초등 48개는 `23_elementary_units.py` 가 대응표로 다시 쓰므로(07-2), 손으로 고치면 다음 실행 때 사라집니다. 파일 주석에 그렇게 적어 두었습니다.

## 직접 해 보기

1. YAML 에서 `U20 순열과 조합` 을 찾아 `areas` 가 두 개인 것을 확인하고, 06-3 의 생성 결과(`db/002_seed_units.sql`)에서 `U20` 이 `unit_areas` 에 두 줄로 들어가는지 찾아보세요.
2. `pilot: false` 인 고등 단원 23개 중 하나를 골라, 문항이 0개일 때와 EBSi 문항이 들어왔을 때 카드가 어떻게 달라지는지 `load_units` 코드로 설명해 보세요.
3. 우리 학교 진도에 맞춰 `prerequisites` 를 고친다면, 고친 뒤 무엇을 실행하고 어디에 반영해야 하는지 순서대로 적어 보세요(06-3, 12장).

## 2권에서 더 보기

- 2권 07-3 우리 학교에 필요한 단원 고르기
