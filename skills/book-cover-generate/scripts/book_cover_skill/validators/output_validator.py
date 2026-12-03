from __future__ import annotations

from pathlib import Path
import hashlib
from PIL import Image
from .typing import ValidationResult


def validate_output_image(path: str | Path, *, mock: bool = False) -> ValidationResult:
    p = Path(path)
    errors: list[str] = []
    warnings: list[str] = []
    if not p.exists():
        errors.append(f"Output image does not exist: {p}")
    else:
        try:
            with Image.open(p) as im:
                im.verify()
            with Image.open(p) as im:
                im.load()
                if not mock and min(im.size) < 600:
                    errors.append(f"Cover dimensions are too small: {im.size}; shortest edge must be at least 600px")
                if im.format not in {"PNG", "JPEG", "WEBP"}:
                    errors.append(f"Unsupported cover format: {im.format}")
        except (OSError, ValueError, Image.DecompressionBombError) as exc:
            errors.append(f"Cannot decode cover image: {exc}")
    return ValidationResult(passed=not errors, errors=errors, warnings=warnings)


def validate_text_review(path: Path, expected: dict, receipt: dict) -> ValidationResult:
    """Bind an independent visual/OCR reading to the exact image being reviewed."""
    errors = []
    if receipt.get("image_sha256") != hashlib.sha256(path.read_bytes()).hexdigest():
        errors.append("Text review does not match the current image")
    if receipt.get("method") not in {"visual", "ocr"} or not receipt.get("reviewer"):
        errors.append("Text review requires method (visual/ocr) and reviewer")
    for field in ("title", "subtitle", "author"):
        if receipt.get("observed_text", {}).get(field, "") != expected.get(field, ""):
            errors.append(f"Cover text mismatch: {field}")
    return ValidationResult(not errors, errors, [])
