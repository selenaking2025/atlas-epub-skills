from __future__ import annotations

from pathlib import Path
from typing import Any
from ..utils import write_json, write_text, now_iso
from ..models import BookManuscript
from ..markdown import estimate_word_count


def write_publish_report(output_dir: Path, build_result: Any, manuscript: BookManuscript, quality: dict[str, Any]) -> Path:
    report = {
        "created_at": now_iso(),
        "skill": "atlas-epub-book-publish",
        "output_contract": "atlas-epub-publication-v1",
        "book": {
            "title": manuscript.metadata.title,
            "subtitle": manuscript.metadata.subtitle,
            "author": manuscript.metadata.author,
            "language": manuscript.metadata.language,
            "source_archive": manuscript.metadata.source_archive,
            "source_contract": manuscript.metadata.source_contract,
        },
        "build": build_result.to_dict() if hasattr(build_result, "to_dict") else build_result,
        "quality": quality,
    }
    path = output_dir / "reports" / "publish-report.json"
    write_json(path, report)
    return path


def write_publication_index(output_dir: Path, manuscript: BookManuscript, epub_path: Path) -> Path:
    chapters = manuscript.all_chapters(include_preface=True, include_appendices=True)
    lines = [
        f"# {manuscript.metadata.title}",
        "",
    ]
    if manuscript.metadata.subtitle:
        lines.extend([manuscript.metadata.subtitle, ""])
    lines.extend([
        f"Author: {manuscript.metadata.author}",
        f"Language: {manuscript.metadata.language}",
        f"EPUB: `{epub_path.name}`",
        "",
        "## Contents",
        "",
    ])
    for index, chapter in enumerate(chapters, start=1):
        words = estimate_word_count(chapter.markdown)
        lines.append(f"{index}. {chapter.title} ({words} estimated words)")
    path = output_dir / "index.md"
    write_text(path, "\n".join(lines) + "\n")
    return path
