import shutil
import tempfile
import unittest
from pathlib import Path
from book_cover_skill.models import BookBrief
from book_cover_skill.pipeline import generate_covers, write_style_recommendations


class PipelineMockTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="bcg-ai-native-"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_recommend_and_generate_mock(self):
        brief = BookBrief(title="时间的灰烬", subtitle="一部关于记忆与文明的小说", author="林远", genre="sci-fi", language="zh-CN")
        rec = write_style_recommendations(brief, self.tmp / "rec")
        self.assertTrue((self.tmp / "rec" / "style-options.md").exists())
        self.assertGreaterEqual(len(rec["recommendations"]), 1)
        report = generate_covers(brief, self.tmp / "gen", "atmospheric-sci-fi", concepts_count=2, provider_name="mock")
        self.assertEqual(report["contract"], "atlas-book-cover-ai-native-v1")
        self.assertEqual(len(report["results"]), 2)
        for result in report["results"]:
            self.assertTrue(Path(result["image_path"]).exists())


if __name__ == "__main__":
    unittest.main()
