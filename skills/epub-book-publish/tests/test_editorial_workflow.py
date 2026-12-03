import tempfile
from pathlib import Path
import unittest

from epub_publish_skill.archive import archive_to_manuscript
from epub_publish_skill.manuscript import load_manuscript
from epub_publish_skill.pipeline import publish_archive

ROOT = Path(__file__).resolve().parents[1]


class EditorialWorkflowTest(unittest.TestCase):
    def test_chronological_toc_keeps_flat_chapters(self):
        manuscript = archive_to_manuscript(ROOT / 'examples/archive', toc_mode='chronological')
        self.assertEqual(manuscript.metadata.toc_mode, 'chronological')
        self.assertEqual(len(manuscript.chapters), 2)
        self.assertEqual(len(manuscript.parts), 0)

    def test_logical_toc_groups_into_parts(self):
        manuscript = archive_to_manuscript(ROOT / 'examples/archive', toc_mode='logical')
        self.assertEqual(manuscript.metadata.toc_mode, 'logical')
        self.assertEqual(len(manuscript.chapters), 0)
        self.assertGreaterEqual(len(manuscript.parts), 1)
        self.assertEqual(sum(len(part.chapters) for part in manuscript.parts), 2)

    def test_publish_archive_writes_editable_preface_and_reloads_user_edit(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td)
            result = publish_archive(
                ROOT / 'examples/archive',
                output_dir=out,
                title='可编辑前言测试',
                author='Atlas Skills',
                toc_mode='logical',
                preface_mode='professional',
            )
            preface_path = out / 'front-matter' / 'preface.md'
            self.assertTrue(preface_path.exists())
            self.assertIn('可编辑前言测试', preface_path.read_text(encoding='utf-8'))
            preface_path.write_text('# 前言\n\n这是用户修改后的正式前言。\n', encoding='utf-8')
            loaded = load_manuscript(result.manuscript_path)
            self.assertIn('用户修改后的正式前言', loaded.preface.markdown)


if __name__ == '__main__':
    unittest.main()
