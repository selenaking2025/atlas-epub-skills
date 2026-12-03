import tempfile
import unittest
from pathlib import Path

from translation_skill.validators.quality import validate_archive, validate_markdown_translation


class ValidatorTests(unittest.TestCase):
    def test_markdown_warning_for_placeholder(self):
        warnings = validate_markdown_translation("Body", "@@ATLAS_TRANSLATION_PROTECTED_0@@")
        self.assertIn("protected_placeholder_leaked", warnings)

    def test_archive_validation(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "content").mkdir()
            (root / "content" / "a.md").write_text("# Hello\n", encoding="utf-8")
            (root / "manifest.json").write_text("{}", encoding="utf-8")
            report = validate_archive(root)
            self.assertTrue(report["passed"])


if __name__ == "__main__":
    unittest.main()
