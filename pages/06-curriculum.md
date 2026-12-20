04장에서 문항마다 `unit_id`(단원)와 `difficulty`(난이도)를 붙였습니다. 이 두 값이 앱의 뼈대입니다. 학생 화면의 카드(영역 → 단원 → 난이도), 학습 사다리, 단원 띠, 담임·관리자 통계가 모두 이 두 값으로 문항을 묶습니다. 이 장은 그 "단원" 이 어디서 정해지고, 어떻게 DB 와 앱에 똑같이 들어가는지를 다룹니다.

## 이 장에서 배울 것

- 2022 개정 교육과정 기준으로 영역 9개·단원 125개를 정한 방식
- 단원 정보의 **단일 출처** `configs/curriculum_units.yaml`
- 문항의 성취기준 코드를 단원에 잇는 매핑표 `configs/standard_unit_map.csv`
- YAML 을 검사하고 DB 시드 SQL 을 만드는 생성기 `scripts/gen_seed_units.py`
- 난이도 `low`/`mid`/`high` 와 화면의 하·중·상

## 이 장의 결과

| 항목 | 값 |
|---|---|
| 영역 | 9개: 공통수학, 대수, 미적분I, 확률과 통계, 중학교 복습, 초등 3~6학년 |
| 단원 | 125개 = 고등 `U01~U42` 42개 + 중학교 `M01~M35` 35개 + 초등 `E01~E48` 48개 |
| 시범 운영(pilot) | 102개 (고등 19 + 중학교 35 + 초등 48) |
| 영역 소속 | 126건 ('순열과 조합' 한 단원이 두 영역에 속해 단원 수보다 1 많음) |
| 선수 관계 | 105건 (그중 고등 → 중학교 20건) |
| 성취기준 매핑 | 105행, 단원 54개에 연결 (중·고등) |

## 다룰 소스코드

앱 저장소(`math20261127`) 기준 경로입니다.

- `configs/curriculum_units.yaml` — 영역·단원·선수 관계·키워드 (단일 출처)
- `configs/standard_unit_map.csv` — 성취기준 코드 → 단원
- `scripts/gen_seed_units.py` — 검사와 `db/002_seed_units.sql` 생성
- `app/data_source.py` 의 `load_units`, `load_areas`, `unit_names` — 앱이 YAML 을 읽는 곳
- `app/engine.py` 의 `LEVELS`, `LEVEL_KO` — 난이도 표기

## 왜 "단일 출처" 인가

단원 정보는 세 곳에서 필요합니다.

```
                    configs/curriculum_units.yaml   ← 사람이 고치는 곳은 여기 하나
                     │            │             │
       gen_seed_units.py     app/data_source.py   04·16·23 스크립트
                     ▼            ▼             ▼
   db/002_seed_units.sql     학생 화면의 카드     문항 태깅(단원 붙이기)
   (Supabase 의 units 표:    (영역 → 단원)       (매핑표·키워드)
    문항·기록의 외래 키)
```

단원 목록이 DB 시드 SQL, 앱 코드, 태깅 스크립트에 따로 있으면, 단원 이름 하나를 고칠 때 세 곳을 다 고쳐야 하고 한 곳을 빠뜨리면 화면의 카드 이름과 통계의 단원 이름이 달라집니다. 그래서 **YAML 한 파일만 사람이 고치고, 나머지는 그 파일을 읽거나 그 파일로 만들도록** 했습니다. 2022 개정에 맞춰 영역 이름 "수학I·수학II" 를 "대수·미적분I" 로 바꿀 때도 YAML 두 줄을 고치고 생성기를 한 번 돌리는 것으로 끝났습니다(06-1).

## 이 장의 구성

- [06-1. curriculum_units.yaml: 영역과 단원](https://wikidocs.net/517486)
- [06-2. 성취기준 → 단원 매핑: standard_unit_map.csv](https://wikidocs.net/517487)
- [06-3. 단원 시드 SQL 만들기: gen_seed_units.py](https://wikidocs.net/517488)

## 이어지는 장

- 08장 채점 엔진: 단원·난이도로 문항 묶음(Pool)을 만들고, 문항이 10개 미만인 '얇은' 단원을 처리하는 규칙
- 07장 초등 추가: 초등 단원 48개는 `scripts/23_elementary_units.py` 가 YAML 의 초등 구역을 자동으로 다시 씀
- 14장 EBSi: 성취기준 코드가 없는 PDF 문항은 YAML 의 `keywords` 로 단원을 찾음
