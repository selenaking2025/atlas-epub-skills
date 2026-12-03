from __future__ import annotations

from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import OUTPUT_CONTRACT, SKILL_ID


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


@dataclass
class FetchOptions:
    timeout: int = 30
    retry: int = 2
    delay: float = 0.3
    user_agent: str = (
        "Mozilla/5.0 (compatible; AtlasWebToMarkdown/1.0; +https://github.com/selenaking2025/atlas-epub-skills)"
    )
    max_bytes: int = 20 * 1024 * 1024
    allow_private_net: bool = False
    allow_file_urls: bool = False
    article_workers: int = 1


@dataclass
class ExtractionOptions:
    mode: str = "auto"
    selector: str | None = None
    body_width: int = 0
    ignore_images: bool = False
    ignore_links: bool = False
    min_text_chars: int = 500


@dataclass
class AssetOptions:
    download_images: bool = False
    image_timeout: int = 15
    image_max_size_mb: int = 10
    image_retry: int = 2
    image_workers: int = 4


@dataclass
class OutputOptions:
    output_dir: Path
    project: str | None = None
    save_raw: bool = False
    overwrite: bool = False
    mode: str = "resume"


@dataclass
class ArchiveOptions:
    fetch: FetchOptions = field(default_factory=FetchOptions)
    extraction: ExtractionOptions = field(default_factory=ExtractionOptions)
    assets: AssetOptions = field(default_factory=AssetOptions)
    output: OutputOptions | None = None


@dataclass
class ArticleInput:
    url: str
    title: str | None = None
    order: int | None = None


@dataclass
class PageMetadata:
    title: str = ""
    source_url: str = ""
    canonical_url: str = ""
    author: str = ""
    published_at: str = ""
    captured_at: str = field(default_factory=utc_now_iso)
    language: str = ""
    site_name: str = ""
    description: str = ""
    content_type: str = "article"
    extraction_mode: str = "auto"
    selector: str = ""
    status_code: int | None = None
    content_type_header: str = ""

    def to_frontmatter(self, word_count: int, reading_time_minutes: int, images_downloaded: int, images_failed: int) -> dict[str, Any]:
        return {
            "title": self.title,
            "source_url": self.source_url,
            "canonical_url": self.canonical_url or self.source_url,
            "author": self.author,
            "published_at": self.published_at,
            "captured_at": self.captured_at,
            "language": self.language,
            "site_name": self.site_name,
            "description": self.description,
            "content_type": self.content_type,
            "word_count": word_count,
            "reading_time_minutes": reading_time_minutes,
            "assets": {
                "images_downloaded": images_downloaded,
                "images_failed": images_failed,
            },
            "pipeline": {
                "skill": SKILL_ID,
                "output_contract": OUTPUT_CONTRACT,
                "extraction_mode": self.extraction_mode,
                "selector": self.selector,
            },
        }


@dataclass
class FetchResult:
    url: str
    final_url: str
    status_code: int
    headers: dict[str, str]
    text: str


@dataclass
class ExtractedArticle:
    html: str
    text: str
    metadata: PageMetadata
    extraction_mode: str
    quality_hints: list[str] = field(default_factory=list)


@dataclass
class AssetResult:
    markdown: str
    images_downloaded: int = 0
    images_failed: int = 0
    assets: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class ArticleOutput:
    number: int
    title: str
    source_url: str
    content_path: str
    metadata_path: str
    raw_path: str | None
    word_count: int
    reading_time_minutes: int
    images_downloaded: int
    images_failed: int
    warnings: list[str] = field(default_factory=list)
    error: str | None = None
    article_id: str = ""
    source_sha256: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ArchiveManifest:
    project: str
    output_contract: str = OUTPUT_CONTRACT
    generated_at: str = field(default_factory=utc_now_iso)
    articles: list[ArticleOutput] = field(default_factory=list)
    failed: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["articles"] = [a.to_dict() for a in self.articles]
        return data
