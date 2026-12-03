import tempfile
import unittest
import zipfile
from pathlib import Path
from epub_publish_skill.manuscript import load_manuscript
from epub_publish_skill.epub_writer import chapter_body, write_epub
from epub_publish_skill.assets import AssetRegistry
from epub_publish_skill.models import Chapter
from epub_publish_skill.validators.epub_validator import validate_epub

ROOT = Path(__file__).resolve().parents[1]


class EpubWriterTest(unittest.TestCase):
    def test_write_epub(self):
        manuscript = load_manuscript(ROOT / 'examples/manuscript/example-book.json')
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'book.epub'
            result = write_epub(manuscript, out)
            self.assertTrue(out.exists())
            self.assertGreater(result.page_count, 1)
            validation = validate_epub(out)
            self.assertTrue(validation.passed, validation.to_dict())
            with zipfile.ZipFile(out) as zf:
                names = zf.namelist()
                self.assertIn('OPS/content.opf', names)
                self.assertIn('OPS/nav.xhtml', names)
                self.assertIn('OPS/text/contents.xhtml', names)
                contents = zf.read('OPS/text/contents.xhtml').decode('utf-8')
                self.assertIn('目录', contents)
                self.assertIn('第1章 为什么要标准化归档', contents)
                opf = zf.read('OPS/content.opf').decode('utf-8')
                self.assertLess(opf.index('idref="contents"'), opf.index('idref="chapter-001"'))

    def test_chapter_body_deduplicates_title_heading(self):
        assets = AssetRegistry()
        chapter = Chapter(title='前言', markdown='# 前言\n\n这是正式前言。')

        body = chapter_body(chapter, chapter.title, assets)

        self.assertEqual(body.count('<h1>前言</h1>'), 1)
        self.assertIn('这是正式前言。', body)


if __name__ == '__main__':
    unittest.main()
