import unittest
from epub_publish_skill.frontmatter import split_frontmatter


class FrontmatterTest(unittest.TestCase):
    def test_split_frontmatter(self):
        fm, body = split_frontmatter('---\ntitle: Hello\n---\n# Body\n')
        self.assertEqual(fm['title'], 'Hello')
        self.assertIn('# Body', body)


if __name__ == '__main__':
    unittest.main()
