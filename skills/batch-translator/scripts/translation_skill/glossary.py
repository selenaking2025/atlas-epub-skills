from __future__ import annotations

import json
from pathlib import Path


def load_glossary(path: Path | None) -> dict[str, str]:
    if path is None:
        return {}
    if not path.exists():
        raise FileNotFoundError(f"glossary not found: {path}")
    text = path.read_text(encoding="utf-8").strip()
    if not text:
        return {}
    if path.suffix.lower() == ".json":
        data = json.loads(text)
        if isinstance(data, dict):
            return {str(k): str(v) for k, v in data.items()}
        if isinstance(data, list):
            out: dict[str, str] = {}
            for item in data:
                if isinstance(item, dict) and "source" in item and "target" in item:
                    out[str(item["source"])] = str(item["target"])
            return out
        raise ValueError("glossary JSON must be an object or list of {source,target}")
    out: dict[str, str] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if "," in line:
            src, dst = line.split(",", 1)
        elif "=>" in line:
            src, dst = line.split("=>", 1)
        else:
            continue
        out[src.strip()] = dst.strip()
    return out


def format_glossary(glossary: dict[str, str], max_terms: int = 80) -> str:
    if not glossary:
        return ""
    rows = list(glossary.items())[:max_terms]
    return "\n".join(f"- {src} => {dst}" for src, dst in rows)
