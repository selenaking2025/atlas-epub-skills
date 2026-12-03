import json
import tempfile
import unittest
from pathlib import Path
from translation_skill.models import TranslationConfig
from translation_skill.pipeline import translate_file, plan_archive


class ResumeIdentityTests(unittest.TestCase):
    def test_source_and_translation_settings_invalidate_existing_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            source, output = Path(tmp) / "input.md", Path(tmp) / "output.md"
            source.write_text("# Source\n\nVersion one")
            config = TranslationConfig(target_lang="zh-CN")
            self.assertEqual(translate_file(source, output, config).status, "translated")
            self.assertEqual(translate_file(source, output, config).status, "skipped")
            for field, value in [("target_lang", "ja"), ("glossary", {"Source": "原文"}), ("model", "new-model")]:
                setattr(config, field, value)
                self.assertEqual(translate_file(source, output, config).status, "translated")
            source.write_text("# Source\n\nVersion two")
            self.assertEqual(translate_file(source, output, config).status, "translated")
            self.assertIn("Version two", output.read_text())

    def test_manifest_is_authoritative_even_when_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "content").mkdir()
            for name in ["current.md", "old.md"]:
                (root / "content" / name).write_text("# Content")
            (root / "manifest.json").write_text(json.dumps({"output_contract": "atlas-content-archive-v1", "articles": [{"content_path": "content/current.md"}]}))
            plan = plan_archive(root)
            self.assertEqual(plan["documents"], 1)
            self.assertEqual(plan["source_contract"], "atlas-content-archive-v1")
            (root / "manifest.json").write_text(json.dumps({"articles": []}))
            self.assertEqual(plan_archive(root)["documents"], 0)
