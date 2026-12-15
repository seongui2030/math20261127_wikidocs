// 수학 비서 1·2권 교사 연수 슬라이드 공통 틀: 테마, 레이아웃, 그리기 도우미
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");

// 경로는 모두 이 파일 자리에서 계산한다(다른 PC·드라이브에서도 그대로).
//   1권 저장소 = slides/src 의 두 단계 위, 2권 저장소 = 1권 저장소 옆(또는 BOOK2_DIR)
const BOOK1 = path.resolve(__dirname, "..", "..");
const BOOK2 = process.env.BOOK2_DIR ? path.resolve(process.env.BOOK2_DIR)
                                    : path.resolve(BOOK1, "..", "math20261127_wikidocs_handon");
const B1 = path.join(BOOK1, "assets").split(path.sep).join("/");
const B2 = path.join(BOOK2, "assets").split(path.sep).join("/");
if (!fs.existsSync(B2)) {
  throw new Error("2권 그림 폴더가 없습니다: " + B2 + "\n2권 저장소를 1권 저장소 옆에 두거나 BOOK2_DIR 환경변수로 알려 주세요.");
}

// pptx 스킬의 apply_theme.js (PPTX_SKILL = 스킬 폴더). pptxgenjs 와 jszip 은 이 폴더의 node_modules 에서 찾게 NODE_PATH 를 준다.
function loadApplyTheme() {
  const dir = process.env.PPTX_SKILL;
  if (!dir || !fs.existsSync(path.join(dir, "scripts", "apply_theme.js"))) {
    throw new Error("PPTX_SKILL 환경변수에 pptx 스킬 폴더를 주세요(scripts/apply_theme.js 가 있는 곳).");
  }
  if (!process.env.NODE_PATH) {
    throw new Error("NODE_PATH 를 slides/src/node_modules 로 주세요. 없으면 테마 적용 단계가 jszip 을 찾지 못합니다.");
  }
  return require(path.join(dir, "scripts", "apply_theme.js")).applyTheme;
}

// 만든 파일을 둘 곳: 1권 → 1권 slides/, 2권 → 2권 slides/
// SLIDES_OUT 을 주면 그 폴더에 만든다(시험용·PowerPoint 로 열어 둔 파일을 덮어쓰지 않을 때).
function outPath(book, name) {
  const dir = process.env.SLIDES_OUT ? path.resolve(process.env.SLIDES_OUT)
                                     : path.join(book === 1 ? BOOK1 : BOOK2, "slides");
  fs.mkdirSync(dir, { recursive: true });
  return path.join(dir, name);
}
const CRIT = B1 + "/critters";

const HEX = { ink: "422C32", pen: "343CB2", kraft: "E8C086", lime: "96DE46", green: "28964A",
              brown: "B8864B", sand: "F4D6A0", blush: "E5837A", white: "FFFFFF", paper: "FBF6EC" };

const THEME = {
  name: "Math Biseo Kraft",
  headFontFace: "Malgun Gothic",
  bodyFontFace: "Malgun Gothic",
  colors: { dk1: HEX.ink, lt1: HEX.white, dk2: HEX.pen, lt2: HEX.kraft,
            accent1: HEX.pen, accent2: HEX.lime, accent3: HEX.green, accent4: HEX.brown,
            accent5: HEX.sand, accent6: HEX.blush, hlink: HEX.pen, folHlink: "6B4FA0" },
};

function pngSize(file) {
  const b = fs.readFileSync(file);
  return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) };
}

