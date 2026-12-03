import unittest
from pathlib import Path
from epub_publish_skill.archive import archive_to_manuscript, discover_markdown_files, load_archive_manifest
from epub_publish_skill.validators.archive_validator import validate_archive

ROOT = Path(__file__).resolve().parents[1]


class ArchiveTest(unittest.TestCase):
    def test_validate_archive(self):
        result = validate_archive(ROOT / 'examples/archive')
        self.assertTrue(result.passed)
        self.assertEqual(result.metrics['documents'], 2)

    def test_archive_to_manuscript(self):
        manuscript = archive_to_manuscript(ROOT / 'examples/archive', title='Book', author='Author')
        self.assertEqual(manuscript.metadata.title, 'Book')
        self.assertEqual(len(manuscript.chapters), 2)
        self.assertIn('Source:', manuscript.chapters[0].markdown)


if __name__ == '__main__':
    unittest.main()
