"""tools/gamma_rounds.py 테스트: Gamma 10장 회차 원고 점검과 Google Slides 병합 스크립트 만들기."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import gamma_rounds as G  # noqa: E402

NODE = shutil.which("node")


def card(title, bullets=3, memo=True):
    lines = [f"## {title}"] + [f"- 항목 {i}" for i in range(bullets)]
    if memo:
        lines.append("(발표자 메모) 화면에 넣지 않는 줄입니다. " + "가" * 300)
    return "\n".join(lines)


def round_text(n, size=10):
    return "\n\n---\n\n".join(card(f"{n}회차 카드 {i}") for i in range(1, size + 1)) + "\n"


def write_rounds(folder: Path, ns, size=10):
    folder.mkdir(parents=True, exist_ok=True)
    for n in ns:
        (folder / f"round-{n}.md").write_text(round_text(n, size), encoding="utf-8")


class SplitTest(unittest.TestCase):
    def test_split_on_separator_lines_only(self):
        text = "## 가\n| a | b |\n|---|---|\n| 1 | 2 |\n\n---\n\n## 나\n- x\n"
        cards = G.split_cards(text)
        self.assertEqual(len(cards), 2)
        self.assertIn("|---|---|", cards[0])           # 표 머리줄은 구분선이 아님

    def test_title_strips_marks(self):
        self.assertEqual(G.title_of("## 01 **준비물**과 `저장소`\n- a"), "01 준비물과 저장소")
        self.assertEqual(G.title_of("# 수학 비서 1권\n부제"), "수학 비서 1권")
        self.assertEqual(G.title_of("- 제목 없음"), "")


class RoundCheckTest(unittest.TestCase):
    def test_ten_cards_pass(self):
        self.assertEqual(G.check_round(1, G.split_cards(round_text(1))), [])

    def test_wrong_count(self):
        probs = G.check_round(2, G.split_cards(round_text(2, 9)))
        self.assertTrue(any("9장" in p for p in probs), probs)

    def test_missing_title(self):
        cards = G.split_cards(round_text(1))
        cards[3] = "- 제목이 없는 카드"
        self.assertTrue(any("4번째" in p and "제목" in p for p in G.check_round(1, cards)))

    def test_too_many_bullets(self):
        cards = G.split_cards(round_text(1))
        cards[0] = card("많음", bullets=6)
        self.assertTrue(any("글머리 6줄" in p for p in G.check_round(1, cards)))

    def test_memo_lines_do_not_count(self):
        cards = G.split_cards(round_text(1))             # 메모가 300자 넘어도 통과
        self.assertEqual(G.check_round(1, cards), [])

    def test_screen_text_too_long(self):
        cards = G.split_cards(round_text(1))
        cards[5] = "## 긴 카드\n" + "나" * (G.MAX_SCREEN_CHARS + 1)
        self.assertTrue(any("글자" in p for p in G.check_round(1, cards)))


class AllRoundsTest(unittest.TestCase):
    def test_duplicate_title_across_rounds(self):
        with tempfile.TemporaryDirectory() as d:
            write_rounds(Path(d), [1, 2])
            t = (Path(d) / "round-2.md").read_text(encoding="utf-8").replace("2회차 카드 1", "1회차 카드 1")
            (Path(d) / "round-2.md").write_text(t, encoding="utf-8")
            probs, _ = G.check_all(Path(d))
            self.assertTrue(any("겹침" in p for p in probs), probs)

    def test_gap_in_rounds(self):
        with tempfile.TemporaryDirectory() as d:
            write_rounds(Path(d), [1, 3])
            probs, _ = G.check_all(Path(d))
            self.assertTrue(any("2회차" in p for p in probs), probs)

    def test_partial_rounds_ok(self):
        with tempfile.TemporaryDirectory() as d:
            write_rounds(Path(d), [1, 2])
            probs, titles = G.check_all(Path(d))
            self.assertEqual(probs, [])
            self.assertEqual(len(titles), 20)


class BuildTest(unittest.TestCase):
    def test_instructions_per_round(self):
        with tempfile.TemporaryDirectory() as d:
            write_rounds(Path(d), [1, 2])
            self.assertEqual(G.build(Path(d), base="기본 지시문"), 0)
            t = (Path(d) / "round-2-instructions.txt").read_text(encoding="utf-8")
            self.assertTrue(t.startswith("기본 지시문"))
            self.assertIn("2회차(11~20장)", t)
            self.assertFalse((Path(d) / "merge.gs").exists())    # 다섯 회차가 다 있어야 만듦

    def test_merge_script_when_all_rounds(self):
        with tempfile.TemporaryDirectory() as d:
            write_rounds(Path(d), range(1, 6))
            self.assertEqual(G.build(Path(d), base="기본"), 0)
            gs = (Path(d) / "merge.gs").read_text(encoding="utf-8")
            line = next(l for l in gs.split("\n") if l.startswith("const TITLES = "))
            titles = json.loads(line[len("const TITLES = "):].rstrip(";"))
            self.assertEqual(len(titles), 50)
            self.assertEqual(titles[0], "1회차 카드 1")
            self.assertEqual(titles[49], "5회차 카드 10")
            self.assertIn("const ROUND_IDS = ['', '', '', '', ''];", gs)

    def test_build_refuses_bad_round(self):
        with tempfile.TemporaryDirectory() as d:
            write_rounds(Path(d), [1])
            (Path(d) / "round-2.md").write_text(round_text(2, 11), encoding="utf-8")
            self.assertEqual(G.build(Path(d), base="기본"), 1)
            self.assertFalse((Path(d) / "round-2-instructions.txt").exists())


@unittest.skipUnless(NODE, "node 없음")
class MergeScriptTest(unittest.TestCase):
    """merge.gs 를 node 에서 가짜 SlidesApp 으로 돌려 본다."""

    HARNESS = r"""
