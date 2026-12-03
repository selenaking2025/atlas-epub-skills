from __future__ import annotations

import re
from typing import Any


_FRONTMATTER_RE = re.compile(r"\A---\s*\n(?P<body>.*?)(?:\n---\s*\n|\n---\s*\Z)", re.DOTALL)

TRANSLATABLE_SCALAR_KEYS = {
    "title",
    "description",
    "summary",
    "subtitle",
    "deck",
}

MACHINE_READABLE_KEYS = {
    "source_url",
    "canonical_url",
    "url",
    "id",
    "slug",
    "date",
    "published_at",
    "captured_at",
    "language",
    "content_type",
    "word_count",
    "reading_time_minutes",
}


def split_frontmatter(markdown: str) -> tuple[str, str]:
    match = _FRONTMATTER_RE.match(markdown)
    if not match:
        return "", markdown
    fm = match.group("body")
    rest = markdown[match.end():]
    return fm, rest


def join_frontmatter(frontmatter: str, body: str) -> str:
    if not frontmatter.strip():
        return body
    return f"---\n{frontmatter.rstrip()}\n---\n\n{body.lstrip()}"


def parse_scalar_frontmatter(frontmatter: str) -> dict[str, str]:
    values: dict[str, str] = {}
    for line in frontmatter.splitlines():
        if not line or line.startswith(" ") or line.startswith("\t"):
            continue
        if ":" not in line:
            continue
        key, raw = line.split(":", 1)
        key = key.strip()
        value = raw.strip()
        if value.startswith(('"', "'")) and value.endswith(('"', "'")) and len(value) >= 2:
            value = value[1:-1]
        values[key] = value
    return values


def _format_value(value: Any) -> str:
    if value is None:
        return ""
    text = str(value)
    if text == "" or any(ch in text for ch in [":", "#", "\n"]):
        escaped = text.replace('"', '\\"')
        return f'"{escaped}"'
    return text


def update_frontmatter(frontmatter: str, updates: dict[str, Any]) -> str:
    lines = frontmatter.splitlines()
    seen: set[str] = set()
    updated: list[str] = []
    for line in lines:
        if line and not line.startswith((" ", "\t")) and ":" in line:
            key = line.split(":", 1)[0].strip()
            if key in updates:
                updated.append(f"{key}: {_format_value(updates[key])}")
                seen.add(key)
            else:
                updated.append(line)
        else:
            updated.append(line)
    for key, value in updates.items():
        if key not in seen:
            updated.append(f"{key}: {_format_value(value)}")
    return "\n".join(updated).strip()


def has_balanced_frontmatter(markdown: str) -> bool:
    if not markdown.startswith("---"):
        return True
    return _FRONTMATTER_RE.match(markdown) is not None
