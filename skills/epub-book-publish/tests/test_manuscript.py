import unittest
from pathlib import Path
from epub_publish_skill.manuscript import load_manuscript
from epub_publish_skill.validators.manuscript_validator import validate_manuscript

ROOT = Path(__file__).resolve().parents[1]


class ManuscriptTest(unittest.TestCase):
    def test_load_example(self):
        manuscript = load_manuscript(ROOT / 'examples/manuscript/example-book.json')
        self.assertEqual(manuscript.metadata.title, '把内容发布成电子书')
        self.assertGreater(len(manuscript.all_chapters()), 1)

    def test_validate_example(self):
        manuscript = load_manuscript(ROOT / 'examples/manuscript/example-book.json')
        result = validate_manuscript(manuscript)
        self.assertTrue(result.passed)


if __name__ == '__main__':
    unittest.main()
