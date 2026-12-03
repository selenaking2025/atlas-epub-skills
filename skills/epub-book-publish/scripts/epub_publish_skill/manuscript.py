from __future__ import annotations

from pathlib import Path
from typing import Any

from .models import BookManuscript
from .utils import dump_yaml_or_json, load_yaml_or_json


def load_manuscript(path: Path | str) -> BookManuscript:
    source = Path(path).expanduser().resolve()
    data = load_yaml_or_json(source)
    return BookManuscript.from_mapping(data, base_dir=source.parent)


def save_manuscript(path: Path | str, manuscript: BookManuscript) -> None:
    dump_yaml_or_json(Path(path), manuscript.to_dict())


def normalize_manuscript_data(data: dict[str, Any], base_dir: Path | str = Path(".")) -> dict[str, Any]:
    return BookManuscript.from_mapping(data, base_dir=base_dir).to_dict()
