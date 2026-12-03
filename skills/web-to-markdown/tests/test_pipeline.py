import tempfile
import unittest
from pathlib import Path

from url_markdown_skill.models import ArchiveOptions, ArticleInput, FetchOptions, OutputOptions
from url_markdown_skill.pipeline import ArchivePipeline


class PipelineTests(unittest.TestCase):
    def test_archives_local_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            html = tmp_path / "article.html"
            html.write_text("<html><body><article><h1>Local Title</h1><p>This local test article has enough text for a useful conversion.</p><p>It produces markdown and a manifest.</p></article></body></html>", encoding="utf-8")
            output = tmp_path / "out"
            options = ArchiveOptions(
                fetch=FetchOptions(allow_file_urls=True, delay=0),
                output=OutputOptions(output_dir=output, project="test"),
            )
            manifest = ArchivePipeline(options).archive([ArticleInput(url=html.as_uri())])
            self.assertEqual(len(manifest.articles), 1)
            self.assertTrue((output / "manifest.json").exists())
            self.assertTrue((output / manifest.articles[0].content_path).exists())


if __name__ == "__main__":
    unittest.main()