const fs = require('fs');
const [gsPath, mode] = process.argv.slice(2);
const decks = {};
function mkSlide(text) { return { text, getShapes() { return [{ getText: () => ({ asString: () => text }) }]; },
                                  remove() { this.removed = true; } }; }
function mkDeck(id, texts) { const d = { id, slides: texts.map(mkSlide),
  getSlides() { return this.slides.filter(s => !s.removed); },
  appendSlide(s, mode) { if (mode !== 'NOT_LINKED') throw new Error('mode'); this.slides.push(mkSlide(s.text)); },
  getUrl() { return 'https://docs.example.test/' + id; } }; decks[id] = d; return d; }
global.SlidesApp = { SlideLinkingMode: { NOT_LINKED: 'NOT_LINKED' },
  create(name) { return mkDeck('new', ['']); }, openById(id) { if (!decks[id]) throw new Error('없는 id ' + id); return decks[id]; } };
const logs = []; global.Logger = { log: (s) => logs.push(String(s)) };
let src = fs.readFileSync(gsPath, 'utf8');
const T = JSON.parse(src.match(/^const TITLES = (.*);$/m)[1]);
for (let r = 0; r < 5; r++) {
  let texts = T.slice(r * 10, r * 10 + 10).map(t => t + '\n본문');
  if (mode === 'swap' && r === 1) texts = T.slice(20, 30).map(t => t + '\n본문');
  if (mode === 'nine' && r === 4) texts = texts.slice(0, 9);
  mkDeck('id' + r, texts);
}
src = src.replace("const ROUND_IDS = ['', '', '', '', ''];",
  "const ROUND_IDS = ['https://docs.google.com/presentation/d/id0/edit', 'id1', 'id2', 'id3', 'id4'];");
try { eval(src + '\nmergeRounds();'); console.log(JSON.stringify({ ok: true, n: decks['new'].getSlides().length, logs })); }
catch (e) { console.log(JSON.stringify({ ok: false, error: e.message })); }
"""

    def run_mode(self, mode):
        with tempfile.TemporaryDirectory() as d:
            write_rounds(Path(d), range(1, 6))
            G.build(Path(d), base="기본")
            h = Path(d) / "harness.js"
            h.write_text(self.HARNESS, encoding="utf-8")
            r = subprocess.run([NODE, str(h), str(Path(d) / "merge.gs"), mode],
                               capture_output=True, text=True, encoding="utf-8")
            return json.loads(r.stdout.strip().split("\n")[-1])

    def test_merges_fifty_in_order(self):
        out = self.run_mode("ok")
        self.assertTrue(out["ok"], out)
        self.assertEqual(out["n"], 50)                   # 빈 첫 장은 지워짐
        self.assertIn("50장, 순서·제목 모두 같음", "\n".join(out["logs"]))

    def test_reports_wrong_order(self):
        out = self.run_mode("swap")
        self.assertTrue(out["ok"], out)
        self.assertIn("11장 제목이 다름", "\n".join(out["logs"]))

    def test_stops_on_short_round(self):
        out = self.run_mode("nine")
        self.assertFalse(out["ok"])
        self.assertIn("5회차가 9장", out["error"])


class CliTest(unittest.TestCase):
    def test_cli_exit_code(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "round-1.md").write_text(round_text(1, 8), encoding="utf-8")
            r = subprocess.run([sys.executable, str(ROOT / "tools" / "gamma_rounds.py"), "--dir", d],
                               capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(r.returncode, 1)
            self.assertIn("8장", r.stdout)


if __name__ == "__main__":
    unittest.main()
