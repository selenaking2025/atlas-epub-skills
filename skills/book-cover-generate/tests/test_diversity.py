import unittest
from book_cover_skill.models import BookBrief
from book_cover_skill.style_library import get_style
from book_cover_skill.concept_planner import plan_concepts
from book_cover_skill.diversity_guard import diversity_report


class DiversityTest(unittest.TestCase):
    def test_concepts_are_distinct(self):
        brief = BookBrief(title="时间的灰烬", genre="sci-fi", language="zh-CN", keywords=["时间", "文明"])
        style = get_style("atmospheric-sci-fi")
        concepts = plan_concepts(brief, style, count=3)
        report = diversity_report(concepts)
        self.assertEqual(len(concepts), 3)
        self.assertTrue(report["passed"])
        self.assertEqual(report["unique_fingerprints"], 3)


if __name__ == "__main__":
    unittest.main()
