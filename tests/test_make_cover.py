"""tools/make_cover.py: 동물 부품·QR 을 얹는 add_extras 테스트.

옵션을 주지 않으면 지금 표지를 한 점도 바꾸지 않는 것이 첫 약속이다.
QR 테스트는 qrcode(만들기)·zxing-cpp(다시 읽기)가 없으면 건너뛴다: pip install qrcode zxing-cpp
"""
import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from PIL import Image  # noqa: E402

import critters  # noqa: E402
import make_cover as M  # noqa: E402

HAS_QR = importlib.util.find_spec("qrcode") is not None
HAS_READER = importlib.util.find_spec("zxingcpp") is not None
URL = "https://example.test/book/12345"


def intersects(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


class CoverTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.parts = Path(cls.tmp.name) / "critters"
        critters.save_parts(cls.parts)
        cls.boxes = {}
        cls.base = M.make(1, cls.boxes)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    # --- 약속 1: 옵션이 없으면 그대로
    def test_no_options_changes_nothing(self):
        out, placed = M.add_extras(self.base.copy(), self.boxes)
        self.assertEqual(out.tobytes(), self.base.tobytes())
        self.assertEqual(placed, {})

    def test_text_boxes_are_recorded(self):
        self.assertEqual(set(self.boxes), {"label", "title", "sub1", "sub2", "school"})   # 부제는 줄마다
        for name, (x1, y1, x2, y2) in self.boxes.items():
            self.assertTrue(0 <= x1 < x2 <= M.W and 0 <= y1 < y2 <= M.H, name)

    # --- 약속 2: 동물은 글자를 가리지 않는다
    def test_critters_are_placed_without_covering_text(self):
        out, placed = M.add_extras(self.base.copy(), self.boxes, critters_dir=self.parts)
        self.assertEqual(set(placed), set(critters.ANIMALS))
        self.assertNotEqual(out.tobytes(), self.base.tobytes())
        for name, box in placed.items():
            self.assertTrue(0 <= box[0] < box[2] <= M.W and 0 <= box[1] < box[3] <= M.H, name)
            for tname, tbox in self.boxes.items():
                self.assertFalse(intersects(box, tbox), f"{name} 가 {tname} 글자를 가림")

    def test_missing_part_is_clear_error(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(SystemExit) as cm:
                M.add_extras(self.base.copy(), self.boxes, critters_dir=Path(d))
            self.assertIn("critters.py --parts", str(cm.exception))

    # --- 약속 3: QR 은 코드로 만들고 다시 읽힌다
    @unittest.skipUnless(HAS_QR, "qrcode 없음")
    def test_qr_is_big_enough_and_covers_nothing(self):
        out, placed = M.add_extras(self.base.copy(), self.boxes, critters_dir=self.parts, qr=URL)
        q = placed["qr"]
        self.assertGreaterEqual(q[2] - q[0], 140)
        self.assertTrue(0 <= q[0] < q[2] <= M.W and 0 <= q[1] < q[3] <= M.H)
        for name, box in list(self.boxes.items()) + [(n, b) for n, b in placed.items() if n != "qr"]:
            self.assertFalse(intersects(q, box), f"QR 이 {name} 와 겹침")

    @unittest.skipUnless(HAS_QR and HAS_READER, "qrcode 또는 zxing-cpp 없음")
    def test_qr_reads_back_on_full_cover(self):
        out, _ = M.add_extras(self.base.copy(), self.boxes, critters_dir=self.parts, qr=URL)
        self.assertEqual(M.read_qr(out), [URL])

    @unittest.skipUnless(HAS_QR, "qrcode 없음")
    def test_qr_without_critters(self):
        out, placed = M.add_extras(self.base.copy(), self.boxes, qr=URL)
        self.assertEqual(set(placed), {"qr"})

    # --- 명령
    @unittest.skipUnless(HAS_QR, "qrcode 없음")
    def test_main_writes_cover_and_thumbnail(self):
        with tempfile.TemporaryDirectory() as d:
            out, prev = Path(d) / "cover-v2.png", Path(d) / "small.png"
            M.main(["--book", "1", "--out", str(out), "--preview", str(prev),
                    "--critters", str(self.parts), "--qr", URL])
            with Image.open(out) as im:
                self.assertEqual(im.size, (M.W, M.H))
            with Image.open(prev) as im:
                self.assertEqual(im.size, (154, 200))

    # --- 약속 4: 책마다 자리 표가 따로 있고, 동물끼리도 겹치지 않는다
    def test_book1_places_unchanged(self):
        self.assertEqual(M.PLACES_BY_BOOK[1], {"cat": (500, 206, 128), "hamster": (676, 206, 112),
                                               "bear": (520, 1008, 190)})

    def test_book2_critters_cover_no_text(self):
        boxes2 = {}
        base2 = M.make(2, boxes2)
        out, placed = M.add_extras(base2, boxes2, critters_dir=self.parts, places=M.PLACES_BY_BOOK[2])
        self.assertEqual(set(placed), set(critters.ANIMALS))
        for name, box in placed.items():
            self.assertTrue(0 <= box[0] < box[2] <= M.W and 0 <= box[1] < box[3] <= M.H, name)
            for tname, tbox in boxes2.items():
                self.assertFalse(intersects(box, tbox), f"2권 {name} 가 {tname} 글자를 가림")

    def test_critters_do_not_overlap_each_other(self):
        for book, places in M.PLACES_BY_BOOK.items():
            out, placed = M.add_extras(self.base.copy(), {}, critters_dir=self.parts, places=places)
            names = sorted(placed)
            for i, a in enumerate(names):
                for b in names[i + 1:]:
                    self.assertFalse(intersects(placed[a], placed[b]), f"{book}권 {a}·{b} 겹침")

    def test_main_book2_with_critters(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "cover-v2.png"
            M.main(["--book", "2", "--out", str(out), "--critters", str(self.parts)])
            self.assertTrue(out.exists())

    def test_main_without_new_options_still_works(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "cover.png"
            M.main(["--book", "2", "--out", str(out)])
            self.assertTrue(out.exists())


if __name__ == "__main__":
    unittest.main()
