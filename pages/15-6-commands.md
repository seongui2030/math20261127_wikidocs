이 책에서 쓰는 명령을 장 순서대로 모았습니다. **실행 위치**가 "저장소"인 명령은 앱 저장소 `D:\math20261127` 폴더(VS Code 터미널, PowerShell)에서 실행합니다. 꺾쇠 `〈 〉` 는 자기 값으로 바꿉니다. 아래 표에서 `$D` 는 AI Hub 데이터 폴더입니다.

```powershell
$D = "D:\AIHub_Data\download\30.수학_교과_문제_풀이과정_데이터\3.개방데이터\1.데이터"
```

## 1. 준비 (1·2장)

| 명령 | 실행 위치 | 하는 일 | 쪽 |
|---|---|---|---|
| `python --version`, `git --version`, `code --version` | PowerShell | 설치 확인 | 01-2 |
| `git config --global core.quotepath false` | PowerShell | 한글 파일 이름이 깨지지 않게 | 01-2 |
| `git clone https://github.com/〈아이디〉/math20261127.git` | `D:\` | 저장소 받기 | 01-4 |
| `python -m venv .venv` / `.\.venv\Scripts\Activate.ps1` | 저장소 | 가상환경 만들기·켜기 | 01-2 |
| `python -m pip install --upgrade pip` | 저장소(가상환경 켠 뒤) | pip 를 최신으로(옛 pip 는 한글 주석에서 cp949 오류) | 01-2 |
| `pip install -r requirements.txt` | 저장소 | 앱 패키지 설치 | 01-2 |
| `pip install pdfplumber pillow` | 저장소 | PDF·그림 도구 (5장·14장) | 01-2 |
| `pip install pypdf==6.16.2 pypdfium2` | 저장소 | EBSi PDF 이름 정리(pypdf, 책 숫자와 같은 판)·해설 화면 그리기(pypdfium2) | 14-1·14-4 |
| `python -c "import secrets; print(secrets.token_urlsafe(40))"` | 어디서나 | `APP_SECRET` 용 무작위 문자열 | 01-3 |
| 비밀 키 검사(명령은 표 아래) | 저장소 | 올리기 전 비밀 키 검사 (아무것도 안 나와야 함) | 01-3 |
| `git check-ignore -v 〈파일〉` | 저장소 | 그 파일이 왜 GitHub 에 안 올라가는지 | 01-4 |

비밀 키 검사 명령(`|` 가 들어 있어 표 밖에 둡니다):

```powershell
git grep -n -E "sb_secret_[A-Za-z0-9_-]{30,}|eyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}|hf_[A-Za-z0-9]{30,}"
```

## 2. AI Hub 데이터 받기와 조사 (3장)

| 명령 | 실행 위치 | 하는 일 | 쪽 |
|---|---|---|---|
| `./aihubshell -help` | Git Bash (`/d/AIHub_Data`) | aihubshell 사용법 | 03-1 |
| `./aihubshell -mode l \| grep "수학 교과"` | Git Bash | 데이터셋 키 찾기 | 03-1 |
| `./aihubshell -mode l 71859` | Git Bash | 파일 목록과 파일키 | 03-1 |
| `export AIHUB_APIKEY='〈API 키〉'` | Git Bash | API 키 넣기 (그 창에서만) | 03-1 |
| `../aihubshell -mode d -datasetkey 71859 [-filekey 〈파일키,…〉]` | Git Bash (`/d/AIHub_Data/download`) | 내려받기·풀기·조각 합치기 | 03-1 |
| `cmd /c copy /b "〈이름〉.zip.part0"+"〈이름〉.zip.part1" "〈이름〉.zip"` | PowerShell | 합쳐지지 않은 조각 이어 붙이기 | 03-1 |
| `Expand-Archive 〈zip〉 -DestinationPath D:\AIHub_Data\unzipped\〈폴더〉` | PowerShell | 눈으로 볼 zip 하나만 풀기 | 03-1 |
| `python scripts\peek_aihub_zip.py --root "D:\AIHub_Data\labels_zip" --pattern "VL_05*객관식" --schema` | 저장소 | zip 안 JSON 구조만 보기 | 03-3 |
| `python scripts\peek_aihub_zip.py --root … --pattern … --extract 2` | 저장소 | 샘플 JSON 2개 꺼내기 | 03-3 |
| `python scripts\survey_aihub_labels_v3.py --root "D:\AIHub_Data\labels_zip"` | 저장소 | 라벨 전수 조사 → `reports_aihub\` | 03-4 |

## 3. 정규화·보정·그림 문항 (4·5장)

| 명령 | 실행 위치 | 하는 일 | 쪽 |
|---|---|---|---|
| `python scripts\04_normalize_aihub.py --root $D --out data\try500 --limit 500 --school 중학교` | 저장소 | 맛보기 정규화 | 04-1 |
| `python scripts\04_normalize_aihub.py --root $D` | 저장소 | 전체 정규화 → `data\aihub_normalized\aihub_A/B/C.jsonl` | 04-1 |
| `python scripts\04_normalize_aihub.py --root $D --inspect 〈문항 이름〉` | 저장소 | 문항 하나의 원본 상자 보기 | 04-1 |
| `python scripts\04_normalize_aihub.py --root $D --out data\try500 --limit 2000 --school 중학교 --dump-tables 20` | 저장소 | 표 변환 결과 확인 | 04-2 |
| `python scripts\21_aihub_fix.py` | 저장소 | A 보정 → `aihub_A_fixed.jsonl` | 05-1 |
| `python scripts\21_aihub_fix.py --list sub` | 저장소 | R1 이 고친 지문 목록 | 05-1 |
| `python tools\review\aihub_ov_all.py` | 저장소 | 손 보정 파일을 묶음 1차부터 다시 만들기 | 05-2 |
| `python scripts\22_aihub_b_figures.py` | 저장소 | B 그림 문항 고르기·그림 자르기 (기본 8개 단원) | 05-3 |
| `python scripts\22_aihub_b_figures.py --units M17,M22` / `--units all` | 저장소 | 단원 바꾸기 / 제한 없음 | 05-3 |
| `python scripts\22_aihub_b_figures.py --no-figures` | 저장소 | 그림은 다시 자르지 않고 보정만 | 05-3 |
| `python scripts\sim_session.py --file data\aihub_normalized\aihub_A_fixed.jsonl --unit U12 --level low --acc 0.7 0.5 0.3` | 저장소 | 가상 학생 세션 | 05-4 |

## 4. 단원 체계와 초등 추가 (6·7장)

| 명령 | 실행 위치 | 하는 일 | 쪽 |
|---|---|---|---|
| `python scripts\gen_seed_units.py` | 저장소 | `db\002_seed_units.sql` 다시 만들기 | 06-3 |
| `python scripts\23_elementary_units.py --count` | 저장소 | 초등 단원·대응표 만들기 + 문항 수 | 07-2 |
| `python scripts\04_normalize_aihub.py --root $D --school 초등학교 --out data\aihub_elementary` | 저장소 | 초등만 정규화 | 07-3 |
| `python scripts\21_aihub_fix.py --strict --src data\aihub_elementary\aihub_A.jsonl --out data\aihub_elementary\elementary_A_fixed.jsonl --ov data\aihub_elementary\review\elementary_overrides.jsonl` | 저장소 | 초등 A 엄격 점검·보정 | 07-3 |
| `python scripts\22_aihub_b_figures.py --strict --units all --src data\aihub_elementary\aihub_B.jsonl --out data\aihub_elementary\elementary_B_sel.jsonl --ov data\aihub_elementary\review\elementary_b_overrides.jsonl` | 저장소 | 초등 그림 문항 | 07-5 |

## 5. 앱 실행과 테스트 (8~11장)

| 명령 | 실행 위치 | 하는 일 | 쪽 |
|---|---|---|---|
| `python -m app.main` | 저장소 | 로그인 없이 화면만 시험 (내 PC 의 문항 파일) | 11-1 |
| `python -m app.server` | 저장소 (Supabase 변수 넣은 창) | 구글 로그인까지 시험 | 11-2 |
| `python -m unittest discover -s tests` | 저장소 | 자체 테스트 전체 | 11-3 |
| `python -m unittest tests.test_engine -v` | 저장소 | 테스트 파일 하나만 | 11-3 |
| `$env:LOCAL_QUESTIONS = "〈파일1〉,〈파일2〉"` | PowerShell | 화면 시험에 쓸 문항 파일 바꾸기 | 02-3 |

## 6. production 환경 (12장)

| 명령 | 실행 위치 | 하는 일 | 쪽 |
|---|---|---|---|
| `$env:SUPABASE_URL = "https://〈프로젝트〉.supabase.co"` / `$env:SUPABASE_SERVICE_KEY = "〈secret 키〉"` | 운영용 PowerShell 창 | 운영 키 넣기 (그 창에서만) | 12-2 |
| `python scripts\08_import_roster.py --students 〈학생.csv〉 --teachers 〈교사.csv〉 --dry-run` | 저장소 (운영용 창) | 명단 형식 검사 | 10-3 |
| `python scripts\08_import_roster.py --students 〈학생.csv〉 --teachers 〈교사.csv〉` | 저장소 (운영용 창) | 허용 명단 올리기 | 10-3 |
| `python scripts\06_load_supabase.py --file 〈파일〉 --dry-run` | 저장소 | 적재 형식 검사 (네트워크 안 씀) | 12-2 |
| `python scripts\06_load_supabase.py --file 〈파일〉` | 저장소 (운영용 창) | 새 문항만 추가 | 12-2 |
| `python scripts\06_load_supabase.py --file 〈파일〉 --refresh --with-solution` | 저장소 (운영용 창) | 고친 내용·해설 갱신 (검수 상태 유지) | 12-2 |
| `python scripts\07_retire_missing.py --file 〈A 파일〉,〈B 파일〉` | 저장소 (운영용 창) | 퇴역 미리보기 (**A·B 함께**) | 12-2, 15-5 |
| `python scripts\07_retire_missing.py --file 〈A 파일〉,〈B 파일〉 --apply` | 저장소 (운영용 창) | 퇴역 반영 | 12-2 |
| `python scripts\19_check_storage.py --grade 1 --bucket figures` | 저장소 (운영용 창) | Storage 에 그림이 다 올라갔는지 | 12-3 |
| `python scripts\20_coverage_all.py` | 저장소 | 출처를 합친 단원별 문항 수 표 | 04-4 |
| `git remote add space https://huggingface.co/spaces/〈아이디〉/〈space이름〉` | 저장소 | Space 원격 연결 | 12-4 |
| `git push origin main` | 저장소 | GitHub 에 올리기 (앱은 안 바뀜) | 12-5 |
| `powershell -ExecutionPolicy Bypass -File scripts\deploy_hf.ps1` | 저장소 (커밋한 뒤) | Space 에 배포 (그림 파일 없이) | 12-5 |

