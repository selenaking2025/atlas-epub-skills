from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path
from typing import Any


def slugify(value: str, default: str = "untitled", max_length: int = 80) -> str:
    value = unicodedata.normalize("NFKC", value or "").strip()
    value = re.sub(r"[\\/:*?\"<>|]+", "-", value)
    value = re.sub(r"\s+", "-", value)
    value = re.sub(r"-+", "-", value).strip("-._ ")
    if not value:
        value = default
    return value[:max_length].rstrip("-._ ") or default


def safe_filename(title: str, number: int | None = None, ext: str = ".md") -> str:
    base = slugify(title, default="untitled")
    prefix = f"{number:03d}-" if number is not None else ""
    return f"{prefix}{base}{ext}"


def ensure_unique_path(path: Path, overwrite: bool = False) -> Path:
    if overwrite or not path.exists():
        return path
    stem = path.stem
    suffix = path.suffix
    parent = path.parent
    for i in range(2, 10000):
        candidate = parent / f"{stem}-{i}{suffix}"
        if not candidate.exists():
            return candidate
    raise RuntimeError(f"Could not find unique path for {path}")


def read_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def write_json(path: Path, data: Any) -> None:
    write_text(path, json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def write_text(path: Path, text: str) -> None:
    import os
    import tempfile
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as staged:
        staged.write(text)
    os.replace(staged.name, path)


def count_words(text: str) -> int:
    # Count CJK characters as word-like units and Latin token groups as words.
    cjk = len(re.findall(r"[\u4e00-\u9fff]", text))
    latin = len(re.findall(r"\b[\w'-]+\b", re.sub(r"[\u4e00-\u9fff]", " ", text)))
    return cjk + latin


def reading_time_minutes(word_count: int, words_per_minute: int = 220) -> int:
    return max(1, round(word_count / words_per_minute)) if word_count else 0


def normalize_whitespace(value: str) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def strip_control_chars(value: str) -> str:
    return "".join(ch for ch in value if ch == "\n" or ch == "\t" or unicodedata.category(ch)[0] != "C")
