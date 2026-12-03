from __future__ import annotations

from pathlib import Path
from typing import Any

from .archive import archive_to_manuscript, discover_markdown_files, load_archive_manifest
from .markdown import estimate_word_count
from .models import BookManuscript, Chapter
from .utils import now_iso


def _body_chapters(manuscript: BookManuscript) -> list[tuple[str, Chapter]]:
    result: list[tuple[str, Chapter]] = []
    for chapter in manuscript.chapters:
        result.append(("", chapter))
    for part in manuscript.parts:
        for chapter in part.chapters:
            result.append((part.title, chapter))
    return result


def plan_from_archive(archive_dir: Path | str, title: str = "", author: str = "", toc_mode: str = "chronological") -> dict[str, Any]:
    base = Path(archive_dir).expanduser().resolve()
    manifest = load_archive_manifest(base)
    docs = discover_markdown_files(base, manifest)
    manuscript = archive_to_manuscript(
        base,
        title=title,
        author=author or "Atlas Skills",
        include_source_notes=False,
        toc_mode=toc_mode,
    )
    chapters = []
    total_words = 0
    for part_title, chapter in _body_chapters(manuscript):
        words = estimate_word_count(chapter.markdown)
        total_words += words
        chapters.append(
            {
                "part": part_title,
                "title": chapter.title,
                "source_url": chapter.source_url,
                "source_path": chapter.source_path,
                "estimated_words": words,
            }
        )
    return {
        "created_at": now_iso(),
        "input_type": "archive",
        "archive_dir": str(base),
        "title": manuscript.metadata.title,
        "author": manuscript.metadata.author,
        "language": manuscript.metadata.language,
        "toc_mode": manuscript.metadata.toc_mode,
        "document_count": len(docs),
        "estimated_words": total_words,
        "chapters": chapters,
        "parts": [{"title": part.title, "chapter_count": len(part.chapters)} for part in manuscript.parts],
        "recommendations": [
            "Use --toc-mode chronological when the archive has a meaningful time/order sequence.",
            "Use --toc-mode logical when the book should read by topic rather than capture order.",
            "Use make-manuscript first, edit front-matter/preface.md, then run build for a production edition.",
            "Pass --cover-image with a final image from book-cover-generate for a production book.",
        ],
    }


def plan_from_manuscript(manuscript: BookManuscript) -> dict[str, Any]:
    chapters = manuscript.all_chapters(include_preface=True, include_appendices=True)
    total_words = sum(estimate_word_count(chapter.markdown) for chapter in chapters)
    return {
        "created_at": now_iso(),
        "input_type": "manuscript",
        "title": manuscript.metadata.title,
        "author": manuscript.metadata.author,
        "language": manuscript.metadata.language,
        "toc_mode": manuscript.metadata.toc_mode,
        "chapter_count": len(chapters),
        "estimated_words": total_words,
        "parts": [{"title": part.title, "chapter_count": len(part.chapters)} for part in manuscript.parts],
        "chapters": [
            {
                "title": chapter.title,
                "source_path": chapter.source_path,
                "source_url": chapter.source_url,
                "estimated_words": estimate_word_count(chapter.markdown),
            }
            for chapter in chapters
        ],
    }