## 7. EBSi 확장 (14장)

| 명령 | 실행 위치 | 하는 일 | 쪽 |
|---|---|---|---|
| `python scripts\rename_ebsi_pdfs.py --src D:\ebsi_raw --out D:\ebsi_named --dry-run` | 저장소 | PDF 이름 정리 미리보기 (`--dry-run` 빼면 실제 복사) | 14-1 |
| `python scripts\10_ebsi_chunk.py --dir data\ebsi\h1 --out data\ebsi\chunks` | 저장소 | 2단 PDF 를 문항으로 나누기 | 14-2 |
| `python scripts\11_ebsi_eqmap.py --chunks data\ebsi\chunks` | 저장소 | 수식 글꼴 변환표 점검 | 14-3 |
| `python scripts\12_ebsi_latex.py --dir data\ebsi\h1 --out data\ebsi\latex` | 저장소 | 수식 LaTeX 복원 | 14-3 |
| `python scripts\13_ebsi_solution.py --dir data\ebsi\h1 --out data\ebsi\solutions` | 저장소 | 정답표·해설 대조 | 14-4 |
| `python scripts\14_ebsi_review.py status` (`show`·`ok`·`fix`) | 저장소 | 해설 검토 진행 | 14-4 |
| `python scripts\15_ebsi_figures.py --dir data\ebsi\h1` | 저장소 | 문제 그림 자르기 | 14-5 |
| `python scripts\18_ebsi_solution_figures.py --dir data\ebsi\h1` | 저장소 | 해설 그림 자르기 | 14-5 |
| `python scripts\16_ebsi_units.py status` (`show`·`tag`·`build`) | 저장소 | 단원·난이도 태깅 | 14-6 |
| `python scripts\17_ebsi_build_load.py --no-embed` | 저장소 | 적재 파일 만들기 (임베딩 없이) | 14-6 |

## 8. 체험 모드·실습 압축파일 (「수학 비서 2권」)

| 명령 | 실행 위치 | 하는 일 |
|---|---|---|
| `python scripts\make_demo_school.py` | 저장소 | 예시 문항 + 가상 학교 만들기 (`practice_data\`) |
| `powershell -ExecutionPolicy Bypass -File scripts\demo.ps1` | 저장소 | 체험 모드 (운영 키가 있는 창에서는 거부) |
| `python scripts\make_practice_zip.py` | 저장소 | 연수용 압축파일 `dist\math-ai-tutor-2022.zip` |

## 9. 환경변수 다루기 (01-5)

| 명령 | 하는 일 |
|---|---|
| `Get-ChildItem Env:SUPABASE*` | 이 창의 Supabase 변수 확인 (값이 보이므로 화면 공유 중 금지) |
| `Remove-Item Env:SUPABASE_URL, Env:SUPABASE_SERVICE_KEY, Env:SUPABASE_PUBLISHABLE_KEY` | 이 창에서 운영 변수 지우기 |
| `git status --short` | 바뀐 파일 보기 (`data\`, `*.csv`, `.env` 가 보이면 멈춤) |
