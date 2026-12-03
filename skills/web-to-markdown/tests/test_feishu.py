import unittest

from url_markdown_skill.fetchers.feishu import (
    build_document_html,
    is_feishu_url,
    _render_list_run,
)


class FeishuDetectTests(unittest.TestCase):
    def test_detects_wiki_and_docx(self):
        self.assertTrue(is_feishu_url("https://example.feishu.cn/wiki/SampleWikiToken123"))
        self.assertTrue(is_feishu_url("https://example.feishu.cn/docx/AbCdEf"))
        self.assertTrue(is_feishu_url("https://team.larksuite.com/docs/xyz"))
        self.assertTrue(is_feishu_url("https://team.larkoffice.com/sheets/xyz"))

    def test_rejects_non_feishu(self):
        self.assertFalse(is_feishu_url("https://example.com/wiki/abc"))
        self.assertFalse(is_feishu_url("https://feishu.cn/"))  # no doc path segment
        self.assertFalse(is_feishu_url("https://notfeishu.cn.evil.com/wiki/x"))
        self.assertFalse(is_feishu_url("not a url"))

    def test_rejects_feishu_homepage_and_app_paths(self):
        self.assertFalse(is_feishu_url("https://example.feishu.cn/"))
        self.assertFalse(is_feishu_url("https://example.feishu.cn/drive/home"))


class BuildDocumentHtmlTests(unittest.TestCase):
    def test_orders_by_y_and_drops_title_block(self):
        blocks = [
            {"id": "c", "kind": "text", "y": 300, "html": "third"},
            {"id": "a", "kind": "title", "y": 0, "html": "ignored title block"},
            {"id": "b", "kind": "heading", "level": 2, "y": 100, "html": "Section"},
        ]
        html = build_document_html(blocks, title="Doc Title")
        self.assertNotIn("ignored title block", html)
        self.assertIn("<h1>Doc Title</h1>", html)
        self.assertIn("<h2>Section</h2>", html)
        # ordering: H1 then H2(section) then paragraph(third)
        self.assertLess(html.index("Section"), html.index("third"))

    def test_groups_consecutive_bullets_into_single_list(self):
        blocks = [
            {"id": "1", "kind": "bullet", "y": 10, "depth": 0, "html": "one"},
            {"id": "2", "kind": "bullet", "y": 20, "depth": 0, "html": "two"},
            {"id": "3", "kind": "text", "y": 30, "html": "para"},
        ]
        html = build_document_html(blocks)
        self.assertEqual(html.count("<ul>"), 1)
        self.assertEqual(html.count("</ul>"), 1)
        self.assertEqual(html.count("<li>"), 2)
        self.assertIn("<p>para</p>", html)

    def test_nested_list_depth(self):
        items = [
            {"kind": "bullet", "depth": 0, "html": "a"},
            {"kind": "bullet", "depth": 1, "html": "a.1"},
            {"kind": "bullet", "depth": 0, "html": "b"},
        ]
        html = _render_list_run(items)
        # one outer ul with a nested ul that gets closed before "b"
        self.assertEqual(html.count("<ul>"), 2)
        self.assertEqual(html.count("</ul>"), 2)
        self.assertLess(html.index("a.1"), html.index("</ul>"))

    def test_ordered_and_unordered_are_separate_lists(self):
        items = [
            {"kind": "ordered", "depth": 0, "html": "1"},
            {"kind": "bullet", "depth": 0, "html": "dot"},
        ]
        html = _render_list_run(items)
        self.assertIn("<ol>", html)
        self.assertIn("<ul>", html)

    def test_code_block_is_escaped_not_inline_formatted(self):
        blocks = [{"id": "1", "kind": "code", "y": 0, "code": "if a < b: return '<x>'", "lang": "python"}]
        html = build_document_html(blocks)
        self.assertIn('<pre><code class="language-python">', html)
        self.assertIn("&lt;x&gt;", html)
        self.assertIn("a &lt; b", html)

    def test_table_html_passthrough(self):
        blocks = [{"id": "1", "kind": "table", "y": 0, "html": "<table><tr><th>H</th></tr></table>"}]
        html = build_document_html(blocks)
        self.assertIn("<table><tr><th>H</th></tr></table>", html)

    def test_divider(self):
        html = build_document_html([{"id": "2", "kind": "divider", "y": 10}])
        self.assertIn("<hr>", html)

    def test_data_uri_image_emitted_but_remote_src_becomes_placeholder(self):
        # A non-data Feishu src (blob:/auth CDN) is unusable as a plain link, so
        # it must degrade to a placeholder rather than a broken <img>.
        remote = build_document_html([{"id": "1", "kind": "image", "y": 0, "src": "https://x/y.png", "alt": "pic"}])
        self.assertNotIn("<img", remote)
        self.assertIn("[图片: pic]", remote)
        # With --download-images the src is a base64 data URI -> real <img> that
        # AssetManager later extracts to a file.
        data = build_document_html([{"id": "1", "kind": "image", "y": 0, "src": "data:image/png;base64,AAAA", "alt": "pic"}])
        self.assertIn('<img src="data:image/png;base64,AAAA" alt="pic">', data)

    def test_image_placeholder_without_alt(self):
        html = build_document_html([{"id": "1", "kind": "image", "y": 0, "src": "blob:xyz"}])
        self.assertIn("[图片]", html)
        self.assertNotIn("<img", html)

    def test_todo_checkbox_prefix(self):
        items = [
            {"kind": "todo", "depth": 0, "html": "done", "checked": True},
            {"kind": "todo", "depth": 0, "html": "todo", "checked": False},
        ]
        html = _render_list_run(items)
        self.assertIn("<li>[x] done</li>", html)
        self.assertIn("<li>[ ] todo</li>", html)


if __name__ == "__main__":
    unittest.main()
