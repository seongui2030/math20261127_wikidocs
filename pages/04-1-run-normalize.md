정규화의 속 내용을 보기 전에, 먼저 실행해 보고 결과 파일을 확인합니다. 어떤 결과가 나오는지 알고 나면 코드를 읽기가 훨씬 쉽습니다.

## 이 장에서 배울 것

- `--root`, `--out`, `--limit` 등 실행 옵션
- 출력 파일: `aihub_A/B/C.jsonl`, `normalize_report.txt`, `coverage_after.csv`
- 맛보기(`--limit 500`)로 먼저 확인하는 습관
- 문항 하나의 원본을 바로 보는 `--inspect`
- `main` 함수의 흐름: 읽기 → 정규화 → 등급별로 쓰기 → 보고서

## 1. 실행 옵션

```python
def main() -> None:
    ap = argparse.ArgumentParser(description="AI Hub 라벨링 zip -> 정제 JSONL")
    ap.add_argument("--root", type=Path, required=True, help="TL_*/VL_* zip 이 있는 폴더 (예: D:\\수학)")
    ap.add_argument("--out", type=Path, default=ROOT / "data" / "aihub_normalized")
    ap.add_argument("--unit-map", type=Path, default=ROOT / "configs" / "standard_unit_map.csv")
    ap.add_argument("--units-yaml", type=Path, default=ROOT / "configs" / "curriculum_units.yaml")
    ap.add_argument("--elem-map", type=Path, default=ROOT / "configs" / "elementary_unit_map.csv",
                    help="초등 (학년, 학기, 성취기준) -> 단원 대응표")
    ap.add_argument("--school", help="이 학교급 zip 만 읽기 (예: 초등학교). 출력 폴더를 따로 주세요(--out)")
    ap.add_argument("--limit", type=int, help="맛보기: 앞에서 이 개수만 처리")
    ap.add_argument("--inspect", nargs="+", metavar="SOURCE_REF", help="문항 이름(예: S3_중등_1_000005)의 원본 상자 구조를 출력하고 끝냄")
    ap.add_argument("--dump-tables", type=int, default=0, help="표가 든 원본 N개를 tables_dump.jsonl 로 저장(변환 확인용)")
    a = ap.parse_args()
```

| 옵션 | 뜻 | 필자가 쓴 값 |
|---|---|---|
| `--root` | 라벨 zip 이 있는 폴더 (필수) | 내려받은 `1.데이터` 폴더 |
| `--out` | 결과를 쓸 폴더 | 기본값 `data/aihub_normalized` |
| `--unit-map` | 중·고등 성취기준 → 단원 대응표 | 기본값 |
| `--elem-map`, `--school` | 초등 처리용 (7장) | 초등 때만 |
| `--limit` | 앞의 N개만 처리 | 처음에 `500` |
| `--inspect` | 지정한 문항의 원본 상자만 출력하고 끝 | 문제 문항을 조사할 때 |
| `--dump-tables` | 표가 든 원본 N개를 따로 저장 | 표 변환을 확인할 때 |

**핵심 설명**

- **기본값을 저장소 기준 경로로** 잡았습니다(`ROOT / "configs" / …`). 어느 폴더에서 실행하든 같은 파일을 찾습니다. `ROOT` 는 스크립트 파일 위치에서 한 단계 위, 곧 저장소 맨 위 폴더입니다.
- **필수 옵션은 `--root` 하나**입니다. 원본 위치는 PC 마다 다르므로 기본값을 두지 않았습니다. 03-2 에서 본 22번 스크립트의 `RAW`(기본값이 필자 PC 경로)와 비교해 보세요.
- **도움말에 예시를 넣었습니다.** `--help` 로 보면 `(예: D:\수학)`, `(예: S3_중등_1_000005)` 처럼 무엇을 넣을지 바로 보입니다.

## 2. 맛보기 실행

처음에는 500개만 처리합니다. 출력 폴더도 따로 줍니다. 진짜 결과 파일을 덮어쓰지 않기 위해서입니다.

```powershell
cd D:\math20261127
$D = "D:\AIHub_Data\download\30.수학_교과_문제_풀이과정_데이터\3.개방데이터\1.데이터"
python scripts\04_normalize_aihub.py --root $D --out data\try500 --limit 500 --school 중학교
```

