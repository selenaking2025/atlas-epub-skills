import unittest
from bs4 import BeautifulSoup

from url_markdown_skill.extractors.metadata import extract_metadata


class MetadataTests(unittest.TestCase):
    def test_extracts_common_metadata(self):
        html = """
        <html lang="en"><head>
          <meta property="og:title" content="OG Title">
          <meta name="author" content="Jane Doe">
          <meta property="article:published_time" content="2026-04-28">
          <meta property="og:site_name" content="Example Site">
          <meta name="description" content="Description">
          <link rel="canonical" href="https://example.com/canonical">
        </head><body><article><p>x</p></article></body></html>
        """
        meta = extract_metadata(BeautifulSoup(html, "lxml"), "https://example.com/a", "https://example.com/a", 200, "text/html")
        self.assertEqual(meta.title, "OG Title")
        self.assertEqual(meta.author, "Jane Doe")
        self.assertEqual(meta.canonical_url, "https://example.com/canonical")
        self.assertEqual(meta.site_name, "Example Site")


if __name__ == "__main__":
    unittest.main()
