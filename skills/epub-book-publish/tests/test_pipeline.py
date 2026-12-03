import tempfile
import unittest
from pathlib import Path
from epub_publish_skill.pipeline import publish_archive, publish_manuscript

ROOT = Path(__file__).resolve().parents[1]


class PipelineTest(unittest.TestCase):
    def test_publish_manuscript(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = publish_manuscript(
                ROOT / 'examples/manuscript/example-book.json',
                output=Path(tmp) / 'book.epub',
                output_dir=Path(tmp) / 'package',
            )
            self.assertTrue(result.epub_path.exists())
            self.assertTrue(result.publish_report_path.exists())
            self.assertTrue(result.passed)

    def test_publish_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = publish_archive(
                ROOT / 'examples/archive',
                title='Archive Book',
                author='Author',
                output=Path(tmp) / 'archive.epub',
                output_dir=Path(tmp) / 'package',
                auto_preface=True,
            )
            self.assertTrue(result.epub_path.exists())
            self.assertTrue(result.manuscript_path.exists())
            self.assertTrue(result.passed)


if __name__ == '__main__':
    unittest.main()