function makeDeck(bookLabel) {
  const pres = new pptxgen();
  pres.layout = "LAYOUT_WIDE";                       // 13.33 x 7.5
  pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
  pres.author = "수학 비서";
  pres.title = bookLabel + " 교사 연수";
  const C = pres.SchemeColor;

  pres.defineSlideMaster({
    title: "TITLE", background: { color: C.background2 },
    objects: [
      { placeholder: { options: { name: "title", type: "title", x: 0.7, y: 1.9, w: 7.8, h: 1.7, align: "left",
          fontSize: 54, bold: true, color: C.text1, valign: "bottom", margin: 0 }, text: "" } },
      { placeholder: { options: { name: "body", type: "body", x: 0.7, y: 3.8, w: 7.8, h: 2.0,
          fontSize: 22, color: C.text1, valign: "top", margin: 0 }, text: "" } },
    ],
  });
  pres.defineSlideMaster({
    title: "SECTION", background: { color: C.background2 },
    objects: [
      { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 1.9, w: 8.6, h: 1.7, align: "left",
          fontSize: 40, bold: true, color: C.text1, valign: "bottom", margin: 0 }, text: "" } },
      { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 3.8, w: 8.6, h: 2.2,
          fontSize: 20, color: C.text1, valign: "top", margin: 0 }, text: "" } },
    ],
    slideNumber: { x: 12.3, y: 6.95, w: 0.6, h: 0.35, fontSize: 11, color: C.text1, align: "right" },
  });
  pres.defineSlideMaster({
    title: "CONTENT", background: { color: C.background1 },
    objects: [
      { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.85,
          fontSize: 30, bold: true, color: C.text1, valign: "middle", margin: 0 }, text: "" } },
      { text: { text: bookLabel + " · 교사 연수", options: { x: 0.6, y: 6.95, w: 6, h: 0.35,
          fontSize: 10, color: C.accent4, margin: 0 } } },
    ],
    slideNumber: { x: 12.3, y: 6.95, w: 0.6, h: 0.35, fontSize: 11, color: C.accent4, align: "right" },
  });
  return { pres, C };
}

// ---- 그리기 도우미 (옵션 객체는 매번 새로 만든다)
function shadow() { return { type: "outer", color: "7A5A3A", opacity: 0.18, blur: 4, offset: 2, angle: 90 }; }

function card(slide, C, x, y, w, h, opts = {}) {
  slide.addShape("roundRect", { x, y, w, h, rectRadius: 0.12,
    fill: { color: opts.fill || C.background1 }, line: { color: C.accent1, width: 1.25 },
    shadow: shadow(), objectName: opts.name || "card" });
}

function numBadge(slide, C, n, x, y, d = 0.5) {
  slide.addShape("ellipse", { x, y, w: d, h: d, fill: { color: C.accent1 }, line: { color: C.accent1, width: 0 } });
  slide.addText(String(n), { x, y, w: d, h: d, fontSize: 16, bold: true, color: C.background1,
    align: "center", valign: "middle", margin: 0, isTextBox: true });
}

function text(slide, C, s, x, y, w, h, o = {}) {
  slide.addText(s, Object.assign({ x, y, w, h, fontSize: 16, color: C.text1, valign: "top",
    margin: 0, isTextBox: true, paraSpaceAfter: 4 }, o));
}

function bullets(slide, C, items, x, y, w, h, size = 16) {
  const runs = items.map((t, i) => {
    const o = { bullet: { indent: 18 }, paraSpaceAfter: 8 };
    if (i < items.length - 1) o.breakLine = true;
    if (Array.isArray(t)) return t.map((r, j) => ({ text: r.text, options: Object.assign({}, j === 0 ? o : {}, r.options || {}) }));
    return [{ text: t, options: o }];
  }).flat();
  slide.addText(runs, { x, y, w, h, fontSize: size, color: C.text1, valign: "top", margin: 0, isTextBox: true });
}

