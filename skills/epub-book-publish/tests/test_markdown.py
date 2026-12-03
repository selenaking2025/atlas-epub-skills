import unittest
from epub_publish_skill.markdown import markdown_to_html_fragment, strip_title_heading, estimate_word_count


class MarkdownTest(unittest.TestCase):
    def test_markdown_to_html(self):
        html = markdown_to_html_fragment('## Heading\n\nText with **bold**.')
        self.assertIn('Heading', html)
        self.assertIn('bold', html)

    def test_strip_title_heading(self):
        text = strip_title_heading('# My Title\n\nBody', 'My Title')
        self.assertNotIn('# My Title', text)
        self.assertIn('Body', text)

    def test_estimate_word_count(self):
        self.assertGreaterEqual(estimate_word_count('中文 text'), 3)


if __name__ == '__main__':
    unittest.main()
