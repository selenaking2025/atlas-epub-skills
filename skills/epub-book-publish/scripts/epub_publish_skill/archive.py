from __future__ import annotations

from pathlib import Path
from typing import Any

from .frontmatter import split_frontmatter
from .markdown import extract_first_heading, normalize_markdown, strip_title_heading
from .models import BookManuscript, BookMetadata, Chapter
from .preface_generator import generate_professional_preface
from .toc_builder import build_toc_structure, normalize_toc_mode
from .utils import first_non_empty, read_json, slugify


def load_archive_manifest(archive_dir: Path | str) -> dict[str, Any]:
    base = Path(archive_dir).expanduser().resolve()
    manifest_path = base / "manifest.json"
    if not manifest_path.exists():
        raise FileNotFoundError(f"Archive manifest not found: {manifest_path}")
    return read_json(manifest_path)


def detect_archive_contract(manifest: dict[str, Any]) -> str:
    for key in ("output_contract", "contract", "schema", "archive_contract"):
        if isinstance(manifest.get(key), str) and manifest[key].strip():
            return manifest[key].strip()
    pipeline = manifest.get("pipeline")
    if isinstance(pipeline, dict):
        for key in ("output_contract", "contract"):
            if isinstance(pipeline.get(key), str) and pipeline[key].strip():
                return pipeline[key].strip()
    return "unknown"


def _candidate_document_lists(manifest: dict[str, Any]) -> list[list[Any]]:
    result: list[list[Any]] = []
    for key in ("documents", "articles", "items", "files", "entries", "chapters"):
        value = manifest.get(key)
        if isinstance(value, list):
            result.append(value)
    archives = manifest.get("archive")
    if isinstance(archives, dict):
        for key in ("documents", "articles", "items", "files"):
            value = archives.get(key)
            if isinstance(value, list):
                result.append(value)
    return result


def _resolve_document_path(entry: Any, archive_dir: Path, index: int) -> Path | None:
    if isinstance(entry, str):
        return (archive_dir / entry).resolve()
    if not isinstance(entry, dict):
        return None
    for key in (
        "content_path",
        "markdown_path",
        "path",
        "file",
        "filename",
        "relative_path",
        "output_path",
        "content_file",
    ):
        value = entry.get(key)
        if isinstance(value, str) and value.strip():
            return (archive_dir / value.strip()).resolve()
    slug = first_non_empty(entry.get("slug"), entry.get("title"), f"article-{index:03d}")
    candidates = sorted((archive_dir / "content").glob(f"*{slugify(slug)}*.md"))
    if candidates:
        return candidates[0].resolve()
    return None


def discover_markdown_files(archive_dir: Path, manifest: dict[str, Any]) -> list[tuple[Path, dict[str, Any]]]:
    documents: list[tuple[Path, dict[str, Any]]] = []
    seen: set[Path] = set()
    lists = _candidate_document_lists(manifest)
    for doc_list in lists:
        for index, entry in enumerate(doc_list, start=1):
            if isinstance(entry, dict) and (entry.get("status") == "failed" or entry.get("error")):
                continue
            path = _resolve_document_path(entry, archive_dir, index)
            if path:
                path.relative_to(archive_dir.resolve())
            if path and path.suffix.lower() in {".md", ".markdown"} and path not in seen:
                metadata = entry if isinstance(entry, dict) else {}
                documents.append((path, metadata))
                seen.add(path)
    if not lists:
        for path in sorted((archive_dir / "content").glob("*.md")):
            documents.append((path.resolve(), {}))
    return documents


def chapter_from_markdown(path: Path, metadata: dict[str, Any], order: int, include_source_notes: bool = True) -> Chapter:
    text = path.read_text(encoding="utf-8")
    frontmatter, body = split_frontmatter(text)
    title = first_non_empty(
        frontmatter.get("title"),
        metadata.get("title"),
        extract_first_heading(body),
        path.stem.replace("-", " ").strip().title(),
    )
    source_url = first_non_empty(frontmatter.get("source_url"), metadata.get("source_url"), metadata.get("url"))
    body = strip_title_heading(body, title)
    if include_source_notes and source_url and source_url not in body:
        body = body.rstrip() + f"\n\n---\n\nSource: [{source_url}]({source_url})\n"
    return Chapter(
        title=title,
        markdown=normalize_markdown(body),
        summary=first_non_empty(frontmatter.get("description"), frontmatter.get("summary"), metadata.get("description")),
        source_url=source_url,
        source_path=str(path.relative_to(path.parent.parent) if path.parent.name == "content" else path.name),
        base_dir=str(path.parent),
        order=order,
        slug=slugify(title, f"chapter-{order:03d}"),
    )


def archive_to_manuscript(
    archive_dir: Path | str,
    title: str = "",
    author: str = "",
    subtitle: str = "",
    language: str = "",
    description: str = "",
    publisher: str = "",
    cover_image: str = "",
    subjects: list[str] | None = None,
    include_source_notes: bool = True,
    preface_markdown: str = "",
    toc_mode: str = "chronological",
) -> BookManuscript:
    base = Path(archive_dir).expanduser().resolve()
    manifest = load_archive_manifest(base)
    contract = detect_archive_contract(manifest)
    manifest_meta = manifest.get("metadata") if isinstance(manifest.get("metadata"), dict) else {}
    project = manifest.get("project") if isinstance(manifest.get("project"), dict) else {}
    book_title = first_non_empty(title, manifest_meta.get("title"), project.get("title"), manifest.get("title"), base.name)
    book_author = first_non_empty(author, manifest_meta.get("author"), project.get("author"), "Atlas Skills")
    book_description = first_non_empty(description, manifest_meta.get("description"), manifest.get("description"))
    book_language = first_non_empty(language, manifest_meta.get("language"), manifest.get("language"), "zh-CN")
    toc_mode = normalize_toc_mode(toc_mode)
    doc_pairs = discover_markdown_files(base, manifest)
    if not doc_pairs:
        raise ValueError(f"No markdown documents found in archive: {base}")
    chapters = [chapter_from_markdown(path, meta, i, include_source_notes=include_source_notes) for i, (path, meta) in enumerate(doc_pairs, 1)]
    toc = build_toc_structure(chapters, mode=toc_mode, language=book_language)
    preface = None
    if preface_markdown.strip():
        preface = Chapter(title="Preface" if not book_language.startswith("zh") else "前言", markdown=preface_markdown.strip(), base_dir=str(base))
    metadata = BookMetadata(
        title=book_title,
        subtitle=subtitle or first_non_empty(manifest_meta.get("subtitle"), project.get("subtitle")),
        author=book_author,
        language=book_language,
        description=book_description,
        publisher=publisher or first_non_empty(manifest_meta.get("publisher")),
        subjects=subjects or [],
        cover_image=cover_image,
        source_archive=str(base),
        source_contract=contract,
        toc_mode=toc_mode,
    )
    return BookManuscript(metadata=metadata, preface=preface, chapters=toc.chapters, parts=toc.parts, base_dir=base)


def make_archive_preface(
    archive_dir: Path | str,
    title: str = "",
    author: str = "",
    language: str = "",
    description: str = "",
    toc_mode: str = "chronological",
    audience: str = "",
    editorial_note: str = "",
    reading_guidance: str = "",
) -> str:
    manuscript = archive_to_manuscript(
        archive_dir,
        title=title,
        author=author or "Atlas Skills",
        language=language,
        description=description,
        include_source_notes=False,
        toc_mode=toc_mode,
    )
    return generate_professional_preface(
        manuscript,
        audience=audience,
        editorial_note=editorial_note,
        reading_guidance=reading_guidance,
    ).markdown
