from __future__ import annotations

from pathlib import Path
import json

from ..frontmatter import has_balanced_frontmatter, parse_scalar_frontmatter, split_frontmatter
from ..markdown import PLACEHOLDER_PREFIX, has_balanced_code_fences
from ..utils import count_wordsish, write_json


def validate_markdown_translation(source_text: str, output_text: str) -> list[str]:
    warnings: list[str] = []
    if not output_text.strip():
        warnings.append("output_empty")
    if not has_balanced_frontmatter(output_text):
        warnings.append("frontmatter_unbalanced")
    if not has_balanced_code_fences(output_text):
        warnings.append("code_fences_unbalanced")
    if PLACEHOLDER_PREFIX in output_text:
        warnings.append("protected_placeholder_leaked")
    src_fm, _ = split_frontmatter(source_text)
    out_fm, _ = split_frontmatter(output_text)
    src_meta = parse_scalar_frontmatter(src_fm)
    out_meta = parse_scalar_frontmatter(out_fm)
    for key in ["source_url", "canonical_url"]:
        if src_meta.get(key) and src_meta.get(key) != out_meta.get(key):
            warnings.append(f"frontmatter_{key}_changed")
    src_words = count_wordsish(source_text)
    out_words = count_wordsish(output_text)
    if src_words >= 100 and out_words < max(20, src_words * 0.25):
        warnings.append("output_suspiciously_short")
    return warnings


def validate_archive(archive_dir: Path) -> dict:
    warnings: list[dict] = []
    content_dir = archive_dir / "content"
    manifest_path = archive_dir / "manifest.json"
    if not manifest_path.exists():
        warnings.append({"path": "manifest.json", "warning": "missing_manifest"})
    files = sorted(content_dir.glob("*.md")) if content_dir.exists() else []
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text())
        if "documents" in manifest:
            files = []
            for document in manifest["documents"]:
                if document.get("status") == "failed":
                    warnings.append({"path": document.get("source_path", ""), "warning": "translation_failed"})
                    continue
                candidate = (archive_dir / document["output_path"]).resolve()
                if not candidate.is_relative_to(archive_dir.resolve()) or not candidate.is_file():
                    warnings.append({"path": document["output_path"], "warning": "missing_or_unsafe_output"})
                else:
                    files.append(candidate)
    if not files:
        warnings.append({"path": "content", "warning": "no_markdown_files"})
    for path in files:
        text = path.read_text(encoding="utf-8")
        if not text.strip():
            warnings.append({"path": str(path.relative_to(archive_dir)), "warning": "empty_file"})
        if not has_balanced_frontmatter(text):
            warnings.append({"path": str(path.relative_to(archive_dir)), "warning": "frontmatter_unbalanced"})
        if not has_balanced_code_fences(text):
            warnings.append({"path": str(path.relative_to(archive_dir)), "warning": "code_fences_unbalanced"})
        if PLACEHOLDER_PREFIX in text:
            warnings.append({"path": str(path.relative_to(archive_dir)), "warning": "placeholder_leaked"})
    report = {
        "passed": not warnings,
        "archive_dir": str(archive_dir),
        "markdown_files": len(files),
        "warnings": warnings,
    }
    reports_dir = archive_dir / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    write_json(reports_dir / "quality-report.json", report)
    return report
