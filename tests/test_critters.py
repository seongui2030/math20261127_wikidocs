"""tools/critters.py: 하찮은 귀여움 동물 부품(투명 PNG) 테스트.

    python -m unittest discover -s tests
"""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from PIL import Image  # noqa: E402

import critters as C  # noqa: E402


class BezierTest(unittest.TestCase):
    def test_ends_are_first_and_last_control_points(self):
        pts = C.bezier((0, 0), (10, 40), (50, 40), (60, 0), n=12)
        self.assertEqual(len(pts), 13)
        self.assertEqual(pts[0], (0, 0))
        self.assertEqual(pts[-1], (60, 0))

    def test_straight_control_points_give_straight_line(self):
        pts = C.bezier((0, 0), (10, 10), (20, 20), (30, 30), n=6)
        for x, y in pts:
            self.assertAlmostEqual(x, y)

    def test_midpoint_formula(self):
        # t=0.5 이면 (P0 + 3P1 + 3P2 + P3) / 8
        mid = C.bezier((0, 0), (8, 16), (24, 16), (32, 0), n=2)[1]
        self.assertAlmostEqual(mid[0], (0 + 24 + 72 + 32) / 8)
        self.assertAlmostEqual(mid[1], (0 + 48 + 48 + 0) / 8)

    def test_ellipse_is_closed_and_close_to_radius(self):
        pts = C.ellipse(100, 100, 50, 30)
        self.assertAlmostEqual(pts[0][0], pts[-1][0])
        self.assertAlmostEqual(pts[0][1], pts[-1][1])
        for x, y in pts:                                   # 베지어 원 근사의 오차는 0.03% 안팎
            r = ((x - 100) / 50) ** 2 + ((y - 100) / 30) ** 2
            self.assertAlmostEqual(r, 1.0, delta=0.01)


class RegistryTest(unittest.TestCase):
    def test_three_creatures_with_moods(self):
        self.assertEqual({k: v.mood for k, v in C.ANIMALS.items()},
                         {"hamster": "멍함", "cat": "억울함", "bear": "귀찮음"})

    def test_unknown_name_is_clear_error(self):
        with self.assertRaises(KeyError) as cm:
            C.part("dragon", 200)
        self.assertIn("hamster", str(cm.exception))        # 고를 수 있는 이름을 알려 줌


class PartTest(unittest.TestCase):
    def test_part_is_transparent_rgba_of_given_width(self):
        for name, a in C.ANIMALS.items():
            im = C.part(name, 240)
            self.assertEqual(im.mode, "RGBA", name)
            self.assertEqual(im.width, 240, name)
            self.assertEqual(im.height, round(240 * a.box[1] / a.box[0]), name)
            for xy in ((0, 0), (im.width - 1, 0), (0, im.height - 1), (im.width - 1, im.height - 1)):
                self.assertEqual(im.getpixel(xy)[3], 0, f"{name} 모서리 {xy} 가 투명해야 함")
            alpha = im.getchannel("A")
            self.assertGreater(sum(1 for v in alpha.getdata() if v == 255), im.width * im.height // 10, name)

    def test_part_uses_blue_pen_and_cream_body(self):
        im = C.part("hamster", 240)
        colors = {px[:3] for px in im.getdata() if px[3] == 255}
        self.assertIn(C.PEN, colors)
        self.assertIn(C.FILL, colors)

    def test_same_input_same_picture(self):
        for name in C.ANIMALS:
            self.assertEqual(C.part(name, 200).tobytes(), C.part(name, 200).tobytes(), name)

    def test_different_creatures_differ(self):
        self.assertNotEqual(C.part("hamster", 200).tobytes(), C.part("cat", 200).tobytes())


class FilesTest(unittest.TestCase):
    def test_save_parts_writes_one_png_per_creature(self):
        with tempfile.TemporaryDirectory() as d:
            paths = C.save_parts(Path(d), 240)
            self.assertEqual(sorted(p.name for p in paths), ["bear.png", "cat.png", "hamster.png"])
            for p in paths:
                with Image.open(p) as im:
                    self.assertEqual(im.mode, "RGBA")
                    self.assertEqual(im.width, 240)

    def test_sheet_shows_all_creatures(self):
        im = C.sheet(200)
        self.assertEqual(im.mode, "RGB")
        self.assertGreaterEqual(im.width, 200 * len(C.ANIMALS))


if __name__ == "__main__":
    unittest.main()
