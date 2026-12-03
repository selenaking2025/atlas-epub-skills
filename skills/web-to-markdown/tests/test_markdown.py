import unittest

from url_markdown_skill.markdown import html_to_markdown
from url_markdown_skill.models import ExtractionOptions


class MarkdownTests(unittest.TestCase):
    def test_converts_relative_links(self):
        md = html_to_markdown("<article><p><a href='/x'>Link</a></p></article>", "https://example.com/a", "Title", ExtractionOptions())
        self.assertIn("# Title", md)
        self.assertIn("https://example.com/x", md)


if __name__ == "__main__":
    unittest.main()
