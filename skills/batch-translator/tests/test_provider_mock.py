import unittest

from translation_skill.models import TranslationConfig
from translation_skill.prompts import build_chunk_prompt
from translation_skill.providers.mock_provider import MockProvider


class MockProviderTests(unittest.TestCase):
    def test_mock_provider_translates_markdown(self):
        config = TranslationConfig(target_lang="简体中文")
        prompt = build_chunk_prompt(chunk="# Hello\n\nWorld", config=config)
        output = MockProvider().translate(prompt)
        self.assertIn("# [简体中文] Hello", output)
        self.assertIn("[简体中文] World", output)


if __name__ == "__main__":
    unittest.main()
