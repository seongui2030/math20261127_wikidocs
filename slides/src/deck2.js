// 수학 비서 2권 교사 연수 슬라이드
const { applyTheme } = require(process.env.PPTX_SKILL + "/scripts/apply_theme.js");
const K = require("./common");
const { B2 } = K;
const A = (f) => B2 + "/" + f;

(async () => {
  const { pres, C } = K.makeDeck("수학 비서 2권");
  let sec = "";
  const add = (master) => pres.addSlide({ masterName: master, sectionTitle: sec });
  const section = (t) => { sec = t; pres.addSection({ title: t }); };
  let s;

  // ---------------- 여는 말
  section("여는 말");
  s = add("TITLE");
  s.addText("수학 비서 2권", { placeholder: "title" });
  s.addText([
    { text: "압축파일로 따라 하는 교사 연수", options: { bold: true, breakLine: true } },
    { text: "가상 학교로 체험하고, 멘토·멘티 협동학습과 통계까지", options: { breakLine: true, fontSize: 19 } },
    { text: "교사 연수 · 코드를 몰라도 되는 3시간 과정", options: { fontSize: 16 } },
  ], { placeholder: "body" });
  K.shot(s, C, A("cover-v2.png"), 8.7, 0.5, 4.1, 6.5, { alt: "수학 비서 2권 표지" });
  s.addNotes("2권은 완성된 앱을 압축파일로 받아 따라 하는 책입니다. 1권(개발 기록)을 읽지 않아도 됩니다. 오늘은 10-1 의 3시간 과정을 따릅니다.");

  s = add("CONTENT");
  s.addText("오늘의 지도", { placeholder: "title" });
  K.flow(s, C, ["준비\n01장", "체험\n02장", "멘토·멘티\n03장", "담임\n04장", "통계\n05장"], 0.6, 1.6, 12.1, 1.3, { size: 18, bold: true, highlight: [1, 2] });
  K.flow(s, C, ["예시 데이터\n06장", "실제 데이터\n07장", "배포\n08장", "운영\n09장", "부록\n10장"], 0.6, 3.4, 12.1, 1.3, { size: 18, bold: true });
  K.text(s, C, "윗줄(01~05장)은 코드를 몰라도 됩니다. 명령은 demo.ps1 하나뿐입니다.", 0.6, 5.2, 12, 0.5, { fontSize: 18 });
  K.text(s, C, "아랫줄(06~10장)은 6시간 과정의 오후, 또는 연수 뒤 우리 학교에 올릴 때 봅니다.", 0.6, 5.75, 12, 0.5, { fontSize: 18, color: C.accent4 });
  K.critter(s, "cat", 11.5, 5.2, 1.2);
  s.addNotes("01-1 흐름도. 오늘은 [준비]·[체험] 중심입니다. 3시간 과정은 2~5장까지 다룹니다.");

  s = add("CONTENT");
  s.addText("3시간 연수 진행 (10-1)", { placeholder: "title" });
  const rows = [
    ["0:00–0:15", "여는 말", "01-1"],
    ["0:15–0:35", "압축 풀기, 테스트 확인 (Ran 491 tests … OK)", "01-2, 01-3"],
    ["0:35–1:00", "체험 모드, 학생으로 풀어 보기", "02-1, 02-2"],
    ["1:00–1:35", "멘토·멘티 협동학습", "03-1~03-4"],
    ["1:35–1:45", "쉬는 시간", ""],
    ["1:45–2:10", "담임 화면", "04-1~04-3"],
    ["2:10–2:45", "관리자 통계 (평균으로의 회귀는 꼭)", "05-1~05-3"],
    ["2:45–3:00", "협동학습 수업 계획 나누기, 설문", "03-5, 05-5"],
  ];
  const hdr = (t) => ({ text: t, options: { bold: true, fill: { color: K.HEX.sand }, color: K.HEX.ink } });
  s.addTable([[hdr("시간"), hdr("내용"), hdr("쪽")]].concat(rows.map((r) => r.map((t) => ({ text: t })))), {
    x: 0.6, y: 1.45, w: 8.6, colW: [1.7, 5.3, 1.6], fontSize: 15, color: K.HEX.ink, fontFace: "Malgun Gothic",
    border: { type: "solid", pt: 0.75, color: K.HEX.pen }, rowH: 0.5, valign: "middle", margin: 0.08,
  });
  K.card(s, C, 9.7, 1.45, 3.0, 4.5);
  K.text(s, C, "6시간 과정", 9.95, 1.65, 2.6, 0.45, { fontSize: 18, bold: true, color: C.accent1 });
  K.bullets(s, C, ["오전은 3시간 과정과 같음", "오후: 내 저장소, 예시 데이터, Supabase·로그인, 적재·배포", "점심 포함 7시간"], 9.95, 2.2, 2.6, 3.5, 15);
  s.addNotes("10-1. 참가자마다 자기 PC 에서 체험 모드를 띄우므로 기록이 섞이지 않습니다. 화면 날짜와 '오늘 푼 문제'는 연수 날짜에 따라 책과 다르다고 미리 알려 주세요.");

  s = add("CONTENT");
  s.addText("01 압축파일로 시작하기", { placeholder: "title" });
  K.code(s, C, "python -m unittest discover -s tests\n\nRan 491 tests in 11.542s\nOK", 0.6, 1.5, 6.4, 2.2, 18);
  K.bullets(s, C, [
    "압축을 풀고 안쪽 폴더를 VS Code 로 열기 (01-2)",
    "가상환경 만들고 requirements 설치 (01-3)",
    "테스트 491개 OK 가 나오면 준비 끝",
    "옛 pip 는 한글 주석 때문에 설치 오류: pip 를 먼저 올림",
  ], 0.6, 4.1, 6.4, 2.6, 17);
  K.stat(s, C, 7.8, 1.6, 4.6, "491", "자체 테스트 (2권 실습 압축파일)", { size: 72, hlw: 2.4 });
  K.stat(s, C, 7.8, 4.0, 4.6, "1개", "체험에 필요한 명령: demo.ps1", { size: 60, hlw: 1.8 });
  s.addNotes("01-3. 테스트가 Ran 152 … FAILED 처럼 끝나면 pip 를 올리고 requirements 설치를 다시 합니다.");

  s = add("CONTENT");
  s.addText("01 설정은 어디에: 체험과 운영을 섞지 않기", { placeholder: "title" });
  K.card(s, C, 0.6, 1.5, 5.8, 2.9);
  K.text(s, C, "체험 (내 PC)", 0.9, 1.7, 5.2, 0.5, { fontSize: 20, bold: true, color: C.accent1 });
  K.bullets(s, C, ["DEMO=on, 기록은 메모리에만", "끄면 사라지고 다시 켜면 처음 상태", "Supabase 키가 없어야 켜짐"], 0.9, 2.35, 5.2, 2.6, 17);
  K.card(s, C, 6.9, 1.5, 5.8, 2.9);
  K.text(s, C, "운영 (학교 서버)", 7.2, 1.7, 5.2, 0.5, { fontSize: 20, bold: true, color: C.accent1 });
  K.bullets(s, C, ["Space Variables·Secrets 에 설정", "Supabase 에 기록이 남음", "설정이 빠지면 [중단] 으로 멈춤"], 7.2, 2.35, 5.2, 2.6, 17);
  K.code(s, C, "[중단] 운영 설정(SUPABASE_URL, …)이 있는 서버에서는\n체험 모드(DEMO=on)를 켤 수 없습니다.", 0.6, 4.8, 12.1, 1.1, 15);
  s.addNotes("01-5, 02-5. 운영 키가 있는 창에서 체험 모드를 켜면 일부러 멈춥니다. 체험용이라면 Supabase 변수가 없는 PowerShell 창에서 실행하세요.");

  // ---------------- 체험
  section("체험");
  s = add("SECTION");
  s.addText("체험: 가상 학교에 들어가 보기", { placeholder: "title" });
  s.addText("학생 75명 · 담임 3명 · 관리자 1명, 석 달 기록이 쌓인 학교", { placeholder: "body" });
  K.critter(s, "hamster", 10.0, 2.3, 2.8);
  s.addNotes("02장. 명령 하나로 가상 학교가 뜹니다.");

  s = add("CONTENT");
  s.addText("02 체험 모드 켜기", { placeholder: "title" });
  K.code(s, C, "powershell -ExecutionPolicy Bypass -File scripts\\demo.ps1\n\n체험 모드: http://localhost:7860  (끝내려면 Ctrl+C)", 0.6, 1.5, 7.2, 1.9, 15);
  K.stat(s, C, 0.6, 3.8, 2.3, "75명", "학생 (반마다 25명)", { size: 44, hlw: 1.7 });
  K.stat(s, C, 3.1, 3.8, 2.3, "3+1", "담임 3명, 관리자 1명", { size: 44, hlw: 1.2 });
  K.stat(s, C, 5.6, 3.8, 2.3, "13,500", "9~11월 풀이 기록 (약, 행)", { size: 44, hlw: 2.2 });
  K.text(s, C, "로그인 화면에서 학생·담임·관리자를 골라 들어갑니다. 구글 계정이 없어도 됩니다.", 0.6, 5.6, 7.2, 0.8, { fontSize: 16 });
  K.shot(s, C, A("02-login.png"), 8.3, 1.4, 4.4, 4.9, { caption: "체험 모드 로그인" });
  s.addNotes("02-1. 7860 을 다른 프로그램이 쓰면 -Port 7861. 가상 학교: 1·2반 멘토 연결 켜짐, 3반 꺼짐, 멘토링 385회.");

  s = add("CONTENT");
  s.addText("02 학생 화면: 영역 → 단원 → 문제", { placeholder: "title" });
  K.shot(s, C, A("02-s-area.png"), 0.6, 1.4, 3.0, 5.1, { caption: "영역 카드" });
  K.shot(s, C, A("02-s-q1.png"), 3.9, 1.4, 3.0, 5.1, { caption: "문제와 수식 입력판" });
  K.bullets(s, C, [
    "모두 같은 학생(1학년 1반 1번)으로 같은 단원을 풀어 봄",
    "맞히면 난이도 ↑, 두 번 연속 틀리면 ↓ (학습 사다리)",
    "틀린 문제는 두 문제 뒤 재도전",
    "주관식은 수식 입력판으로, 값으로 채점",
  ], 7.4, 1.6, 5.3, 4.5, 17);
  s.addNotes("02-2. 연수에서는 모두 같은 계정으로 들어가 같은 화면을 보며 진행합니다.");

  s = add("CONTENT");
  s.addText("03 태권도 띠: 하 · 중 · 상과 맞물린 목표", { placeholder: "title" });
  s.addTable([
    [hdr("오늘의 띠"), hdr("조건 (그날의 새 문제)")],
    [{ text: "노란띠" }, { text: "하루 목표 3문제 달성" }],
    [{ text: "파란띠" }, { text: "목표 + '중' 2개 이상 맞힘" }],
    [{ text: "검은띠" }, { text: "목표 + '상' 2개 이상 맞힘" }],
  ], { x: 0.6, y: 1.5, w: 6.6, colW: [1.6, 5.0], fontSize: 16, color: K.HEX.ink, fontFace: "Malgun Gothic",
    border: { type: "solid", pt: 0.75, color: K.HEX.pen }, rowH: 0.55, valign: "middle", margin: 0.08 });
  K.bullets(s, C, [
    "단원 띠: 그 단원의 누적 기록 (5개 이상, 70% 이상)",
    "'다음 단계' 칸이 무엇을 더 하면 되는지 알려 줌",
    "검은띠 = 그 단원 멘토 자격, 단 = 가르친 횟수",
  ], 0.6, 4.0, 6.6, 2.5, 17);
  K.shot(s, C, A("02-s-me.png"), 7.7, 1.4, 5.0, 5.2, { caption: "내 기록: 달력과 단원 띠" });
  s.addNotes("03-2. 반복 오답이 남은 단원은 숫자 기준을 넘어도 검은띠가 되지 않습니다. 기준은 app/belts.py 한 곳에서 바꿉니다.");

  s = add("CONTENT");
  s.addText("03 가르치며 배우기: 배웠어요와 반별 스위치", { placeholder: "title" });
  K.shot(s, C, A("03-mentor-learned.png"), 0.6, 1.4, 2.7, 5.1, { caption: "멘티: 이 친구에게 배웠어요" });
  K.shot(s, C, A("03-teacher-mentors.png"), 3.7, 1.4, 5.4, 3.0, { caption: "담임: 단원별 멘토와 도움이 필요한 학생" });
  K.bullets(s, C, [
    "검은띠 학생이 멘토 신청",
    "반복 오답 때 멘토 안내",
    "배웠어요 → 멘토의 단 ↑",
    "담임이 반마다 켜고 끔",
  ], 9.5, 1.6, 3.2, 4.6, 16);
  K.text(s, C, "1·2반 켜짐, 3반 꺼짐 → 05장에서 비교", 3.7, 5.2, 5.4, 0.8, { fontSize: 16, italic: true, color: C.accent1 });
  s.addNotes("03-3, 03-4. 꺼진 반 학생 화면에는 멘토 안내가 나오지 않습니다. 03-5 는 교실에서의 운영 요령.");

  s = add("CONTENT");
  s.addText("04 담임 화면: 아침 5분 점검", { placeholder: "title" });
  K.shot(s, C, A("04-t-class-top.png"), 0.6, 1.4, 8.0, 3.5, { caption: "반 현황: 숫자 카드 다섯 개" });
  K.shot(s, C, A("04-s-stuck.png"), 9.6, 1.4, 3.1, 5.2, { caption: "학생: 반복 오답 목록" });
  K.flow(s, C, ["미접속 학생", "반복 오답", "학생 상세", "상담 메모"], 0.6, 5.5, 8.0, 0.9, { size: 15 });
  s.addNotes("04-1~04-3. 반복 오답의 정의(04-2), 화면마다 반복 오답 수가 다른 이유도 함께 설명합니다.");

  s = add("CONTENT");
  s.addText("05 관리자 통계: 네 지표", { placeholder: "title" });
  const ind = [["참여율", "그 달에 한 문제라도 푼 학생 비율"], ["정답률", "맞힌 제출 ÷ 모든 제출 (재도전 포함)"], ["목표 달성률", "하루 목표(새 문제 3개)를 채운 날의 비율"], ["멘토링 횟수", "배웠어요를 누른 횟수 (배운 학생의 반)"]];
  ind.forEach((t, i) => {
    const y = 1.5 + i * 1.25;
    K.card(s, C, 0.6, y, 5.6, 1.05);
    K.numBadge(s, C, i + 1, 0.85, y + 0.27);
    K.text(s, C, t[0], 1.55, y + 0.15, 4.4, 0.45, { fontSize: 19, bold: true });
    K.text(s, C, t[1], 1.55, y + 0.58, 4.4, 0.4, { fontSize: 14, color: C.accent4 });
  });
  K.shot(s, C, A("05-a-stats-top.png"), 6.8, 1.4, 5.9, 5.2, { caption: "관리자: 통계" });
  s.addNotes("05-1. 학년 합계는 단순 평균이 아니라 학생 수·푼 문제 수로 가중합니다. 진행 중인 달과 학기 첫 달 계산에 주의.");

  s = add("CONTENT");
  s.addText("05 평균으로의 회귀: 도움 없이도 오른다", { placeholder: "title" });
  s.addChart(pres.ChartType.bar, [
    { name: "도움 받은 학생 (1·2반)", labels: ["단순 전후 비교", "앱의 방법 (그날 제외)"], values: [12.3, 6.8] },
    { name: "비교 집단 (3반)", labels: ["단순 전후 비교", "앱의 방법 (그날 제외)"], values: [3.0, -1.1] },
  ], {
    x: 0.6, y: 1.4, w: 7.0, h: 5.1, barDir: "col", barGrouping: "clustered", chartColors: [K.HEX.pen, K.HEX.brown],
    showValue: true, dataLabelPosition: "outEnd", dataLabelFontSize: 14, dataLabelColor: K.HEX.ink, dataLabelFontFace: "+mn-lt", dataLabelFormatCode: "+0.0;-0.0",
    catAxisLabelFontSize: 14, catAxisLabelColor: K.HEX.ink, catAxisLabelFontFace: "+mn-lt",
    valAxisHidden: true, valAxisMinVal: -3, valAxisMaxVal: 15, valGridLine: { style: "none" }, catGridLine: { style: "none" },
    showLegend: true, legendPos: "b", legendFontSize: 14, legendColor: K.HEX.ink, legendFontFace: "+mn-lt",
    showTitle: true, title: "정답률 변화 (%p)", titleFontSize: 14, titleColor: K.HEX.ink, titleFontFace: "+mn-lt",
  });
  K.card(s, C, 8.1, 1.5, 4.6, 4.9);
  K.text(s, C, "왜 '그날'을 빼나", 8.4, 1.7, 4.0, 0.5, { fontSize: 19, bold: true, color: C.accent1 });
  K.bullets(s, C, [
    "도움은 많이 틀린 날에 받음",
    "그날은 원래 낮은 날",
    "비교 집단도 +3.0%p 오름",
    "단순 비교는 효과를 부풀림",
    "그날을 빼면 +6.8 vs -1.1",
  ], 8.4, 2.35, 4.1, 3.9, 16);
  s.addNotes("05-3. 단순 전후 비교 차이 +9.3%p, 앱의 방법 차이 +7.9%p. 연수에서 꼭 다루는 부분입니다(10-1).");

  s = add("CONTENT");
  s.addText("05 차이가 우연인가: 순열 검정과 효과 크기", { placeholder: "title" });
  K.stat(s, C, 0.6, 1.6, 3.8, "+7.9%p", "도움 받은 학생 89명 vs 비교 86명", { size: 60, hlw: 3.2 });
  K.stat(s, C, 4.7, 1.6, 3.6, "p = 0.032", "섞어 나눠도 이 차이가 날 가능성", { size: 48, hlw: 3.0 });
  K.stat(s, C, 8.7, 1.6, 3.8, "d = 0.33", "효과 크기: 작은~중간", { size: 48, hlw: 2.7 });
  K.card(s, C, 0.6, 4.2, 12.1, 2.1);
  K.bullets(s, C, [
    "무작위로 나누지 않았으므로 멘토링 때문이라고 단정할 수는 없음 (반 분위기, 담임, 진도)",
    "05-4: 같은 값을 손으로, 파이썬으로, 엑셀로 직접 계산",
    "설정에 따라 결과가 달라짐: 기준을 바꿔 다시 보는 것까지가 분석 (05-3 표)",
  ], 0.9, 4.45, 11.6, 1.8, 16);
  s.addNotes("05-3, 05-4. 연수에서는 05-4 계산을 진행자가 시연합니다. 05-5 는 비교 설계.");

  // ---------------- 데이터
  section("데이터");
  s = add("SECTION");
  s.addText("데이터: 예시로 연습하고 실제로 바꾸기", { placeholder: "title" });
  s.addText("예시 데이터 160문항 → 같은 명령으로 AI Hub 실제 데이터", { placeholder: "body" });
  K.critter(s, "cat", 10.0, 2.0, 2.7);
  s.addNotes("06~07장. 6시간 과정의 오후 또는 연수 뒤.");

  s = add("CONTENT");
  s.addText("06 예시 데이터: 일부러 심어 둔 결함 잡기", { placeholder: "title" });
  s.addChart(pres.ChartType.bar, [{ name: "문항 수", labels: ["A 바로 사용", "B 그림 필요", "C 깨짐"], values: [114, 20, 26] }], {
    x: 0.6, y: 1.4, w: 5.6, h: 3.4, barDir: "bar", chartColors: [K.HEX.pen], valAxisMaxVal: 140,
    showValue: true, dataLabelPosition: "outEnd", dataLabelFontSize: 14, dataLabelColor: K.HEX.ink, dataLabelFontFace: "+mn-lt",
    catAxisLabelFontSize: 14, catAxisLabelColor: K.HEX.ink, catAxisLabelFontFace: "+mn-lt", catAxisOrientation: "maxMin",
    valAxisHidden: true, valGridLine: { style: "none" }, catGridLine: { style: "none" }, showLegend: false,
    showTitle: true, title: "04 정규화 결과 (160문항, 단원 8개)", titleFontSize: 14, titleColor: K.HEX.ink, titleFontFace: "+mn-lt",
  });
  K.bullets(s, C, [
    "21 보정: R2 12 · R1 6 · R6 6",
    "22 그림 문항: 남김 16 · 뺌 4",
    "결함 9가지를 어느 단계가 잡는지 확인",
  ], 0.6, 5.0, 5.6, 1.6, 16);
  K.shot(s, C, A("06-raw-m04.png"), 6.7, 1.5, 6.0, 2.6, { caption: "원천 그림: 아래쪽 정답이 보이지 않게 상자만 자름" });
  K.text(s, C, "정답은 사람이 적지 않고 생성기가 계산합니다. 그래서 고친 결과가 맞는지 기계로 확인할 수 있습니다.", 6.7, 4.8, 6.0, 1.2, { fontSize: 16 });
  s.addNotes("06-1~06-4. 6시간 과정에서는 04 → 21 결과 수를 모두 같이 확인합니다.");

  s = add("CONTENT");
  s.addText("06 시뮬레이션: 이 규모에서 효과를 찾을 수 있나", { placeholder: "title" });
  K.stat(s, C, 0.6, 1.7, 5.6, "10번 중 4번", "효과를 넣은 가상 학교에서 찾아낸 횟수", { size: 54, hlw: 4.6 });
  K.stat(s, C, 6.6, 1.7, 6.1, "20번 중 1~2번", "효과가 없는데 '우연으로 보기 어렵다'", { size: 54, hlw: 5.4 });
  K.card(s, C, 0.6, 4.1, 12.1, 2.2);
  K.bullets(s, C, [
    "학생 75명, 3개월, 효과 +0.5 규모에서는 찾을 때보다 놓칠 때가 더 많음",
    "기본 가상 학교(p = 0.032)는 운이 좋은 쪽",
    "p < 0.05 는 효과가 없을 때 20번에 1번쯤 잘못 찾는다는 뜻",
  ], 0.9, 4.35, 11.6, 1.9, 17);
  s.addNotes("06-5. 결과가 '효과 없음'으로 나와도 효과가 없다는 뜻은 아닙니다. 연구 설계는 10-7.");

  s = add("CONTENT");
  s.addText("07 실제 데이터: 같은 명령, 다른 폴더", { placeholder: "title" });
  K.flow(s, C, ["AI Hub 이용 신청", "승인 (며칠)", "aihubshell 로 내려받기", "필요한 zip 만 풀기", "06장과 같은 명령"], 0.6, 1.6, 12.1, 1.3, { size: 16, highlight: [4] });
  K.card(s, C, 0.6, 3.4, 5.8, 2.9);
  K.text(s, C, "지킬 것", 0.9, 3.6, 5.2, 0.5, { fontSize: 19, bold: true, color: C.accent1 });
  K.bullets(s, C, ["원본은 재배포 금지", "압축파일·저장소에 원본을 넣지 않음", "문항은 우리 학교 서버에만"], 0.9, 4.2, 5.2, 2.0, 16);
  K.card(s, C, 6.9, 3.4, 5.8, 2.9);
  K.text(s, C, "연수 뒤 할 일", 7.2, 3.6, 5.2, 0.5, { fontSize: 19, bold: true, color: C.accent1 });
  K.bullets(s, C, ["승인에 며칠 걸리므로 미리 신청", "07-3: 우리 학교 단원에 맞추기", "1권 03~07장: 실제 규모의 기록"], 7.2, 4.2, 5.2, 2.0, 16);
  s.addNotes("07-1~07-3. 실제 데이터 규모와 보정 기록은 1권 03~07장에 있습니다.");

  // ---------------- 배포·운영
  section("배포·운영");
  s = add("SECTION");
  s.addText("배포와 운영: 우리 학교 서버로", { placeholder: "title" });
  s.addText("Supabase · 구글 로그인 · 문항 적재 · Hugging Face Space, 그리고 학기 중 운영", { placeholder: "body" });
  K.critter(s, "bear", 10.0, 3.0, 2.9);
  s.addNotes("08~09장.");

  s = add("CONTENT");
  s.addText("08 준비: 표와 권한, 명단, 로그인", { placeholder: "title" });
  K.flow(s, C, ["Supabase", "SQL 001~011", "명단 CSV", "구글 로그인"], 0.6, 1.5, 7.4, 1.2, { size: 15 });
  K.bullets(s, C, [
    "SQL 파일 11개로 표와 권한(RLS)을 만듦",
    "교사가 올린 명단에 있는 계정만 들어옴",
    "Supabase 주소와 우리 앱 주소(BASE_URL)를 헷갈리지 않기",
    "내 PC 에서 먼저 로그인 시험 (08-4)",
  ], 0.6, 3.1, 7.4, 3.4, 17);
  K.shot(s, C, A("08-login.png"), 8.4, 1.4, 2.1, 4.9, { caption: "로그인" });
  K.shot(s, C, A("08-login-denied.png"), 10.6, 1.4, 2.1, 4.9, { caption: "명단에 없으면" });
  s.addNotes("08-1~08-4. 연수에서는 08-3 표의 ① Supabase 주소와 ② 우리 앱 주소를 칠판에 나란히 적습니다.");

  s = add("CONTENT");
  s.addText("08 적재와 배포", { placeholder: "title" });
  K.flow(s, C, ["그림 먼저\nStorage", "06 적재\nA·B 따로", "보일 문항\n정하기", "deploy_hf.ps1", "/healthz\n학생 계정"], 0.6, 1.5, 9.0, 1.4, { size: 14, highlight: [4] });
  K.card(s, C, 0.6, 3.4, 9.0, 3.0);
  K.text(s, C, "Space 에 넣을 것", 0.9, 3.6, 8.4, 0.5, { fontSize: 19, bold: true, color: C.accent1 });
  K.bullets(s, C, [
    "Variables: 공개해도 되는 설정",
    "Secrets: Supabase 키 등 비밀 값 (코드·저장소에 넣지 않음)",
    "오류는 Space Logs 에서 첫 줄부터 읽기",
  ], 0.9, 4.2, 8.4, 2.1, 16);
  K.shot(s, C, A("08-local-cards.png"), 10.0, 1.4, 2.7, 5.1, { caption: "적재 뒤 내 PC 에서 확인" });
  s.addNotes("08-5, 08-6. 6시간 과정에서는 06 --dry-run 까지만 같이 하고 Space 배포는 시연 후 과제로 둡니다.");

  s = add("CONTENT");
  s.addText("09 오류 신고: 학생이 찾고 교사가 판정", { placeholder: "title" });
  K.shot(s, C, A("09-1-student-report.png"), 0.6, 1.4, 4.2, 4.6, { caption: "학생: 신고 보내기" });
  K.shot(s, C, A("09-1-admin-detail.png"), 5.1, 1.4, 4.2, 4.6, { caption: "관리자: 신고 상세" });
  K.bullets(s, C, [
    "쌓이면 자동 숨김",
    "판정: 직접 풀어 확인",
    "고친 문항은 09-2 로 반영",
  ], 9.7, 1.6, 3.0, 4.6, 15);
  s.addNotes("09-1, 09-2. 신고 CSV 와 report_lookup.py 로 로컬 원본 문항을 찾습니다.");

  s = add("CONTENT");
  s.addText("09 학기와 학년도: 전환 · 학사 일정 · 와이파이", { placeholder: "title" });
  K.flow(s, C, ["① 내보내기", "② 익명 통계", "③ 개인정보\n파기", "④ 새 명단"], 0.6, 1.5, 7.4, 1.1, { size: 15, highlight: [2] });
  K.text(s, C, "파기는 ①·② 뒤에만, 학교 이름을 입력해야 실행 (되돌릴 수 없음)", 0.6, 2.8, 7.4, 0.8, { fontSize: 16 });
  K.card(s, C, 0.6, 3.8, 3.5, 2.6);
  K.text(s, C, "학사 일정 (09-4)", 0.85, 4.0, 3.1, 0.45, { fontSize: 17, bold: true, color: C.accent1 });
  K.text(s, C, "시험·방학·휴일은 목표 달성률·연속일·미접속 계산에서 뺌", 0.85, 4.55, 3.1, 1.7, { fontSize: 15 });
  K.card(s, C, 4.5, 3.8, 3.5, 2.6);
  K.text(s, C, "와이파이 (09-5)", 4.75, 4.0, 3.1, 0.45, { fontSize: 17, bold: true, color: C.accent1 });
  K.text(s, C, "학생은 학교 공인 IP 에서만, 교사는 관리자가 기간을 정해 허락", 4.75, 4.55, 3.1, 1.7, { fontSize: 15 });
  K.shot(s, C, A("09-3-year-page.png"), 8.5, 1.4, 4.2, 5.1, { caption: "관리자: 학년도 전환" });
  s.addNotes("09-3~09-5. 와이파이 제한은 휴대폰 데이터로 IP 를 재는 실수가 흔합니다(09-5).");

  // ---------------- 부록·맺음
  section("부록과 맺음");
  s = add("CONTENT");
  s.addText("10 부록: 이럴 때 여기를", { placeholder: "title" });
  const ap = [
    ["10-1", "연수 진행 (3시간·6시간)"], ["10-2", "오류 메시지로 찾기"], ["10-3", "명령 모음"], ["10-4", "1권의 어느 장인지"],
    ["10-5", "AI 코딩 도우미로 기능 더하기"], ["10-6", "통계 용어"], ["10-7", "쓴 학생과 안 쓴 학생 비교 설계"],
    ["10-8", "학생과 TDD 수업: 오늘 점심 카드"], ["10-9", "새 기능 만들기 평가: 학사 일정"], ["10-10", "데이터 기초 실습"],
  ];
  ap.forEach((t, i) => {
    const col = i < 5 ? 0 : 1, row = i % 5;
    const x = 0.6 + col * 6.2, y = 1.45 + row * 1.0;
    K.card(s, C, x, y, 5.9, 0.82);
    K.text(s, C, t[0], x + 0.25, y + 0.2, 1.0, 0.45, { fontSize: 17, bold: true, color: C.accent1 });
    K.text(s, C, t[1], x + 1.3, y + 0.2, 4.5, 0.45, { fontSize: 16 });
  });
  s.addNotes("10-appendix 의 표. 10-8·10-9·10-10 은 내려받을 실습 자료가 함께 있습니다(downloads 폴더).");

  s = add("CONTENT");
  s.addText("10-6·10-7 통계와 연구 설계", { placeholder: "title" });
  K.card(s, C, 0.6, 1.5, 5.9, 3.3);
  K.text(s, C, "10-6 통계 용어", 0.9, 1.7, 5.3, 0.5, { fontSize: 20, bold: true, color: C.accent1 });
  K.bullets(s, C, ["가설과 p 값, 두 가지 오류와 검정력", "모수 검정과 비모수 검정 (순열 검정)", "효과 크기: 얼마나 큰가", "학교 자료에서 자주 빠지는 함정"], 0.9, 2.4, 5.3, 2.3, 17);
  K.card(s, C, 6.8, 1.5, 5.9, 3.3);
  K.text(s, C, "10-7 비교 설계", 7.1, 1.7, 5.3, 0.5, { fontSize: 20, bold: true, color: C.accent1 });
  K.bullets(s, C, ["참여한 학생만 보면 생기는 문제", "설계 A: 등급별 층화 무작위 + 대기자 비교", "설계 B: 반별 교대 (멘토링 효과)", "몇 명이 필요한가, 윤리와 승인"], 7.1, 2.4, 5.3, 2.3, 17);
  K.text(s, C, "05장에서 어려웠던 용어는 10-6, 우리 학교에서 비교 연구를 하려면 10-7", 0.6, 5.2, 10.5, 0.5, { fontSize: 17, italic: true, color: C.accent1 });
  K.critter(s, "hamster", 11.3, 4.9, 1.3);
  s.addNotes("05장에서 어려웠던 용어는 10-6, 학교에서 직접 비교 연구를 하려면 10-7.");

  s = add("SECTION");
  s.addText("오늘부터 해 볼 것", { placeholder: "title" });
  s.addText([
    { text: "우리 반에서 멘토 연결을 언제 켤까: 한 문장으로", options: { breakLine: true } },
    { text: "AI Hub 이용 신청 (승인에 며칠)", options: { breakLine: true } },
    { text: "위키독스 「수학 비서 2권」 wikidocs.net/book/22603", options: { bold: true } },
  ], { placeholder: "body" });
  K.shot(s, C, A("cover-v2.png"), 9.6, 0.6, 3.2, 6.2, { alt: "2권 표지, 오른쪽 아래 책 주소 QR" });
  s.addNotes("03-5, 05-5 를 바탕으로 수업 계획을 나눕니다. 표지 QR 로 책을 바로 열 수 있습니다. 앱을 만든 원리는 1권(wikidocs.net/book/22617).");

  await pres.writeFile({ fileName: "math-biseo-book2-workshop.pptx" });
  await applyTheme("math-biseo-book2-workshop.pptx", K.THEME);
  console.log("ok", pres.slides.length);
})();
