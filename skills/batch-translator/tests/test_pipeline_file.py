import tempfile
import unittest
from pathlib import Path

from translation_skill.models import TranslationConfig
from translation_skill.pipeline import translate_file


class PipelineFileTests(unittest.TestCase):
    def test_translate_file(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            src = root / "source.md"
            dst = root / "out.md"
            src.write_text("---\ntitle: Hello\nsource_url: https://example.com\n---\n\n# Hello\n\nBody", encoding="utf-8")
            result = translate_file(src, dst, TranslationConfig(target_lang="简体中文", provider="mock", overwrite=True))
            self.assertEqual(result.status, "translated")
            text = dst.read_text(encoding="utf-8")
            self.assertIn("translated_language: 简体中文", text)
            self.assertIn("source_url: https://example.com", text)
            self.assertNotIn("@@ATLAS_TRANSLATION_PROTECTED_", text)


if __name__ == "__main__":
    unittest.main()
