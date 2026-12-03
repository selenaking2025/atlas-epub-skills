import unittest

from url_markdown_skill.extractors.article import ArticleExtractor
from url_markdown_skill.models import ExtractionOptions, FetchResult


class ExtractorTests(unittest.TestCase):
    def test_prefers_article_body(self):
        html = """
        <html><body>
          <nav>nav nav nav</nav>
          <article><h1>Title</h1><p>Main paragraph with useful content.</p><p>Another useful paragraph.</p></article>
          <footer>footer</footer>
        </body></html>
        """
        result = FetchResult("https://example.com/a", "https://example.com/a", 200, {"Content-Type": "text/html"}, html)
        extracted = ArticleExtractor(ExtractionOptions(min_text_chars=20)).extract(result)
        self.assertIn("Main paragraph", extracted.text)
        self.assertNotIn("footer", extracted.text)
        self.assertEqual(extracted.metadata.title, "Title")

    def test_selector_override(self):
        html = "<html><body><div class='content'><h1>Selected</h1><p>Selected body text.</p></div></body></html>"
        result = FetchResult("https://example.com/a", "https://example.com/a", 200, {}, html)
        extracted = ArticleExtractor(ExtractionOptions(selector=".content")).extract(result)
        self.assertEqual(extracted.extraction_mode, "selector")
        self.assertIn("Selected body", extracted.text)


if __name__ == "__main__":
    unittest.main()
