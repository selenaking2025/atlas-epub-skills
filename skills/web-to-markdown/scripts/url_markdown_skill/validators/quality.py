from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from ..utils import count_words, write_json


class QualityValidator:
    def validate_archive(self, archive_dir: Path, min_words: int = 80) -> dict[str, Any]:
        manifest_path = archive_dir / "manifest.json"
        issues: list[dict[str, Any]] = []
        files_checked = 0
        if not manifest_path.exists():
            issues.append({"severity": "error", "path": "manifest.json", "message": "manifest.json is missing"})
            manifest = {"articles": []}
        else:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if not manifest.get("articles"):
            issues.append({"severity": "error", "path": "manifest.json", "message": "archive contains no articles"})
        if manifest.get("failed"):
            issues.append({"severity": "error", "path": "manifest.json", "message": "capture has failed articles"})
        for article in manifest.get("articles", []):
            rel = article.get("content_path", "")
            path = archive_dir / rel
            files_checked += 1
            if not path.exists():
                issues.append({"severity": "error", "path": rel, "message": "content file is missing"})
                continue
            text = path.read_text(encoding="utf-8")
            if not text.startswith("---\n"):
                issues.append({"severity": "error", "path": rel, "message": "missing YAML frontmatter"})
            if "source_url:" not in text:
                issues.append({"severity": "error", "path": rel, "message": "frontmatter missing source_url"})
            if re.search(r"(?m)^#\s+", text) is None:
                issues.append({"severity": "warning", "path": rel, "message": "no H1 heading found"})
            words = count_words(_strip_frontmatter(text))
            if words < min_words:
                issues.append({"severity": "warning", "path": rel, "message": f"short content: {words} words"})
            for image_path in re.findall(r"!\[[^\]]*\]\(([^)]+)\)", text):
                if image_path.startswith(("http://", "https://", "data:")):
                    continue
                local = (path.parent / image_path).resolve()
                try:
                    local.relative_to(archive_dir.resolve())
                except ValueError:
                    issues.append({"severity": "warning", "path": rel, "message": f"image path escapes archive: {image_path}"})
                    continue
                if not local.exists():
                    issues.append({"severity": "warning", "path": rel, "message": f"missing local image: {image_path}"})
        error_count = sum(1 for issue in issues if issue["severity"] == "error")
        warning_count = sum(1 for issue in issues if issue["severity"] == "warning")
        report = {
            "archive_dir": str(archive_dir),
            "files_checked": files_checked,
            "errors": error_count,
            "warnings": warning_count,
            "passed": error_count == 0,
            "issues": issues,
        }
        reports_dir = archive_dir / "reports"
        reports_dir.mkdir(parents=True, exist_ok=True)
        write_json(reports_dir / "quality-report.json", report)
        return report


def _strip_frontmatter(text: str) -> str:
    if not text.startswith("---\n"):
        return text
    end = text.find("\n---\n", 4)
    if end == -1:
        return text
    return text[end + 5 :]
