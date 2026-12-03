import tempfile
import unittest
from pathlib import Path

from url_markdown_skill.models import ArchiveOptions, ArticleInput, FetchOptions, OutputOptions
from url_markdown_skill.pipeline import ArchivePipeline


class ParallelPipelineTests(unittest.TestCase):
    def test_parallel_archive_preserves_manifest_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            articles = []
            for index in range(1, 4):
                html = tmp_path / f"article-{index}.html"
                html.write_text(
                    f"<html><body><article><h1>Article {index}</h1>"
                    f"<p>This local test article {index} has enough body text for a useful conversion.</p>"
                    f"<p>It produces markdown and should keep archive ordering stable.</p>"
                    f"</article></body></html>",
                    encoding="utf-8",
                )
                articles.append(ArticleInput(url=html.as_uri(), order=index))
            output = tmp_path / "out"
            options = ArchiveOptions(
                fetch=FetchOptions(allow_file_urls=True, delay=0, article_workers=3),
                output=OutputOptions(output_dir=output, project="parallel-test"),
            )
            manifest = ArchivePipeline(options).archive(articles)
            self.assertEqual([article.number for article in manifest.articles], [1, 2, 3])
            self.assertEqual(len(manifest.failed), 0)
            self.assertTrue((output / "manifest.json").exists())


if __name__ == "__main__":
    unittest.main()
