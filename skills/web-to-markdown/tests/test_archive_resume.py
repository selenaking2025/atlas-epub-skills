import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from url_markdown_skill.models import ArchiveOptions, ArticleInput, FetchOptions, OutputOptions
from url_markdown_skill.pipeline import ArchivePipeline
from url_markdown_skill.validators.quality import QualityValidator


class ArchiveResumeTests(unittest.TestCase):
    def test_repeat_resume_and_update_preserve_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            html = root / "article.html"
            html.write_text("<article><h1>Title</h1><p>Original paragraph.</p></article>")
            options = ArchiveOptions(fetch=FetchOptions(allow_file_urls=True, delay=0), output=OutputOptions(root / "archive"))
            pipeline = ArchivePipeline(options)
            first = pipeline.archive([ArticleInput(html.as_uri()), ArticleInput(html.as_uri())])
            with patch.object(pipeline, "_fetch", side_effect=AssertionError("resume must not fetch")):
                second = pipeline.archive([ArticleInput(html.as_uri())])
            self.assertEqual(len(second.articles), 1)
            self.assertEqual(first.articles[0].content_path, second.articles[0].content_path)
            html.write_text("<article><h1>Changed title</h1><p>Updated paragraph.</p></article>")
            options.output.mode = "update"
            updated = pipeline.archive([ArticleInput(html.as_uri())])
            self.assertEqual(first.articles[0].article_id, updated.articles[0].article_id)
            self.assertIn("Updated paragraph", (options.output.output_dir / updated.articles[0].content_path).read_text())
            self.assertEqual(len(list((options.output.output_dir / "content").glob("*.md"))), 1)
            self.assertTrue(list((options.output.output_dir / ".history").rglob("*.md")))
            options.output.mode = "new"
            with self.assertRaises(ValueError):
                pipeline.archive([ArticleInput(html.as_uri())])

    def test_empty_or_failed_archive_does_not_pass_quality(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "manifest.json").write_text(json.dumps({"articles": [], "failed": [{"error": "offline"}]}))
            self.assertFalse(QualityValidator().validate_archive(root)["passed"])
