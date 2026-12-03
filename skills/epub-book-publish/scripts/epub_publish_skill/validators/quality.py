from __future__ import annotations

from pathlib import Path
from typing import Any
from .epub_validator import validate_epub
from .manuscript_validator import validate_manuscript
from ..models import BookManuscript


def build_quality_report(manuscript: BookManuscript, epub_path: Path | str) -> dict[str, Any]:
    manuscript_result = validate_manuscript(manuscript)
    epub_result = validate_epub(epub_path)
    return {
        "passed": manuscript_result.passed and epub_result.passed,
        "manuscript": manuscript_result.to_dict(),
        "epub": epub_result.to_dict(),
    }
