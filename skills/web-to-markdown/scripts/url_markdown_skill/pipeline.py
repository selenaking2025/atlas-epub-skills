from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib.parse import urlparse

from .assets import AssetManager
from .extractors.article import ArticleExtractor
from .fetchers.feishu import FeishuFetcher, is_feishu_url
from .fetchers.file import FileFetcher
from .fetchers.http import HttpFetcher
from .markdown import html_to_markdown
from .models import ArchiveManifest, ArchiveOptions, ArticleInput, ExtractedArticle, PageMetadata
from .utils import slugify
from .validators.quality import QualityValidator
from .writers.archive import ArchiveWriter, article_identity


class ArchivePipeline:
    def __init__(self, options: ArchiveOptions):
        if options.output is None:
            raise ValueError("ArchiveOptions.output is required")
        self.options = options

    def archive(self, articles: list[ArticleInput]) -> ArchiveManifest:
        output = self.options.output
        assert output is not None
        output.output_dir.mkdir(parents=True, exist_ok=True)
        lock = output.output_dir / ".archive.lock"
        try:
            lock.mkdir()
        except FileExistsError:
            raise ValueError("Archive is already being written; inspect .archive.lock before retrying")
        try:
            return self._archive(articles)
        finally:
            lock.rmdir()

    def _archive(self, articles: list[ArticleInput]) -> ArchiveManifest:
        output = self.options.output
        assert output is not None
        project = output.project or self._infer_project(articles, output.output_dir)
        if not articles:
            raise ValueError("No articles requested")
        writer = ArchiveWriter(output.output_dir, project=project, overwrite=output.overwrite, mode=output.mode)
        manifest = ArchiveManifest(project=project)
        unique = {article_identity(item.url): item for item in articles}
        next_number = max([a["number"] for a in writer.previous.values()] or [0]) + 1
        numbered = []
        for position, (identity, item) in enumerate(unique.items(), 1):
            previous = writer.previous.get(identity)
            number = previous["number"] if previous else next_number
            if not previous:
                next_number += 1
            numbered.append((position, number, item))
        workers = self._effective_article_workers(len(numbered))

        if workers <= 1:
            for position, number, item in numbered:
                try:
                    manifest.articles.append(self._archive_one(item, number, writer))
                except Exception as exc:  # noqa: BLE001
                    manifest.failed.append({"number": number, "url": item.url, "title": item.title, "error": str(exc)})
                if self.options.fetch.delay > 0 and position < len(numbered):
                    time.sleep(self.options.fetch.delay)
        else:
            with ThreadPoolExecutor(max_workers=workers, thread_name_prefix="url-md-article") as executor:
                future_to_item = {}
                for submit_index, (position, number, item) in enumerate(numbered, 1):
                    future = executor.submit(self._archive_one, item, number, writer)
                    future_to_item[future] = (number, item)
                    # Keep a small gap between submissions so a batch job does not
                    # fire hundreds of requests at one host in the same millisecond.
                    if self.options.fetch.delay > 0 and submit_index < len(numbered):
                        time.sleep(self.options.fetch.delay)
                for future in as_completed(future_to_item):
                    number, item = future_to_item[future]
                    try:
                        manifest.articles.append(future.result())
                    except Exception as exc:  # noqa: BLE001
                        manifest.failed.append({"number": number, "url": item.url, "title": item.title, "error": str(exc)})

        manifest.articles.sort(key=lambda article: article.number)
        manifest.failed.sort(key=lambda item: item.get("number", 0))
        writer.write_manifest(manifest)
        QualityValidator().validate_archive(output.output_dir)
        return manifest

    def _archive_one(self, item: ArticleInput, number: int, writer: ArchiveWriter):
        existing = writer.existing_article(item.url)
        if existing:
            return existing
        if is_feishu_url(item.url):
            fetch_result, extracted = self._fetch_feishu(item)
        else:
            fetch_result = self._fetch(item.url)
            extractor = ArticleExtractor(self.options.extraction)
            extracted = extractor.extract(fetch_result, title_override=item.title)
        md = html_to_markdown(extracted.html, fetch_result.final_url, extracted.metadata.title, self.options.extraction)
        article_assets_dir, rel_prefix = writer.article_assets_dir(number)
        asset_manager = AssetManager(self.options.assets, self.options.fetch)
        asset_result = asset_manager.process_markdown(md, fetch_result.final_url, article_assets_dir, rel_prefix)
        raw_html = fetch_result.text if self.options.output and self.options.output.save_raw else None
        return writer.write_article(
            number=number,
            markdown=asset_result.markdown,
            metadata=extracted.metadata,
            images_downloaded=asset_result.images_downloaded,
            images_failed=asset_result.images_failed,
            raw_html=raw_html,
            warnings=extracted.quality_hints,
        )

    def _fetch_feishu(self, item: ArticleInput):
        """Capture a Feishu/Lark doc via web-cli, bypassing readability extraction.

        The Feishu fetcher already returns clean semantic HTML, so we build the
        ExtractedArticle directly instead of running the article extractor (which
        would discard our reconstructed structure).
        """
        fetch_result = FeishuFetcher(
            self.options.fetch,
            download_images=self.options.assets.download_images,
            image_max_mb=self.options.assets.image_max_size_mb,
        ).fetch(item.url)
        title = item.title or fetch_result.headers.get("x-feishu-title", "") or ""
        block_count = fetch_result.headers.get("x-feishu-blocks", "0")
        metadata = PageMetadata(
            title=title,
            source_url=item.url,
            canonical_url=fetch_result.final_url or item.url,
            site_name="Feishu",
            content_type="feishu-doc",
            extraction_mode="feishu",
            status_code=fetch_result.status_code,
            content_type_header=fetch_result.headers.get("content-type", ""),
        )
        hints: list[str] = []
        if block_count in ("0", "", None):
            hints.append("feishu: no blocks captured (login required or empty document?)")
        extracted = ExtractedArticle(
            html=fetch_result.text,
            text="",
            metadata=metadata,
            extraction_mode="feishu",
            quality_hints=hints,
        )
        return fetch_result, extracted

    def _fetch(self, url: str):
        if urlparse(url).scheme == "file":
            if not self.options.fetch.allow_file_urls:
                raise ValueError("file:// URLs require --allow-file-urls")
            return FileFetcher().fetch(url)
        return HttpFetcher(self.options.fetch).fetch(url)

    def _effective_article_workers(self, article_count: int) -> int:
        requested = max(1, int(self.options.fetch.article_workers or 1))
        if article_count <= 1:
            return 1
        return min(requested, article_count)

    @staticmethod
    def _infer_project(articles: list[ArticleInput], output_dir: Path) -> str:
        if len(articles) == 1:
            parsed = urlparse(articles[0].url)
            if articles[0].title:
                return slugify(articles[0].title)
            if parsed.netloc:
                return slugify(parsed.netloc + " " + Path(parsed.path).stem)
        return slugify(output_dir.name or "url-markdown-archive")
