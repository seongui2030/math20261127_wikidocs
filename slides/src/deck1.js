// 수학 비서 1권 교사 연수 슬라이드
const { applyTheme } = require(process.env.PPTX_SKILL + "/scripts/apply_theme.js");
const K = require("./common");
const { B1, B2 } = K;

(async () => {
  const { pres, C } = K.makeDeck("수학 비서 1권");
  let sec = "";
  const add = (master) => pres.addSlide({ masterName: master, sectionTitle: sec });
  const section = (t) => { sec = t; pres.addSection({ title: t }); };

  // ---------------- 여는 부분
  section("여는 말");
  let s = add("TITLE");
  s.addText("수학 비서 1권", { placeholder: "title" });
  s.addText([
    { text: "데이터부터 배포까지", options: { bold: true, breakLine: true } },
    { text: "적응형 문항 엔진과 결정형 채점으로 만드는 학교 AI 튜터", options: { breakLine: true, fontSize: 19 } },
    { text: "교사 연수 · 개발 과정 소개", options: { fontSize: 16 } },
  ], { placeholder: "body" });
  K.shot(s, C, B1 + "/cover-v2.png", 8.7, 0.5, 4.1, 6.5, { alt: "수학 비서 1권 표지" });
  s.addNotes("수학 교사 한 사람이 우리 반 학생이 쉬는 시간에 휴대폰으로 매일 몇 문제씩 푸는 웹앱을 직접 만들어 운영한 기록입니다. 1권은 그 앱을 만든 원리와 개발 기록, 2권은 완성된 앱을 압축파일로 받아 따라 하는 실습서입니다.");

  s = add("CONTENT");
  s.addText("학생은 휴대폰에서 이렇게 씁니다", { placeholder: "title" });
  const steps = [["구글 로그인", "허용 명단에 있는 학생만"], ["영역 카드", "예: 중학교 1학년"],
                 ["단원 카드", "예: 정수와 유리수"], ["난이도 카드", "하 · 중 · 상"],
                 ["문제 3~8개", "맞히면 ↑, 두 번 연속 틀리면 ↓"], ["결과 요약", "오늘의 띠"]];
  steps.forEach((t, i) => {
    const y = 1.45 + i * 0.86;
    K.numBadge(s, C, i + 1, 0.8, y + 0.1, 0.5);
    K.text(s, C, [{ text: t[0], options: { bold: true, fontSize: 18, breakLine: true } },
                  { text: t[1], options: { fontSize: 14, color: C.accent4 } }], 1.5, y, 5.2, 0.8);
  });
  K.shot(s, C, B2 + "/02-s-area.png", 7.4, 1.35, 2.6, 5.4, { alt: "학생 영역 카드 화면" });
  K.shot(s, C, B2 + "/02-s-q1.png", 10.2, 1.35, 2.6, 5.4, { alt: "학생 문제 풀이 화면" });
  s.addNotes("01장 첫 쪽의 흐름입니다. 틀린 문제는 두 문제 뒤에 다시 나옵니다. 교사는 같은 주소에서 학급 현황, 반복해서 틀리는 학생, 오류 신고를 봅니다. 화면은 2권 체험 모드(가상 학교)에서 찍은 것입니다.");

  s = add("CONTENT");
  s.addText("왜 직접 만드는가", { placeholder: "title" });
  const why = [["우리 반 단원과 분량", "진도에 맞는 단원만 열고, 하루 5분 안에 끝나게 3~8문항씩 묶습니다."],
               ["설명할 수 있는 채점", "채점에 LLM 을 쓰지 않습니다. 같은 답이면 언제나 같은 결과가 나오는 결정형 채점입니다(8장)."],
               ["학생 기록은 학교 안에서", "허용 명단의 학생만 들어오고, 풀이 기록은 교사가 관리하는 Supabase 에만 남습니다(10장)."]];
  why.forEach((t, i) => {
    const x = 0.6 + i * 4.1;
    K.card(s, C, x, 1.6, 3.8, 3.9);
    K.numBadge(s, C, i + 1, x + 0.3, 1.9, 0.55);
    K.text(s, C, t[0], x + 0.3, 2.65, 3.2, 0.9, { fontSize: 20, bold: true });
    K.text(s, C, t[1], x + 0.3, 3.55, 3.2, 1.8, { fontSize: 15 });
  });
  K.text(s, C, "외부 AI 서비스를 부르지 않으므로 사용료가 들지 않고, 학생 답안도 밖으로 나가지 않습니다.",
         0.6, 5.85, 10.5, 0.5, { fontSize: 16, italic: true, color: C.accent1 });
  K.critter(s, "hamster", 11.4, 5.55, 1.3);
  s.addNotes("01장 '왜 직접 만드는가'. 이름에 AI 튜터가 붙었지만, 이 책의 AI 는 AI 학습용 데이터(AI Hub)를 다루는 일과 학생 수준에 따라 문제를 골라 주는 규칙 엔진을 가리킵니다.");

  s = add("CONTENT");
  s.addText("앱의 규모 (2026년 12월)", { placeholder: "title" });
  const st = [["약 6,500", "AI Hub 중1~고1 문항"], ["2,940", "EBSi 고1~고3 모의고사 문항 (98회차)"],
              ["3,381", "초등 3~6학년 문항"], ["125", "단원 (중·고등 77, 초등 48)"],
              ["537", "자체 테스트 (1권 실습 압축파일 12-15 판)"], ["0원", "운영 비용 (Supabase 무료, Hugging Face Space 무료 CPU)"]];
  st.forEach((t, i) => {
    const x = 0.8 + (i % 3) * 4.1, y = 1.6 + Math.floor(i / 3) * 2.55;
    K.stat(s, C, x, y, 3.7, t[0], t[1], { size: 48, lh: 0.8 });
  });
  s.addNotes("숫자 출처: 01장 첫 쪽 규모 표, 14장(EBSi 2,940문항, 12-14 SQL 로 다시 셈), 1권 실습 압축파일 12-15 판 테스트 537개. 학교 저장소의 테스트 수는 기능을 더할 때마다 늘어납니다.");

  s = add("CONTENT");
  s.addText("책의 장 순서가 곧 작업 순서", { placeholder: "title" });
  const order = [["준비", "01~02", "도구·계정, 전체 구조"], ["데이터", "03~07", "받기 → 정규화 → 보정 → 단원 → 초등"],
                 ["앱", "08~10", "채점 엔진, 화면, 로그인·명단"], ["test 환경", "11", "내 PC 에서 실행·자체 테스트"],
                 ["production", "12", "Supabase 적재, Space 배포"], ["운영", "13", "오류 신고, 학년도 전환"],
                 ["확장", "14", "EBSi 모의고사 PDF 를 문항으로"], ["부록·확장", "15~16", "문제 해결 사례, 멀티 에이전트"]];
  order.forEach((t, i) => {
    const x = 0.6 + (i % 4) * 3.07, y = 1.55 + Math.floor(i / 4) * 2.6;
    K.card(s, C, x, y, 2.8, 2.25, { fill: i % 4 === 0 && i === 0 ? C.background1 : C.background1 });
    K.text(s, C, t[1] + "장", x + 0.25, y + 0.2, 2.3, 0.4, { fontSize: 14, color: C.accent1, bold: true });
    K.text(s, C, t[0], x + 0.25, y + 0.6, 2.3, 0.5, { fontSize: 22, bold: true });
    K.text(s, C, t[2], x + 0.25, y + 1.2, 2.35, 0.9, { fontSize: 14 });
  });
  s.addNotes("01장 '전체 작업 순서' 표에 16장(멀티 에이전트 오케스트레이션, 위키독스 책 쓰기)을 더했습니다.");

  // ---------------- 데이터
  section("데이터 (03~07장)");
  s = add("SECTION");
  s.addText("데이터: 공개 자료에서 문항으로", { placeholder: "title" });
  s.addText("AI Hub 라벨 JSON → 정규화 → 품질 보정 → 단원·난이도 → 초등 추가", { placeholder: "body" });
  K.critter(s, "hamster", 10.0, 2.3, 2.8);
  s.addNotes("03~07장. 만들기 전에 먼저 세고, 규칙으로 고치고, 규칙으로 안 되는 것만 손으로 고칩니다.");

  s = add("CONTENT");
  s.addText("03 만들기 전에 먼저 센다", { placeholder: "title" });
  K.bullets(s, C, [
    "AI Hub '수학 교과 문제 풀이과정 데이터': 원천데이터(TS·VS)와 라벨링데이터(TL·VL)",
    "압축을 풀지 않고 zip 안의 JSON 들여다보기: peek_aihub_zip.py",
    "라벨 전체를 세어 '쓸 수 있는 문항이 몇 개인가' 를 먼저 알아봄",
    "AI Hub 원본은 이용 신청·승인이 필요하고 다시 배포하지 않음",
  ], 0.6, 1.6, 7.0, 4.5, 17);
  K.card(s, C, 8.2, 1.6, 4.5, 4.4);
  K.stat(s, C, 8.6, 1.95, 3.8, "10,228", "라벨 JSON (라벨링 zip 16개)", { size: 54 });
  K.stat(s, C, 8.6, 3.85, 3.8, "0", "해석 실패", { size: 54, hlw: 0.6 });
  s.addNotes("03-4 라벨 전수 조사 출력: 라벨링 zip 16개 / JSON 10228개 (해석 실패 0개). 슬라이드에도 문항 원문은 넣지 않습니다.");

  s = add("CONTENT");
  s.addText("04 정규화: 라벨 JSON 을 문항 한 줄로", { placeholder: "title" });
  s.addChart(pres.ChartType.bar, [{ name: "문항 수", labels: ["A 바로 사용", "B 그림 필요", "C 깨짐"], values: [5674, 3967, 587] }], {
    x: 0.6, y: 1.5, w: 6.4, h: 4.9, barDir: "bar", chartColors: [K.HEX.pen],
    valAxisMaxVal: 7000, showValue: true, dataLabelPosition: "outEnd", dataLabelFontSize: 14, dataLabelColor: K.HEX.ink, dataLabelFontFace: "+mn-lt",
    catAxisLabelFontSize: 14, catAxisLabelColor: K.HEX.ink, catAxisLabelFontFace: "+mn-lt", catAxisOrientation: "maxMin",
    valAxisHidden: true, valGridLine: { style: "none" }, catGridLine: { style: "none" }, showLegend: false,
    showTitle: true, title: "04_normalize_aihub.py 등급", titleFontSize: 14, titleColor: K.HEX.ink, titleFontFace: "+mn-lt",
  });
  K.bullets(s, C, [
    "표 551개 → Markdown 표 485, 병합 칸이라 HTML 표 66, 실패 0",
    "흩어진 정답·오답 상자에서 보기 ①~⑤ 다시 만들기",
    "C 는 쓰지 않음: A·B 만으로 9,641개",
  ], 7.5, 1.8, 5.2, 4.2, 17);
  s.addNotes("04장. ETL 의 Extract·Transform 단계입니다. 숫자 출처 02-1, 04-4.");

  s = add("CONTENT");
  s.addText("05 품질 보정과 그림 문항", { placeholder: "title" });
  K.text(s, C, "글자 문항 (A)", 0.6, 1.5, 4, 0.4, { fontSize: 16, bold: true, color: C.accent1 });
  K.flow(s, C, ["정규화 A", "규칙 R1~R6\n21_aihub_fix.py", "손 보정 파일\n해설 없던 550개 직접 풀기", "A 5,555"], 0.6, 1.95, 12.1, 1.25, { highlight: [3], size: 14 });
  K.text(s, C, "그림 문항 (B)", 0.6, 3.55, 4, 0.4, { fontSize: 16, bold: true, color: C.accent1 });
  K.flow(s, C, ["정규화 B 3,967", "카드가 비는 단원부터 고르기", "원천 이미지에서 그림만 자르기\n22_aihub_b_figures.py", "남김 912"], 0.6, 4.0, 12.1, 1.25, { highlight: [3], size: 14 });
  K.text(s, C, "단원 카드는 문항이 10개 이상일 때만 열립니다. 그림 문항을 더해 닫혀 있던 단원을 열었습니다.", 0.6, 5.65, 11, 0.5, { fontSize: 16 });
  s.addNotes("05-1 규칙 보정, 05-2 손 보정(해설이 아예 없는 문항 550개), 05-3 그림 문항(남김 912 / 뺌 258). B 3,967개를 한 번에 처리하면 점검할 양이 너무 많아 카드가 비는 단원부터 했습니다.");

  s = add("CONTENT");
  s.addText("06 단원·난이도 체계", { placeholder: "title" });
  K.flow(s, C, ["curriculum_units.yaml\n단원 정보의 단일 출처", "gen_seed_units.py\n검사 + 시드 SQL", "DB 단원 125개\n영역 9개"], 0.6, 1.7, 8.2, 1.5, { size: 14 });
  K.flow(s, C, ["문항의 성취기준 코드", "standard_unit_map.csv", "단원"], 0.6, 3.7, 8.2, 1.1, { size: 14 });
  K.card(s, C, 9.4, 1.7, 3.3, 3.1);
  K.text(s, C, "난이도", 9.7, 1.9, 2.8, 0.4, { fontSize: 16, bold: true, color: C.accent1 });
  K.text(s, C, [{ text: "low  →  하", options: { breakLine: true } }, { text: "mid  →  중", options: { breakLine: true } }, { text: "high →  상" }],
         9.7, 2.45, 2.8, 2.0, { fontSize: 22, bold: true, paraSpaceAfter: 10 });
  K.text(s, C, "2022 개정 교육과정 기준. 단원을 바꿀 때는 YAML 한 곳만 고치고 생성기를 다시 돌립니다.", 0.6, 5.3, 12, 0.5, { fontSize: 16 });
  s.addNotes("06장. configs/curriculum_units.yaml, configs/standard_unit_map.csv, scripts/gen_seed_units.py.");

  s = add("CONTENT");
  s.addText("07 초등 3~6학년 추가: 고치지 않고 넓히기", { placeholder: "title" });
  K.stat(s, C, 0.8, 1.55, 3.6, "8,052", "초등 라벨 문항, 단원 매핑 실패 0", { size: 44 });
  K.stat(s, C, 4.7, 1.55, 3.6, "2,562 → 1,571", "글자 문항(A), 점검 S1~S9 뒤", { size: 36, hlw: 3.2 });
  K.stat(s, C, 9.1, 1.55, 3.6, "1,985장", "그림을 Storage 에", { size: 44 });
  K.card(s, C, 0.6, 3.75, 12.1, 2.6);
  K.text(s, C, "검산기: 해설 속 등식을 직접 계산하기", 0.9, 3.95, 11, 0.45, { fontSize: 18, bold: true, color: C.accent1 });
  K.flow(s, C, ["첫 버전 85문항 걸림", "12개 확인: 진짜 5개", "검산기 고침", "33문항, 12개 모두 진짜"], 0.9, 4.6, 11.5, 1.35, { size: 14, highlight: [3] });
  s.addNotes("07장. 기존 정규화·보정 스크립트는 고치지 않고 인자 추가와 --strict 모드로 넓혔습니다. 07-4 검산기: 첫 버전 85문항 중 12개를 열어 보니 진짜 오류 5개, 고친 뒤 33문항 중 12개를 열어 12개 모두 진짜.");

  // ---------------- 앱
  section("앱 (08~12장)");
  s = add("SECTION");
  s.addText("앱: 채점 · 화면 · 로그인 · 두 환경", { placeholder: "title" });
  s.addText("같은 입력이면 같은 결과, 내 PC 에서 시험하고 운영 서버에 배포", { placeholder: "body" });
  K.critter(s, "cat", 10.0, 2.0, 2.7);
  s.addNotes("08~12장.");

  s = add("CONTENT");
  s.addText("08 결정형 채점과 학습 사다리", { placeholder: "title" });
  K.card(s, C, 0.6, 1.55, 6.3, 4.8);
  K.text(s, C, "값으로 비교: 모양이 달라도 같은 답", 0.9, 1.75, 5.8, 0.45, { fontSize: 18, bold: true, color: C.accent1 });
  s.addTable([
    [{ text: "정답", options: { bold: true, fill: { color: C.background2 } } }, { text: "학생 답", options: { bold: true, fill: { color: C.background2 } } }, { text: "채점", options: { bold: true, fill: { color: C.background2 } } }],
    ["2√3", "√12", "정답"], ["x² + 2x", "x(x + 2)", "정답"], ["객관식 ③", "3", "정답"],
  ], { x: 0.9, y: 2.4, w: 5.7, colW: [2.0, 2.0, 1.7], fontSize: 17, color: C.text1, border: { type: "solid", pt: 1, color: K.HEX.pen }, rowH: 0.55, valign: "middle" });
  K.text(s, C, "객관식 번호, 주관식 LaTeX·수치·sympy 동치 비교. LLM 없음.", 0.9, 4.85, 5.8, 1.2, { fontSize: 15 });
  K.card(s, C, 7.3, 1.55, 5.4, 4.8);
  K.text(s, C, "학습 사다리", 7.6, 1.75, 5, 0.45, { fontSize: 18, bold: true, color: C.accent1 });
  K.bullets(s, C, ["맞히면 난이도 ↑ (하 → 중 → 상)", "두 번 연속 틀리면 ↓", "틀린 문제는 두 문제 뒤 재도전",
                   "단원·난이도 묶음(Pool)에 문항이 10개 이상일 때만 카드가 열림"], 7.6, 2.4, 4.9, 3.8, 16);
  s.addNotes("08장. 08-2: 2√3 과 √12 는 글자가 다르지만 같은 값이라 sympy 로 비교합니다. 객관식 ③ 과 3 의 예는 번호 정규화(08-1)입니다.");

  s = add("CONTENT");
  s.addText("09 화면: 학생 · 교사 · 관리자", { placeholder: "title" });
  K.shot(s, C, B2 + "/02-s-me.png", 0.6, 1.4, 4.2, 5.1, { caption: "학생: 내 기록과 태권도 띠" });
  K.shot(s, C, B2 + "/04-t-class-top.png", 5.1, 1.4, 7.6, 3.3, { caption: "담임: 오늘의 학급 현황" });
  K.bullets(s, C, ["Gradio Blocks 로 카드형 풀이 화면", "문제·결과·해설 Markdown 과 수식, 그림은 로컬 또는 Storage", "모든 문제 화면에 오류 신고 버튼"],
            5.3, 5.05, 7.3, 1.6, 15);
  s.addNotes("09장. 화면은 2권 체험 모드의 가상 학교에서 찍은 것이라 실제 학생 정보가 없습니다.");

  s = add("CONTENT");
  s.addText("10 로그인과 명단", { placeholder: "title" });
  K.bullets(s, C, ["구글 로그인(OAuth PKCE)을 Supabase 인증으로 처리", "서명된 세션 쿠키와 보호 경로",
                   "교사가 올린 허용 명단에 있는 계정만 로그인", "학생·교사 CSV 명단 올리기: 08_import_roster.py"], 0.6, 1.6, 6.4, 4.5, 18);
  K.shot(s, C, B2 + "/08-login.png", 7.4, 1.4, 2.6, 5.2, { caption: "로그인" });
  K.shot(s, C, B2 + "/08-login-denied.png", 10.2, 1.4, 2.6, 5.2, { caption: "명단에 없으면 거절" });
  s.addNotes("10장.");

  s = add("CONTENT");
  s.addText("11·12 같은 코드, 두 환경", { placeholder: "title" });
  const env = [["test 환경 (11장)", ["내 PC 에서, 로컬 문항 파일로", "키·인터넷 없이 앱 띄우기", "python -m unittest 로 자체 테스트", "테스트 먼저 쓰고 구현"]],
               ["production 환경 (12장)", ["Hugging Face Space + Supabase", "SQL 001~011 로 표와 권한", "06 문항 적재 · 07 퇴역 · Storage 그림", "deploy_hf.ps1 배포, Logs 로 문제 찾기"]]];
  env.forEach((t, i) => {
    const x = i === 0 ? 0.6 : 7.3;
    K.card(s, C, x, 1.55, 5.4, 4.3);
    K.text(s, C, t[0], x + 0.3, 1.75, 4.8, 0.5, { fontSize: 20, bold: true, color: C.accent1 });
    K.bullets(s, C, t[1], x + 0.3, 2.45, 4.9, 3.2, 16);
  });
  s.addShape("ellipse", { x: 5.95, y: 3.0, w: 1.4, h: 1.4, fill: { color: C.accent2 }, line: { color: C.accent1, width: 1.25 } });
  K.text(s, C, "열쇠:\n환경변수", 5.95, 3.0, 1.4, 1.4, { fontSize: 14, bold: true, align: "center", valign: "middle" });
  K.text(s, C, "운영 키(Supabase secret 키 등)는 운영용 창과 Space Secret 에만 둡니다.", 0.6, 6.15, 12, 0.45, { fontSize: 15, italic: true, color: C.accent1 });
  s.addNotes("02장: 같은 코드가 두 환경에서 다르게 동작하게 만드는 열쇠는 환경변수입니다. 12장 SQL 은 001~011.");

  // ---------------- 운영·확장
  section("운영과 확장 (13~16장)");
  s = add("SECTION");
  s.addText("운영과 확장", { placeholder: "title" });
  s.addText("오류 신고, 학년도 전환, 운영 중 요청, EBSi 모의고사, 문제 해결, 멀티 에이전트", { placeholder: "body" });
  K.critter(s, "bear", 10.0, 3.0, 2.9);
  s.addNotes("13~16장.");

  s = add("CONTENT");
  s.addText("13 오류 신고 처리와 학년도 전환", { placeholder: "title" });
  K.text(s, C, "오류 신고", 0.6, 1.45, 4, 0.4, { fontSize: 16, bold: true, color: C.accent1 });
  K.flow(s, C, ["학생 신고", "자동 숨김\n학생 2명 또는\n교사·관리자 1건", "교사가 직접\n풀어 판정", "손 보정 파일\n→ 21 → 06 --refresh", "Space\nRestart"], 0.6, 1.9, 7.9, 1.6, { size: 12, gap: 0.25 });
  K.text(s, C, "학년도 전환", 0.6, 3.9, 4, 0.4, { fontSize: 16, bold: true, color: C.accent1 });
  K.flow(s, C, ["① 내보내기", "② 익명 통계", "③ 개인정보 파기", "④ 새 명단"], 0.6, 4.35, 7.9, 1.0, { size: 14, gap: 0.25 });
  K.text(s, C, "파기는 ①·② 를 해야 눌러지고 학교 이름을 직접 입력해야 실행됩니다.", 0.6, 5.6, 7.9, 0.8, { fontSize: 15 });
  K.shot(s, C, B2 + "/09-1-admin-detail.png", 8.9, 1.4, 3.9, 5.2, { caption: "관리자: 신고 상세" });
  s.addNotes("13장. 숨기기·다시 공개는 재시작 없이 바로 반영됩니다. 문항을 고친 내용은 앱이 시작할 때 읽으므로 Space 를 다시 시작합니다.");

  s = add("CONTENT");
  s.addText("13 운영 중 요청을 기능으로: 학사 일정 · 와이파이 제한", { placeholder: "title" });
  K.flow(s, C, ["요청", "코드 확인", "사용자에게\n묻고 결정", "테스트 먼저", "구현"], 0.6, 1.6, 7.6, 1.2, { size: 14, gap: 0.3, highlight: [3] });
  K.bullets(s, C, [
    "시험·방학·휴일은 앱을 쓰지 않는 날로 표시해 목표 달성률에서 뺌",
    "학생은 학교 와이파이에서만, 교사는 관리자가 기간을 정해 허락",
    "안전 쪽으로 실패: 설정을 못 읽으면 학생·교사를 막음",
    "테스트 23개 + 25개, DB 는 010 한 파일",
  ], 0.6, 3.2, 7.6, 3.4, 16);
  K.shot(s, C, B2 + "/09-5-network-admin.png", 8.6, 1.4, 4.2, 5.2, { caption: "관리자: 접속 제한" });
  s.addNotes("13-4 개발 기록. 접속 IP 는 프록시 목록의 오른쪽에서 읽습니다. 이 기능을 넣는 과정 전체를 15-7·15-8 에서 TDD 장면으로 다시 따라갑니다.");

  s = add("CONTENT");
  s.addText("14 EBSi 모의고사 PDF 를 문항으로", { placeholder: "title" });
  K.stat(s, C, 0.8, 1.5, 3.3, "98회차", "고1~고3 모의고사", { size: 40 });
  K.stat(s, C, 4.3, 1.5, 3.3, "2,940", "문항, 정답·해설 모두 원본과 대조", { size: 40 });
  K.stat(s, C, 0.8, 3.15, 3.3, "566", "자동 변환한 해설을 사람이 고친 문항 (약 19%)", { size: 40 });
  K.stat(s, C, 4.3, 3.15, 3.3, "high 2,492", "단원 태깅 확신도 (mid 437, low 11)", { size: 34, hlw: 2.8 });
  K.bullets(s, C, ["라벨이 없어 PDF 글자 좌표에서 문항·수식·그림을 복원 (10~20번 스크립트)", "글꼴 코드 → LaTeX, 배점으로 난이도",
                   "변환기를 고친 뒤 이미 적재한 학년이 바뀌지 않았는지 회귀 확인"], 0.6, 4.95, 7.3, 1.8, 15);
  K.shot(s, C, B1 + "/14-3-glyph-table.png", 8.3, 1.4, 4.5, 4.4, { caption: "수식 글꼴 코드별 글리프 표 (14-3)" });
  s.addNotes("14장. 모의고사 PDF 는 EBSi 의 저작물이라 슬라이드에 넣지 않습니다. 이용 허락을 확인하기 전에는 학생에게 보이지 않게 막는 방법도 14장에 있습니다.");

  s = add("CONTENT");
  s.addText("15 실제 문제 해결과 새 기능 TDD", { placeholder: "title" });
  K.flow(s, C, ["증상", "가설", "확인", "원인", "수정", "테스트", "재발 방지"], 0.6, 1.55, 12.1, 0.95, { size: 15, gap: 0.3, highlight: [5] });
  K.bullets(s, C, ["Logs·SQL·로컬 파일을 대조해 원인을 좁힘", "고친 곳을 일부러 되돌려 테스트가 잡는지 확인",
                   "새 기능: 요청 → 계획 → 승인 → 테스트 먼저 → 빨강 → 초록 → 회귀 → 반영 (15-7·15-8)",
                   "데이터를 담는 세 그릇: JSONL 파일, PostgreSQL 표, Storage (15-9)"], 0.6, 2.9, 6.9, 3.8, 16);
  K.shot(s, C, B1 + "/15-7-card-open.png", 7.9, 3.0, 4.8, 3.0, { caption: "15-7 에서 TDD 로 만든 '오늘 점심' 카드" });
  s.addNotes("15장 부록. 그림이 안 나옴(Storage 400), 단원 카드가 사라짐, 운영 DB 가 로컬 보정본보다 뒤처짐 같은 실제 사례를 같은 순서로 따라갑니다.");

  s = add("CONTENT");
  s.addText("16 멀티 에이전트 오케스트레이션: 운영 비서", { placeholder: "title" });
  K.card(s, C, 4.4, 1.45, 4.5, 1.0, { fill: C.accent2 });
  K.text(s, C, "운영 비서 (지휘자)\n분류 · 잠금 확인 · 순서 · 승인 묻기 · 기록", 4.4, 1.45, 4.5, 1.0, { fontSize: 14, bold: true, align: "center", valign: "middle" });
  [["ebsi-adder (작업자)\n새 모의고사 회차 추가", 1.3], ["report-fixer (작업자)\n오류 신고 처리", 7.9]].forEach((t) => {
    K.card(s, C, t[1], 3.0, 4.1, 1.0);
    K.text(s, C, t[0], t[1], 3.0, 4.1, 1.0, { fontSize: 14, align: "center", valign: "middle" });
  });
  s.addShape("line", { x: 3.4, y: 2.45, w: 2.0, h: 0.55, flipH: true, line: { color: C.accent1, width: 1.5, endArrowType: "triangle" } });
  s.addShape("line", { x: 7.9, y: 2.45, w: 2.0, h: 0.55, line: { color: C.accent1, width: 1.5, endArrowType: "triangle" } });
  K.card(s, C, 1.3, 4.45, 10.7, 0.8);
  K.text(s, C, "공동 관문: 점검 도구 · 회귀 확인 · 전체 테스트 · ops_state (잠금 + DB 미반영 목록)", 1.3, 4.45, 10.7, 0.8, { fontSize: 15, align: "center", valign: "middle" });
  K.card(s, C, 1.3, 5.6, 10.7, 0.8, { fill: C.background2 });
  K.text(s, C, "사람: Storage 업로드 · 06 적재 · 19 확인 · git push · 배포", 1.3, 5.6, 10.7, 0.8, { fontSize: 15, bold: true, align: "center", valign: "middle" });
  s.addNotes("16장. 작업자는 멈출 줄 알고, 지휘자는 숫자로 판단하고, 외부 쓰기는 사람이 합니다. 에이전트가 아무리 많아져도 DB·Storage·GitHub·배포에 쓰는 일은 사람이 합니다.");

  s = add("CONTENT");
  s.addText("16-8 이 책 자체를 만든 방법", { placeholder: "title" });
  K.bullets(s, C, ["쪽 규칙을 문서가 아니라 도구로: check_ebook.py (전자책 오류)",
                   "push 전 종합 점검 check_publish.py: 비밀 키·아이디·TOC·분량, 끝 줄 '올려도 됨'",
                   "/book-publish 스킬: 게시 8단계, push·위키독스 동기화는 사람이",
                   "표지는 코드로 그림: 볼펜 선, 베지어 곡선 캐릭터, 다시 읽어 확인하는 QR",
                   "출간 전 100% 시험: 독자가 받는 압축파일로 책의 명령을 처음부터 끝까지"], 0.6, 1.6, 6.9, 5.0, 16);
  K.shot(s, C, B1 + "/16-8-critters-sheet.png", 7.8, 2.0, 4.9, 2.4, { caption: "tools/critters.py 로 그린 표지 캐릭터" });
  s.addNotes("16-8. 1권 실습 압축파일로 01~16장을, 2권 압축파일로 01~10장을 12-15 에 시험했습니다. 찾은 것은 대부분 책이 코드보다 늦은 곳이었습니다.");

  // ---------------- 맺음
  section("맺음");
  s = add("CONTENT");
  s.addText("AI 코딩 도우미와 일한 원칙", { placeholder: "title" });
  const rules = [["계획 → 승인", "고치기 전에 계획을 설명하고 사람이 승인"], ["테스트 먼저", "실패(빨강)를 본 뒤 구현(초록), 바꾼 파일 보고"],
                 ["기억은 파일에", "진행 상황 PROJECT_STATUS.md, 규칙 AGENTS.md"], ["바깥 쓰기는 사람이", "git push · DB · 배포 · 파기는 사람이 직접"]];
  rules.forEach((t, i) => {
    const x = 0.6 + (i % 2) * 6.15, y = 1.5 + Math.floor(i / 2) * 2.2;
    K.card(s, C, x, y, 5.9, 1.9);
    K.numBadge(s, C, i + 1, x + 0.3, y + 0.3, 0.55);
    K.text(s, C, t[0], x + 1.1, y + 0.3, 4.6, 0.5, { fontSize: 20, bold: true });
    K.text(s, C, t[1], x + 1.1, y + 0.9, 4.6, 0.9, { fontSize: 15 });
  });
  K.text(s, C, "숫자와 명령은 실행해서 확인하고, 틀린 것은 고치고 넘어갑니다.", 0.6, 6.05, 11, 0.5, { fontSize: 16, italic: true, color: C.accent1 });
  s.addNotes("'이렇게 만들었다' 요약. 대화가 길어지면 앞부분이 요약되므로, 기억은 대화가 아니라 파일에 둡니다.");

  s = add("SECTION");
  s.addText("1권과 2권", { placeholder: "title" });
  s.addText([
    { text: "1권: 앱을 만든 원리와 개발 기록 (실제 AI Hub·초등·EBSi 데이터)", options: { breakLine: true } },
    { text: "2권: 완성된 앱을 압축파일로 받아 따라 하는 교사 연수 (예시 데이터 + 가상 학교)", options: { breakLine: true } },
    { text: "위키독스 「수학 비서 1권」 wikidocs.net/book/22617", options: { bold: true } },
  ], { placeholder: "body" });
  K.shot(s, C, B1 + "/cover-v2.png", 9.6, 0.6, 3.2, 6.2, { alt: "1권 표지, 오른쪽 아래 책 주소 QR" });
  s.addNotes("표지 오른쪽 아래 QR 을 찍으면 위키독스 1권이 열립니다. 직접 해 보실 분은 2권 연수로 이어 갑니다.");

  await pres.writeFile({ fileName: "math-biseo-book1-workshop.pptx" });
  await applyTheme("math-biseo-book1-workshop.pptx", K.THEME);
  console.log("ok", pres.slides.length);
})();
