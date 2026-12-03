from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict


def slugify(value: str, fallback: str = "book-cover") -> str:
    value = value.strip().lower()
    value = re.sub(r"[\s/\\:;,.!?]+", "-", value)
    value = re.sub(r"[^\w\-\u4e00-\u9fff]+", "", value)
    value = re.sub(r"-+", "-", value).strip("-")
    return value or fallback


def ensure_dir(path: str | Path) -> Path:
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


def write_json(path: str | Path, data: Dict[str, Any]) -> Path:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return p


def read_json(path: str | Path) -> Dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_text(path: str | Path, text: str) -> Path:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    return p


def split_csv(value: str | None) -> list[str]:
    if not value:
        return []
    return [x.strip() for x in value.split(",") if x.strip()]
