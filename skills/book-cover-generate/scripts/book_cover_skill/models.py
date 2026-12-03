from __future__ import annotations

from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Dict, List, Optional
from datetime import datetime, timezone


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


SUPPORTED_LANGUAGES = {"zh-CN", "zh", "en", "en-US"}


@dataclass
class CoverText:
    title: str
    subtitle: str = ""
    author: str = ""
    language: str = "zh-CN"

    def language_family(self) -> str:
        return "zh" if self.language.lower().startswith("zh") else "en"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class BookBrief:
    title: str
    subtitle: str = ""
    author: str = ""
    genre: str = "nonfiction"
    language: str = "zh-CN"
    synopsis: str = ""
    audience: str = "general readers"
    tone: str = "premium, intelligent, memorable"
    keywords: List[str] = field(default_factory=list)
    title_zh: str = ""
    subtitle_zh: str = ""
    author_zh: str = ""
    title_en: str = ""
    subtitle_en: str = ""
    author_en: str = ""
    format: str = "ebook-cover"
    series: str = ""
    publisher: str = ""
    negative_elements: List[str] = field(default_factory=list)

    def cover_text(self) -> CoverText:
        lang = self.language or "zh-CN"
        if lang.lower().startswith("zh"):
            return CoverText(
                title=self.title_zh or self.title,
                subtitle=self.subtitle_zh or self.subtitle,
                author=self.author_zh or self.author,
                language="zh-CN",
            )
        return CoverText(
            title=self.title_en or self.title,
            subtitle=self.subtitle_en or self.subtitle,
            author=self.author_en or self.author,
            language="en",
        )

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "BookBrief":
        allowed = cls.__dataclass_fields__.keys()
        filtered = {k: v for k, v in data.items() if k in allowed}
        if isinstance(filtered.get("keywords"), str):
            filtered["keywords"] = [x.strip() for x in filtered["keywords"].split(",") if x.strip()]
        if isinstance(filtered.get("negative_elements"), str):
            filtered["negative_elements"] = [x.strip() for x in filtered["negative_elements"].split(",") if x.strip()]
        return cls(**filtered)


@dataclass(frozen=True)
class StyleDefinition:
    id: str
    name: str
    summary: str
    design_language: str
    suitable_genres: List[str]
    visual_traits: List[str]
    composition_patterns: List[str]
    palette_families: List[str]
    typography_notes: str
    avoid: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class StyleRecommendation:
    style_id: str
    name: str
    score: int
    reason: str
    fit_notes: List[str]

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class CoverConcept:
    concept_id: str
    style_id: str
    concept_title: str
    core_metaphor: str
    main_visual: str
    composition: str
    palette: str
    texture: str
    typography_treatment: str
    difference_statement: str
    anti_similarity_notes: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class PromptPackage:
    brief: BookBrief
    style_id: str
    concept: CoverConcept
    positive_prompt: str
    negative_prompt: str
    size: str
    provider: str = "mock"
    created_at: str = field(default_factory=utc_now_iso)

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        data["brief"] = self.brief.to_dict()
        data["concept"] = self.concept.to_dict()
        return data


@dataclass
class GenerationResult:
    concept_id: str
    provider: str
    model: str
    prompt_path: str
    image_path: str
    metadata_path: str
    status: str = "ok"
    warnings: List[str] = field(default_factory=list)
    input_sha256: str = ""
    image_sha256: str = ""
    structure_valid: bool = False
    text_review: str = "pending"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
