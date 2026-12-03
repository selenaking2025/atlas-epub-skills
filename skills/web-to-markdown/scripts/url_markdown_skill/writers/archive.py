from __future__ import annotations

from pathlib import Path
import hashlib
import json
import shutil
import uuid
from urllib.parse import urldefrag

from ..frontmatter import add_frontmatter
from ..models import ArticleOutput, ArchiveManifest, PageMetadata
from ..utils import count_words, ensure_unique_path, reading_time_minutes, safe_filename, write_json, write_text


def article_identity(url: str) -> str:
    return hashlib.sha256(urldefrag(url)[0].encode()).hexdigest()[:20]


class ArchiveWriter:
    def __init__(self, output_dir: Path, project: str, overwrite: bool = False, mode: str = "resume"):
        self.output_dir = output_dir
        self.project = project
        self.overwrite = overwrite
        self.mode = "update" if overwrite else mode
        if self.mode not in {"new", "resume", "update"}:
            raise ValueError("Invalid archive mode")
        manifest_path = output_dir / "manifest.json"
        if self.mode == "new" and output_dir.exists() and any(p.name != ".archive.lock" for p in output_dir.iterdir()):
            raise ValueError("New archive requires an empty output directory")
        data = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
        self.previous = {article_identity(a["source_url"]): a for a in data.get("articles", [])}
        self.content_dir = output_dir / "content"
        self.assets_dir = output_dir / "assets"
        self.metadata_dir = output_dir / "metadata"
        self.raw_dir = output_dir / "raw"
        self.reports_dir = output_dir / "reports"
        for directory in [self.content_dir, self.assets_dir, self.metadata_dir, self.reports_dir]:
            directory.mkdir(parents=True, exist_ok=True)

    def existing_article(self, url: str):
        row = self.previous.get(article_identity(url))
        if not row or self.mode != "resume":
            return None
        content = self.output_dir / row["content_path"]
        content.resolve().relative_to(self.output_dir.resolve())
        if not content.is_file() or not content.stat().st_size:
            return None
        if not (self.output_dir / row.get("metadata_path", "")).is_file():
            return None
        import re
        for link in re.findall(r"!\[[^\]]*\]\(([^)]+)\)", content.read_text(encoding="utf-8")):
            if not link.startswith(("http:", "https:", "data:")) and not (content.parent / link.strip("<>")).is_file():
                return None
        digest = hashlib.sha256(content.read_bytes()).hexdigest()
        if row.get("source_sha256") and row["source_sha256"] != digest:
            raise ValueError("Archived content was edited; use update or a new directory after reviewing it")
        return ArticleOutput(**{k: v for k, v in row.items() if k in ArticleOutput.__dataclass_fields__})

    def article_assets_dir(self, number: int) -> tuple[Path, str]:
        rel_prefix = f"../assets/{number:03d}"
        return self.assets_dir / f"{number:03d}", rel_prefix

    def write_article(
        self,
        number: int,
        markdown: str,
        metadata: PageMetadata,
        images_downloaded: int = 0,
        images_failed: int = 0,
        raw_html: str | None = None,
        warnings: list[str] | None = None,
    ) -> ArticleOutput:
        words = count_words(markdown)
        minutes = reading_time_minutes(words)
        title = metadata.title or f"Article {number:03d}"
        filename = safe_filename(title, number=number)
        identity = article_identity(metadata.source_url)
        previous = self.previous.get(identity)
        if previous:
            content_path = self.output_dir / previous["content_path"]
            metadata_path = self.output_dir / previous["metadata_path"]
            for source in [content_path, metadata_path]:
                source.resolve().relative_to(self.output_dir.resolve())
            history = self.output_dir / ".history" / identity / uuid.uuid4().hex
            history.mkdir(parents=True)
            for source in [content_path, metadata_path]:
                if source.exists():
                    shutil.copy2(source, history / source.name)
        else:
            content_path = ensure_unique_path(self.content_dir / filename, overwrite=False)
            metadata_path = self.metadata_dir / (content_path.stem + ".json")
        frontmatter = metadata.to_frontmatter(words, minutes, images_downloaded, images_failed)
        write_text(content_path, add_frontmatter(markdown, frontmatter))
        write_json(metadata_path, {**frontmatter, "status_code": metadata.status_code, "content_type_header": metadata.content_type_header})
        raw_path = None
        if raw_html is not None:
            self.raw_dir.mkdir(parents=True, exist_ok=True)
            raw_file = ensure_unique_path(self.raw_dir / filename.replace(".md", ".html"), overwrite=self.overwrite)
            write_text(raw_file, raw_html)
            raw_path = str(raw_file.relative_to(self.output_dir))
        return ArticleOutput(
            number=number,
            title=title,
            source_url=metadata.source_url,
            content_path=str(content_path.relative_to(self.output_dir)),
            metadata_path=str(metadata_path.relative_to(self.output_dir)),
            raw_path=raw_path,
            word_count=words,
            reading_time_minutes=minutes,
            images_downloaded=images_downloaded,
            images_failed=images_failed,
            warnings=warnings or [],
            article_id=identity,
            source_sha256=hashlib.sha256(content_path.read_bytes()).hexdigest(),
        )

    def write_manifest(self, manifest: ArchiveManifest) -> None:
        merged = dict(self.previous)
        merged.update({article_identity(a.source_url): a.to_dict() for a in manifest.articles})
        manifest.articles = [ArticleOutput(**{k: v for k, v in a.items() if k in ArticleOutput.__dataclass_fields__}) for a in merged.values()]
        manifest.articles.sort(key=lambda a: a.number)
        write_json(self.output_dir / "manifest.json", manifest.to_dict())
        self.write_index(manifest)

    def write_index(self, manifest: ArchiveManifest) -> None:
        lines = [f"# {manifest.project}", "", f"Generated: {manifest.generated_at}", "", "## Articles", ""]
        for article in manifest.articles:
            lines.append(f"{article.number}. [{article.title}]({article.content_path}) — {article.word_count} words")
        if manifest.failed:
            lines.extend(["", "## Failed", ""])
            for item in manifest.failed:
                lines.append(f"- {item.get('url')}: {item.get('error')}")
        write_text(self.output_dir / "index.md", "\n".join(lines).rstrip() + "\n")