// 큰 숫자 + 형광펜 + 설명
function stat(slide, C, x, y, w, num, label, o = {}) {
  const size = o.size || 40;
  const nh = size / 72 * 1.25;
  slide.addShape("rect", { x: x, y: y + nh * 0.55, w: Math.min(w, o.hlw || w * 0.75), h: nh * 0.38,
    fill: { color: C.accent2, transparency: 25 }, line: { color: C.accent2, width: 0 }, objectName: "highlighter" });
  slide.addText(num, { x, y, w, h: nh, fontSize: size, bold: true, color: C.accent1, margin: 0,
    valign: "bottom", isTextBox: true });
  slide.addText(label, { x, y: y + nh + 0.05, w, h: o.lh || 0.7, fontSize: o.lsize || 14, color: C.text1,
    margin: 0, valign: "top", isTextBox: true });
}

// 그림을 상자 안에 비율대로 맞추고, 흰 액자(파란 볼펜 테두리)를 두른다
function shot(slide, C, file, x, y, w, h, o = {}) {
  const s = pngSize(file);
  const pad = o.pad === undefined ? 0.08 : o.pad;
  const bw = w - 2 * pad, bh = h - 2 * pad;
  const k = Math.min(bw / s.w, bh / s.h);
  const iw = s.w * k, ih = s.h * k;
  const ix = x + pad + (bw - iw) / 2, iy = y + pad + (bh - ih) / (o.top ? 1e9 : 2);
  if (!o.noFrame) {
    slide.addShape("roundRect", { x: ix - pad, y: iy - pad, w: iw + 2 * pad, h: ih + 2 * pad, rectRadius: 0.08,
      fill: { color: C.background1 }, line: { color: C.accent1, width: 1.25 }, shadow: shadow(), objectName: "frame" });
  }
  slide.addImage({ path: file, x: ix, y: iy, w: iw, h: ih, altText: o.alt || path.basename(file) });
  if (o.caption) {
    slide.addText(o.caption, { x, y: iy + ih + pad + 0.06, w, h: 0.35, fontSize: 12, color: C.accent4,
      align: "center", margin: 0, isTextBox: true });
  }
  return { x: ix, y: iy, w: iw, h: ih };
}

function critter(slide, name, x, y, w) {
  const f = CRIT + "/" + name + ".png";
  const s = pngSize(f);
  slide.addImage({ path: f, x, y, w, h: w * s.h / s.w, altText: name });
}

// 가로 흐름: 상자 + 화살표
function flow(slide, C, steps, x, y, w, h, o = {}) {
  const n = steps.length, gap = o.gap || 0.35;
  const bw = (w - gap * (n - 1)) / n;
  steps.forEach((s, i) => {
    const bx = x + i * (bw + gap);
    const hi = o.highlight && o.highlight.includes(i);
    slide.addShape("roundRect", { x: bx, y, w: bw, h, rectRadius: 0.1,
      fill: { color: hi ? C.accent2 : C.background1 }, line: { color: C.accent1, width: 1.25 }, objectName: "step" });
    slide.addText(s, { x: bx + 0.06, y, w: bw - 0.12, h, fontSize: o.size || 14, bold: !!o.bold, color: C.text1,
      align: "center", valign: "middle", margin: 0, isTextBox: true });
    if (i < n - 1) {
      slide.addShape("rightArrow", { x: bx + bw + 0.06, y: y + h / 2 - 0.12, w: gap - 0.12, h: 0.24,
        fill: { color: C.accent1 }, line: { color: C.accent1, width: 0 } });
    }
  });
}

function code(slide, C, s, x, y, w, h, size = 14) {
  slide.addShape("roundRect", { x, y, w, h, rectRadius: 0.08, fill: { color: C.text1 }, line: { color: C.text1, width: 0 } });
  slide.addText(s, { x: x + 0.2, y, w: w - 0.4, h, fontSize: size, fontFace: "Consolas", color: C.background1,
    valign: "middle", margin: 0, isTextBox: true });
}

module.exports = { HEX, THEME, BOOK1, BOOK2, B1, B2, CRIT, loadApplyTheme, outPath, makeDeck, card, numBadge, text, bullets, stat, shot, critter, flow, code, pngSize };
