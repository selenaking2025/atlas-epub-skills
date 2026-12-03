import unittest
from book_cover_skill.models import BookBrief
from book_cover_skill.style_selector import recommend_styles
from book_cover_skill.style_library import STYLE_LIBRARY


class StyleSelectorTest(unittest.TestCase):
    def test_sci_fi_recommends_sci_fi_or_symbolic(self):
        brief = BookBrief(title="时间的灰烬", genre="sci-fi", language="zh-CN", synopsis="文明、宇宙、记忆")
        recs = recommend_styles(brief)
        ids = [r.style_id for r in recs]
        self.assertEqual(len(ids), 4)
        self.assertTrue(any("sci-fi" in x or "symbolic" in x for x in ids))

    def test_curated_book_cover_style_catalog(self):
        expected = {
            "symbolic-poster",
            "minimal-geometric",
            "screenprint-vintage",
            "editorial-literary",
            "bold-nonfiction",
            "atmospheric-sci-fi",
            "dark-thriller",
            "cultural-poster",
            "classic-book",
        }
        self.assertEqual(set(STYLE_LIBRARY.keys()), expected)


if __name__ == "__main__":
    unittest.main()
