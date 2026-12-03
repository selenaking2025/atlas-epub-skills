import json
import tempfile
import unittest
from pathlib import Path

from translation_skill.models import TranslationConfig
from translation_skill.pipeline import plan_archive, translate_archive


class ArchiveTests(unittest.TestCase):
    def make_archive(self, root: Path):
        (root / "content").mkdir(parents=True)
        (root / "metadata").mkdir(parents=True)
        (root / "content" / "001.md").write_text(
            "---\ntitle: Hello\nsource_url: https://example.com\n---\n\n# Hello\n\nBody",
            encoding="utf-8",
        )
        (root / "metadata" / "001.json").write_text(json.dumps({"title": "Hello"}), encoding="utf-8")
        (root / "manifest.json").write_text(json.dumps({"schema": "atlas-content-archive-v1"}), encoding="utf-8")

    def test_plan_and_translate_archive(self):
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "src"
            out = Path(td) / "out"
            self.make_archive(src)
            plan = plan_archive(src)
            self.assertEqual(plan["documents"], 1)
            result = translate_archive(src, out, TranslationConfig(target_lang="简体中文", provider="mock", overwrite=True))
            self.assertTrue((out / "manifest.json").exists())
            self.assertTrue((out / "content" / "001.md").exists())
            self.assertTrue(result["quality"]["passed"])


if __name__ == "__main__":
    unittest.main()
