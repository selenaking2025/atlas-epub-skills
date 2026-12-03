import unittest

from url_markdown_skill.utils import safe_filename, count_words


class UtilsTests(unittest.TestCase):
    def test_safe_filename(self):
        self.assertEqual(safe_filename('A/B: C?', number=1), '001-A-B-C.md')

    def test_count_words_mixed(self):
        self.assertGreaterEqual(count_words('Hello world 中文测试'), 6)


if __name__ == "__main__":
    unittest.main()