`--school 중학교` 를 붙인 이유가 있습니다. 지금 받은 폴더에는 초등 zip 도 들어 있고, 파일 이름 순서상 `TL_01.초등학교_3학년` 이 맨 앞입니다. 그냥 500개를 처리하면 **500개 모두 초등 문항**이 됩니다. 필자가 처음 돌렸을 때도 그랬습니다. `--school` 은 zip 이름에 그 글자가 든 것만 읽으므로, 중학교 문항으로 맛보기를 할 수 있습니다.

1초도 안 되어 보고서가 나옵니다.

```
AI Hub 정제 결과  (읽은 JSON 500개, 중복 source_ref 0개 제외, 출력 500개)
등급: A 221 | B 235 | C 44
  - A+B(사용 가능 후보) 456개 / 바로 쓸 수 있는 A 221개
...
```

`data\try500\aihub_A.jsonl` 을 VS Code 로 열어 몇 줄을 읽어 봅니다. 확인할 것은 세 가지입니다.

1. 지문(`stem_md`)이 사람이 읽을 수 있는 문장인가? HTML 태그가 남아 있지 않은가?
2. 객관식 보기(`choices`)가 ①~⑤ 다섯 개이고 순서가 맞는가?
3. 단원(`unit_id`)이 비어 있지 않은가?

이상이 있으면 전체를 돌리기 전에 고칩니다. 500개는 1초 안에 끝나므로, 고치고 다시 돌리기를 빠르게 반복할 수 있습니다.

> `data\try500` 은 `data/` 아래라 `.gitignore` 에 걸려 GitHub 에 올라가지 않습니다. 확인이 끝나면 지워도 됩니다.

## 3. 전체 실행

```powershell
python scripts\04_normalize_aihub.py --root $D
```

중·고등만 처리하던 때의 실제 출력은 02-1 에서 본 보고서와 같습니다.

```
  ... 2000개 처리
  ... 4000개 처리
  ...
AI Hub 정제 결과  (읽은 JSON 10228개, 중복 source_ref 0개 제외, 출력 10228개)
등급: A 5674 | B 3967 | C 587
...
[저장] D:\math20261127\data\aihub_normalized
```

지금 받은 폴더에는 초등 zip 도 함께 들어 있습니다. 초등은 학기까지 따져 단원을 정하고 더 엄격하게 점검해야 해서 따로 처리합니다(7장). 중·고등 결과에 초등이 섞이지 않게 하려면, 초등 zip 이 없는 폴더(03-2 의 복사본에서 초등 파일을 뺀 폴더)를 `--root` 로 줍니다. `--school` 은 학교급 하나만 고르므로 중학교와 고등학교를 함께 고를 수는 없습니다.

## 4. main 의 흐름

`main` 의 가운데 부분이 실제 일을 합니다.

```python
    files = {t: (a.out / f"aihub_{t}.jsonl").open("w", encoding="utf-8") for t in ("A", "B", "C")}
    total = 0
    try:
        for data, origin in iter_label_files(a.root, a.limit, a.school):
            total += 1
            if total % 2000 == 0:
                print(f"  ... {total}개 처리")
            if not isinstance(data, dict):
                stats["json_parse_fail"] += 1
                continue
            res = normalize_one(data, origin, unit_map, stats, dump)
            if res is None:
                continue
            row, tier = res
            ref = row["source_ref"]
            if ref in seen:
                dups += 1
                continue
            seen[ref] = origin["zip"] or origin["json"]
            tier_count[tier] += 1
            ...
            matrix[(row["unit_id"] or "?", row["difficulty"] or "?")][tier] += 1
            files[tier].write(json.dumps(row, ensure_ascii=False) + "\n")
    finally:
        for f in files.values():
            f.close()
```

**핵심 설명**

- **등급별 파일 세 개를 미리 열어 두고** 문항마다 맞는 파일에 한 줄씩 씁니다. 1만 문항을 메모리에 모았다가 한 번에 쓰지 않습니다.
- **`try … finally`** 는 중간에 오류가 나도 파일을 닫게 합니다. 닫지 않으면 마지막 몇 줄이 디스크에 쓰이지 않은 채 남을 수 있습니다.
- **2000개마다 진행 상황을 출력합니다.** 몇 분 동안 아무 출력이 없으면 멈춘 것인지 도는 것인지 알 수 없습니다.
- **중복 검사(`seen`)**: 같은 `source_ref` 가 두 번 나오면 두 번째는 버리고 개수를 셉니다. Training 과 Validation 에 같은 문항이 있을 가능성에 대비한 것입니다. 실제로는 0개였지만, 0개라는 것을 보고서로 **확인했다는 것**이 중요합니다.
- **`ensure_ascii=False`** 는 한글을 `\uc218` 같은 코드가 아니라 글자 그대로 저장합니다. 파일을 열어 눈으로 확인할 수 있습니다.
- **JSONL(JSON Lines)** 은 한 줄에 JSON 하나를 쓰는 형식입니다. 한 줄이 문항 하나이므로 줄 수가 곧 문항 수이고, 파일이 커도 한 줄씩 읽을 수 있으며, 두 파일을 비교하기도 쉽습니다(07-6 의 비교 출력).
- **단원 × 난이도 표(`matrix`)** 를 함께 세어 `coverage_after.csv` 로 씁니다(04-4).

