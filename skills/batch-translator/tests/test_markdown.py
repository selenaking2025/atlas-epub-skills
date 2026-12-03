import unittest

from translation_skill.markdown import protect_markdown, restore_markdown, split_chunks, has_balanced_code_fences


class MarkdownTests(unittest.TestCase):
    def test_protect_restore(self):
        source = "Here is `code` and https://example.com.\n\n```python\nprint('x')\n```"
        protected = protect_markdown(source)
        self.assertIn("@@ATLAS_TRANSLATION_PROTECTED_", protected.text)
        restored = restore_markdown(protected.text, protected.placeholders)
        self.assertEqual(restored, source)

    def test_split_chunks(self):
        chunks = split_chunks("a\n\n" * 20, max_chars=10)
        self.assertGreater(len(chunks), 1)

    def test_code_fences(self):
        self.assertTrue(has_balanced_code_fences("```\na\n```"))
        self.assertFalse(has_balanced_code_fences("```\na"))


if __name__ == "__main__":
    unittest.main()
