from __future__ import annotations

from pathlib import Path
from .manuscript_validator import ValidationResult
from ..archive import discover_markdown_files, load_archive_manifest, detect_archive_contract


def validate_archive(archive_dir: Path | str) -> ValidationResult:
    base = Path(archive_dir).expanduser().resolve()
    errors: list[str] = []
    warnings: list[str] = []
    if not base.exists():
        return ValidationResult(False, [f"archive directory does not exist: {base}"], [], {})
    try:
        manifest = load_archive_manifest(base)
    except Exception as exc:
        return ValidationResult(False, [str(exc)], [], {})
    contract = detect_archive_contract(manifest)
    docs = discover_markdown_files(base, manifest)
    if not docs:
        errors.append("archive has no content/*.md files or manifest document entries")
    for path, _ in docs:
        if not path.exists():
            errors.append(f"listed document does not exist: {path}")
        elif path.stat().st_size == 0:
            errors.append(f"listed document is empty: {path}")
    if contract == "unknown":
        warnings.append("archive contract is not declared; proceeding with best-effort Markdown discovery")
    return ValidationResult(not errors, errors, warnings, {"documents": len(docs), "contract": contract})
