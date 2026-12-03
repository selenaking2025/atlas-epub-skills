import unittest

from translation_skill.frontmatter import parse_scalar_frontmatter, split_frontmatter, join_frontmatter, update_frontmatter


class FrontmatterTests(unittest.TestCase):
    def test_split_and_parse(self):
        text = "---\ntitle: Hello\nsource_url: https://example.com\n---\n\n# Body\n"
        fm, body = split_frontmatter(text)
        self.assertIn("# Body", body)
        data = parse_scalar_frontmatter(fm)
        self.assertEqual(data["title"], "Hello")
        self.assertEqual(data["source_url"], "https://example.com")

    def test_update_frontmatter(self):
        fm = "title: Hello\nsource_url: https://example.com"
        updated = update_frontmatter(fm, {"translated_language": "简体中文", "title": "Hello"})
        self.assertIn("translated_language: 简体中文", updated)
        self.assertIn("source_url: https://example.com", updated)
        self.assertTrue(join_frontmatter(updated, "Body").startswith("---"))


if __name__ == "__main__":
    unittest.main()