### 시작 전 점검: 대응표가 없을 때

```python
    unit_map = load_unit_map(a.unit_map)
    if unit_map and not unit_map.get("2022"):
        print(f"[경고] {a.unit_map} 에 code_2022_primary 열이 없습니다. 새 standard_unit_map.csv 로 덮어쓰세요. "
              "(지금은 모든 문항이 2015 코드로만 단원이 정해집니다)")
    if not unit_map:
        print(f"[알림] {a.unit_map} 를 읽지 못했습니다. 중·고등 문항의 unit_id 가 비게 됩니다.")
```

대응표가 없어도 멈추지는 않지만, **무엇이 잘못될지** 분명히 알려 줍니다. 3장의 조사 도구가 PyYAML 이 없을 때 조용히 건너뛰어 단원 23개가 사라졌던 경험(03-4)에서 배운 것입니다. 조용히 넘어가는 대신 경고를 출력하고, 그 결과가 무엇인지까지 문장으로 적습니다.

## 5. 문항 하나의 원본 보기: --inspect

정규화 결과가 이상한 문항을 만나면, 그 문항의 원본 상자가 어떻게 생겼는지 봐야 합니다.

```python
    if a.inspect:
        want = set(a.inspect)
        for data, origin in iter_label_files(a.root, None):
            nm = str(((data or {}).get("source_data_info") or {}).get("source_data_name") or "")
            if nm in want:
                print("=" * 70, "\n", nm, origin["zip"])
                for blk in data.get("learning_data_info", []) or []:
                    for b in blk.get("class_info_list", []) or []:
                        print(f"[{blk.get('class_name')}] bbox={bbox_of(b)}  {str(b.get('text_description'))[:160]!r}")
                want.discard(nm)
                if not want:
                    break
        if want:
            print("찾지 못함:", sorted(want))
        return
```

```powershell
python scripts\04_normalize_aihub.py --root $D --inspect S3_중등_1_020085
```

**핵심 설명**

- 상자마다 **종류, 위치(bbox), 글 앞 160자**를 한 줄로 보여 줍니다. 보기 순서가 꼬였다면 bbox 의 y 값을 보고 원인을 찾을 수 있습니다.
- **`!r`** 은 글자를 따옴표와 함께, 줄바꿈은 `\n` 으로 보여 줍니다. 눈에 안 보이는 공백이나 줄바꿈이 문제의 원인일 때가 많아서입니다.
- **찾는 문항을 모두 찾으면 바로 멈춥니다**(`break`). 1만 8천 개를 끝까지 읽지 않습니다.
- 여러 문항을 한 번에 줄 수 있고, 못 찾은 이름은 마지막에 알려 줍니다. 이름에 오타가 있으면 바로 압니다.

5장의 손 보정과 13장의 오류 신고 처리에서 이 옵션을 자주 씁니다.

## 직접 해 보기

1. 맛보기를 실행하고 결과 파일의 줄 수를 셉니다. 세 파일의 줄 수를 더하면 500 이 되어야 합니다(중복과 건너뛴 것 제외).

```powershell
python scripts\04_normalize_aihub.py --root $D --out data\try500 --limit 500 --school 중학교
Get-ChildItem data\try500\aihub_*.jsonl | ForEach-Object { "{0} {1}" -f $_.Name, (Get-Content $_ | Measure-Object -Line).Lines }
```

2. `aihub_C.jsonl` 의 첫 줄에서 `source_ref` 와 `source_meta.reasons` 를 확인하고, 그 문항을 `--inspect` 로 열어 왜 C 가 되었는지 원본에서 찾아봅니다.

```powershell
python -c "import json; r = json.loads(open(r'data\try500\aihub_C.jsonl', encoding='utf-8').readline()); print(r['source_ref'], r['source_meta']['reasons'])"
```
