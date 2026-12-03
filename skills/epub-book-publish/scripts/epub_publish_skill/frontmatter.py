from __future__ import annotations

import re
from typing import Any

try:
    import yaml
except Exception:  # pragma: no cover
    yaml = None

FRONTMATTER_RE = re.compile(r"\A---\s*\n([\s\S]*?)\n---\s*\n?", re.MULTILINE)


def split_frontmatter(markdown: str) -> tuple[dict[str, Any], str]:
    match = FRONTMATTER_RE.match(markdown)
    if not match:
        return {}, markdown
    raw = match.group(1)
    body = markdown[match.end() :]
    if yaml is None:
        data: dict[str, Any] = {}
        for line in raw.splitlines():
            if ":" in line:
                key, value = line.split(":", 1)
                data[key.strip()] = value.strip().strip('"')
        return data, body
    loaded = yaml.safe_load(raw) or {}
    if not isinstance(loaded, dict):
        loaded = {}
    return loaded, body


def make_frontmatter(data: dict[str, Any]) -> str:
    if yaml is None:
        lines = ["---"]
        for key, value in data.items():
            if value is None or value == "":
                continue
            lines.append(f"{key}: {value}")
        lines.append("---")
        return "\n".join(lines) + "\n"
    filtered = {key: value for key, value in data.items() if value not in (None, "", [])}
    return "---\n" + yaml.safe_dump(filtered, allow_unicode=True, sort_keys=False).strip() + "\n---\n"


def strip_frontmatter(markdown: str) -> str:
    return split_frontmatter(markdown)[1]
