"""slides/src: 교사 연수 PowerPoint 생성기 점검.

다른 PC·다른 드라이브에서도 돌아가도록 절대 경로가 없어야 하고,
슬라이드에 넣는 그림 파일은 모두 실제로 있어야 한다.
2권 그림은 1권 저장소 옆의 2권 저장소(또는 BOOK2_DIR)에서 찾고, 없으면 건너뛴다.
"""
import os
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "slides" / "src"
BOOK2 = Path(os.environ.get("BOOK2_DIR", ROOT.parent / "math20261127_wikidocs_handon"))


def sources():
    return {p.name: p.read_text(encoding="utf-8") for p in sorted(SRC.glob("*.js"))}


class SlidesSrcTest(unittest.TestCase):
    def test_sources_exist(self):
        self.assertEqual({"common.js", "deck1.js", "deck2.js"} - set(sources()), set())

    def test_no_absolute_paths(self):
        bad = re.compile(r"(?<![A-Za-z])[A-Za-z]:[\\/]|/Users/|\\Users\\")
        for name, text in sources().items():
            for i, line in enumerate(text.splitlines(), 1):
                self.assertIsNone(bad.search(line), f"{name}:{i} 절대 경로: {line.strip()}")

    def test_book1_images_exist(self):
        text = sources()["deck1.js"]
        names = re.findall(r'B1 \+ "/([^"]+)"', text)
        self.assertGreater(len(names), 3)
        for n in names:
            self.assertTrue((ROOT / "assets" / n).is_file(), f"1권 assets/{n} 없음")
        for c in re.findall(r'K\.critter\(s, "([a-z]+)"', text):
            self.assertTrue((ROOT / "assets" / "critters" / f"{c}.png").is_file(), c)

    @unittest.skipUnless(BOOK2.is_dir(), "2권 저장소가 옆에 없음 (BOOK2_DIR 로 지정 가능)")
    def test_book2_images_exist(self):
        names = re.findall(r'A\("([^"]+)"\)', sources()["deck2.js"])
        self.assertGreater(len(names), 15)
        names += re.findall(r'B2 \+ "/([^"]+)"', sources()["deck1.js"])  # 1권 슬라이드에 쓰는 2권 화면
        for n in names:
            self.assertTrue((BOOK2 / "assets" / n).is_file(), f"2권 assets/{n} 없음")

    def test_package_and_ignore(self):
        pkg = (SRC / "package.json").read_text(encoding="utf-8")
        self.assertIn('"pptxgenjs"', pkg)
        ignore = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
        self.assertIn("slides/src/node_modules/", ignore)
        self.assertIn("~$*", ignore)  # PowerPoint 가 열려 있을 때 생기는 잠금 파일


if __name__ == "__main__":
    unittest.main()
