import unittest
from pathlib import Path
from epub_publish_skill.planner import plan_from_archive, plan_from_manuscript
from epub_publish_skill.manuscript import load_manuscript

ROOT = Path(__file__).resolve().parents[1]


class PlannerTest(unittest.TestCase):
    def test_plan_archive(self):
        plan = plan_from_archive(ROOT / 'examples/archive', title='Plan Book', author='Author')
        self.assertEqual(plan['document_count'], 2)
        self.assertEqual(plan['title'], 'Plan Book')

    def test_plan_manuscript(self):
        manuscript = load_manuscript(ROOT / 'examples/manuscript/example-book.json')
        plan = plan_from_manuscript(manuscript)
        self.assertGreater(plan['chapter_count'], 1)


if __name__ == '__main__':
    unittest.main()
