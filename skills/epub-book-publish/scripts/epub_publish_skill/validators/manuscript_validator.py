from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ..markdown import estimate_word_count
from ..models import BookManuscript


@dataclass
class ValidationResult:
    passed: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    metrics: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {"passed": self.passed, "errors": self.errors, "warnings": self.warnings, "metrics": self.metrics}


def validate_manuscript(manuscript: BookManuscript) -> ValidationResult:
    errors: list[str] = []
    warnings: list[str] = []
    chapters = manuscript.all_chapters(include_preface=True, include_appendices=True)
    if not manuscript.metadata.title.strip():
        errors.append("metadata.title is required")
    if not manuscript.metadata.author.strip():
        errors.append("metadata.author is required")
    if not chapters:
        errors.append("at least one content page is required")
    seen_titles: set[str] = set()
    total_words = 0
    for index, chapter in enumerate(chapters, start=1):
        if chapter.title in seen_titles:
            warnings.append(f"duplicate chapter title: {chapter.title}")
        seen_titles.add(chapter.title)
        words = estimate_word_count(chapter.markdown)
        total_words += words
        if words < 50 and not chapter.sections:
            warnings.append(f"chapter {index} is very short: {chapter.title}")
        if chapter.markdown.count("```") % 2 != 0:
            errors.append(f"chapter {index} has unbalanced fenced code blocks: {chapter.title}")
    if manuscript.metadata.cover_image:
        cover_path = (manuscript.base_dir / manuscript.metadata.cover_image).expanduser().resolve()
        if not cover_path.exists():
            errors.append(f"cover image does not exist: {manuscript.metadata.cover_image}")
    metrics = {"content_pages": len(chapters), "estimated_words": total_words}
    return ValidationResult(passed=not errors, errors=errors, warnings=warnings, metrics=metrics)
