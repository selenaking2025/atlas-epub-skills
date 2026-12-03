import unittest

from url_markdown_skill.extractors.links import LinkDiscoverer


class LinkTests(unittest.TestCase):
    def test_discovers_same_domain_unique_links(self):
        html = """
        <a href="/a">A</a><a href="/a#frag">A again</a>
        <a href="https://other.com/b">B</a><a href="/c">C</a>
        """
        links = LinkDiscoverer().discover(html, "https://example.com/index", same_domain=True)
        self.assertEqual([x.url for x in links], ["https://example.com/a", "https://example.com/c"])


if __name__ == "__main__":
    unittest.main()
