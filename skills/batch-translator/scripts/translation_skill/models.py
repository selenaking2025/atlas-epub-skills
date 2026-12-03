from __future__ import annotations

from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any


@dataclass
class TranslationConfig:
    target_lang: str
    source_lang: str = "auto"
    provider: str = "mock"
    model: str | None = None
    style: str = "publishing"
    workers: int = 4
    max_chars_per_chunk: int = 6000
    timeout: int = 900
    retries: int = 3
    extra_instructions: str = ""
    glossary: dict[str, str] = field(default_factory=dict)
    overwrite: bool = False
    preserve_frontmatter: bool = True

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["glossary_terms"] = len(self.glossary)
        d.pop("glossary", None)
        return d


@dataclass
class SourceDocument:
    source_path: Path
    relative_path: Path
    output_path: Path
    metadata_path: Path | None = None
    title: str = ""
    source_url: str = ""
    canonical_url: str = ""


@dataclass
class ChunkResult:
    index: int
    source_chars: int
    output_chars: int
    warnings: list[str] = field(default_factory=list)


@dataclass
class TranslationResult:
    source_path: str
    output_path: str
    status: str
    source_sha256: str = ""
    output_sha256: str = ""
    source_chars: int = 0
    output_chars: int = 0
    chunks: int = 0
    warnings: list[str] = field(default_factory=list)
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
