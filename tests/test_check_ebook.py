"""tools/check_ebook.py 의 W4(코드 글꼴에 없는 글자)·W5(다른 쪽 .md 링크)·W6([[쪽 제목]] 불일치) 테스트.
위키독스 PDF 의 코드 글꼴(SourceCodePro)에는 원문자(①~⑩)·℃·∛·∠·★·☆·⏭ 가 없어 빈 네모로 나온다(2026-12-16 v2 PDF).
본문 글꼴(DejaVuSans)에는 있으므로 본문의 원문자는 문제가 아니다.
실행: python -m unittest tests.test_check_ebook
"""
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parent.parent / "tools" / "check_ebook.py"


def run(page_text, toc=None):
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / "tools").mkdir()
        (root / "pages").mkdir()
        shutil.copy(TOOL, root / "tools" / "check_ebook.py")
        (root / "pages" / "01-a.md").write_text(page_text, encoding="utf-8")
        if toc is not None:
            (root / "TOC.md").write_text(toc, encoding="utf-8")
        p = subprocess.run([sys.executable, str(root / "tools" / "check_ebook.py")],
                           capture_output=True, text=True, encoding="utf-8")
        return p.stdout


class CodeGlyphTest(unittest.TestCase):
    def test_circled_digit_in_code_block(self):
        out = run("## 절\n\n```python\nC = \"①②③\"\n```\n")
        self.assertIn("W4 01-a.md:4", out)

    def test_symbol_in_inline_code(self):
        out = run("## 절\n\n단위 `7℃` 는 뺍니다.\n")
        self.assertIn("W4 01-a.md:3", out)

    def test_prose_circled_digit_is_fine(self):
        out = run("## 절\n\n정답은 ③ 입니다. 이스케이프 `\"\\u2462\"` 는 괜찮습니다.\n")
        self.assertNotIn("W4", out)
        self.assertIn("문제 없음", out)


class PageLinkTest(unittest.TestCase):
    """W5: 다른 쪽으로 가는 상대 .md 링크. 위키독스 전자책에서는 끊어진다(2026-12-19 v3 PDF·EPUB, 1권 76·2권 52)."""

    def test_md_link_in_prose(self):
        out = run("## 절\n\n- [01-1. 만드는 앱](01-1-what-we-build.md)\n")
        self.assertIn("W5 01-a.md:3", out)

    def test_md_link_with_anchor(self):
        out = run("## 절\n\n자세한 것은 [02-1](02-1-pipeline.md#흐름) 을 봅니다.\n")
        self.assertIn("W5 01-a.md:3", out)

    def test_web_link_image_and_code_are_fine(self):
        out = run("## 절\n\n[README](https://github.com/a/b/blob/main/README.md) 를 봅니다.\n"
                  "예시 `[a](b.md)` 는 코드입니다.\n\n```markdown\n- [01-1](01-1-x.md)\n```\n")
        self.assertNotIn("W5", out)
        self.assertIn("문제 없음", out)



TOC = "# 목차\n\n- [01-1. 이 책으로 만드는 앱](pages/01-a.md)\n"


class WikiLinkTest(unittest.TestCase):
    """W6: [[쪽 제목]] 은 위키독스 웹·전자책 모두 책 안 링크가 된다(2026-12-20 2권 v5 EPUB 확인).
    제목이 TOC 쪽 제목과 한 글자라도 다르면 링크가 안 되므로 TOC 와 맞춘다."""

    def test_unknown_title(self):
        out = run("## 절\n\n- [[01-1. 이 책으로 만드는 앱!]]\n", TOC)
        self.assertIn("W6 01-a.md:3", out)

    def test_page_number_or_file_name_is_not_a_title(self):
        out = run("## 절\n\n- [[517461]]\n- [[01-1-x]]\n", TOC)
        self.assertIn("W6 01-a.md:3", out)
        self.assertIn("W6 01-a.md:4", out)

    def test_exact_title_and_code_are_fine(self):
        out = run("## 절\n\n- [[01-1. 이 책으로 만드는 앱]]\n예시 `[[아무 제목]]` 은 코드입니다.\n\n"
                  "```markdown\n[[아무 제목]]\n```\n", TOC)
        self.assertNotIn("W6", out)
        self.assertIn("문제 없음", out)


if __name__ == "__main__":
    unittest.main()
