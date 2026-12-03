from __future__ import annotations

import re
from .typing import ValidationResult
from ..models import BookBrief


def validate_brief(brief: BookBrief) -> ValidationResult:
    errors: list[str] = []
    warnings: list[str] = []
    text = brief.cover_text()
    if not text.title.strip():
        errors.append("Cover title is required.")
    if not text.subtitle.strip():
        warnings.append("Subtitle is empty; user requested subtitle-rich covers, so consider providing one.")
    if not brief.author.strip() and not text.author.strip():
        warnings.append("Author is empty.")
    if text.language_family() == "zh":
        latin_words = re.findall(r"[A-Za-z]{3,}", text.title + " " + text.subtitle)
        if latin_words:
            warnings.append("Chinese cover text contains Latin words; provide title_zh/subtitle_zh if you need a fully Chinese cover.")
    else:
        cjk = re.findall(r"[\u4e00-\u9fff]", text.title + text.subtitle)
        if cjk:
            warnings.append("English cover text contains Chinese characters; provide title_en/subtitle_en for an English-only cover.")
    return ValidationResult(passed=not errors, errors=errors, warnings=warnings)
