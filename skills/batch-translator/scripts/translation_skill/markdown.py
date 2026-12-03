from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass
class ProtectedText:
    text: str
    placeholders: dict[str, str]


FENCED_BLOCK_RE = re.compile(r"```[\s\S]*?```|~~~[\s\S]*?~~~", re.MULTILINE)
INLINE_CODE_RE = re.compile(r"`[^`\n]+`")
URL_RE = re.compile(r"https?://[^\s\])>'\"]+")
PLACEHOLDER_PREFIX = "@@ATLAS_TRANSLATION_PROTECTED_"


def protect_markdown(text: str) -> ProtectedText:
    placeholders: dict[str, str] = {}

    def repl(match: re.Match[str]) -> str:
        token = f"{PLACEHOLDER_PREFIX}{len(placeholders)}@@"
        placeholders[token] = match.group(0)
        return token

    text = FENCED_BLOCK_RE.sub(repl, text)
    text = INLINE_CODE_RE.sub(repl, text)
    text = URL_RE.sub(repl, text)
    return ProtectedText(text=text, placeholders=placeholders)


def restore_markdown(text: str, placeholders: dict[str, str]) -> str:
    for token, original in placeholders.items():
        text = text.replace(token, original)
    return text


def split_chunks(text: str, max_chars: int = 6000) -> list[str]:
    if max_chars <= 0:
        return [text]
    paragraphs = re.split(r"(\n\s*\n)", text)
    chunks: list[str] = []
    current = ""
    for part in paragraphs:
        if len(current) + len(part) <= max_chars:
            current += part
            continue
        if current.strip():
            chunks.append(current.rstrip())
            current = ""
        if len(part) <= max_chars:
            current = part
        else:
            # Hard split only when a single paragraph is extremely long.
            for i in range(0, len(part), max_chars):
                segment = part[i:i + max_chars]
                if len(segment) == max_chars:
                    chunks.append(segment)
                else:
                    current = segment
    if current.strip():
        chunks.append(current.rstrip())
    return chunks or [""]


def has_balanced_code_fences(text: str) -> bool:
    triple_ticks = len(re.findall(r"^```", text, flags=re.MULTILINE))
    triple_tildes = len(re.findall(r"^~~~", text, flags=re.MULTILINE))
    return triple_ticks % 2 == 0 and triple_tildes % 2 == 0


def normalize_markdown(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{4,}", "\n\n\n", text)
    return text.strip() + "\n"
