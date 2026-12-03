from __future__ import annotations

from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any


@dataclass
class BookMetadata:
    title: str
    author: str
    language: str = "zh-CN"
    subtitle: str = ""
    identifier: str = ""
    description: str = ""
    publisher: str = ""
    published: str = ""
    subjects: list[str] = field(default_factory=list)
    rights: str = ""
    cover_image: str = ""
    source_archive: str = ""
    source_contract: str = ""
    toc_mode: str = "chronological"

    @classmethod
    def from_mapping(cls, data: dict[str, Any]) -> "BookMetadata":
        if not isinstance(data, dict):
            raise ValueError("metadata must be a mapping/object")
        title = str(data.get("title") or "").strip()
        author = str(data.get("author") or "").strip()
        if not title:
            raise ValueError("metadata.title is required")
        if not author:
            raise ValueError("metadata.author is required")
        subjects = data.get("subjects") or []
        if isinstance(subjects, str):
            subjects = [s.strip() for s in subjects.split(",") if s.strip()]
        if not isinstance(subjects, list):
            raise ValueError("metadata.subjects must be a list or comma-separated string")
        return cls(
            title=title,
            author=author,
            language=str(data.get("language") or "zh-CN").strip() or "zh-CN",
            subtitle=str(data.get("subtitle") or "").strip(),
            identifier=str(data.get("identifier") or "").strip(),
            description=str(data.get("description") or "").strip(),
            publisher=str(data.get("publisher") or "").strip(),
            published=str(data.get("published") or "").strip(),
            subjects=[str(item).strip() for item in subjects if str(item).strip()],
            rights=str(data.get("rights") or "").strip(),
            cover_image=str(data.get("cover_image") or data.get("cover") or "").strip(),
            source_archive=str(data.get("source_archive") or "").strip(),
            source_contract=str(data.get("source_contract") or "").strip(),
            toc_mode=str(data.get("toc_mode") or "chronological").strip() or "chronological",
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Section:
    title: str
    markdown: str
    level: int = 2

    @classmethod
    def from_mapping(cls, data: dict[str, Any], name: str = "section") -> "Section":
        if not isinstance(data, dict):
            raise ValueError(f"{name} must be a mapping/object")
        title = str(data.get("title") or "").strip()
        markdown = str(data.get("markdown") or "").strip()
        level = int(data.get("level") or 2)
        if not title:
            raise ValueError(f"{name}.title is required")
        if not markdown:
            raise ValueError(f"{name}.markdown is required")
        if level < 2 or level > 6:
            raise ValueError(f"{name}.level must be between 2 and 6")
        return cls(title=title, markdown=markdown, level=level)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Chapter:
    title: str
    markdown: str = ""
    summary: str = ""
    sections: list[Section] = field(default_factory=list)
    source_url: str = ""
    source_path: str = ""
    base_dir: str = ""
    order: int = 0
    slug: str = ""

    @classmethod
    def from_mapping(cls, data: dict[str, Any], name: str = "chapter") -> "Chapter":
        if not isinstance(data, dict):
            raise ValueError(f"{name} must be a mapping/object")
        title = str(data.get("title") or "").strip()
        if not title:
            raise ValueError(f"{name}.title is required")
        sections_raw = data.get("sections") or []
        if not isinstance(sections_raw, list):
            raise ValueError(f"{name}.sections must be a list")
        sections = [Section.from_mapping(item, f"{name}.sections[{i}]") for i, item in enumerate(sections_raw, 1)]
        markdown = str(data.get("markdown") or "").strip()
        source_path = str(data.get("source_path") or "").strip()
        if not markdown and not sections and not source_path:
            raise ValueError(f"{name} must include markdown, sections, or source_path")
        return cls(
            title=title,
            markdown=markdown,
            summary=str(data.get("summary") or "").strip(),
            sections=sections,
            source_url=str(data.get("source_url") or "").strip(),
            source_path=source_path,
            base_dir=str(data.get("base_dir") or "").strip(),
            order=int(data.get("order") or 0),
            slug=str(data.get("slug") or "").strip(),
        )

    def to_dict(self) -> dict[str, Any]:
        result = asdict(self)
        result["sections"] = [section.to_dict() for section in self.sections]
        return result


@dataclass
class Part:
    title: str
    chapters: list[Chapter]

    @classmethod
    def from_mapping(cls, data: dict[str, Any], name: str = "part") -> "Part":
        if not isinstance(data, dict):
            raise ValueError(f"{name} must be a mapping/object")
        title = str(data.get("title") or "").strip()
        if not title:
            raise ValueError(f"{name}.title is required")
        chapters_raw = data.get("chapters") or []
        if not isinstance(chapters_raw, list) or not chapters_raw:
            raise ValueError(f"{name}.chapters must be a non-empty list")
        chapters = [Chapter.from_mapping(item, f"{name}.chapters[{i}]") for i, item in enumerate(chapters_raw, 1)]
        return cls(title=title, chapters=chapters)

    def to_dict(self) -> dict[str, Any]:
        return {"title": self.title, "chapters": [chapter.to_dict() for chapter in self.chapters]}


@dataclass
class BookManuscript:
    metadata: BookMetadata
    preface: Chapter | None = None
    chapters: list[Chapter] = field(default_factory=list)
    parts: list[Part] = field(default_factory=list)
    appendices: list[Chapter] = field(default_factory=list)
    base_dir: Path = Path(".")

    @classmethod
    def from_mapping(cls, data: dict[str, Any], base_dir: Path | str = Path(".")) -> "BookManuscript":
        if not isinstance(data, dict):
            raise ValueError("Top-level manuscript must be a mapping/object")
        metadata = BookMetadata.from_mapping(data.get("metadata") or {})
        preface = None
        if data.get("preface"):
            preface = Chapter.from_mapping(data["preface"], "preface")
        chapters = [Chapter.from_mapping(item, f"chapters[{i}]") for i, item in enumerate(data.get("chapters") or [], 1)]
        parts = [Part.from_mapping(item, f"parts[{i}]") for i, item in enumerate(data.get("parts") or [], 1)]
        appendices = [Chapter.from_mapping(item, f"appendices[{i}]") for i, item in enumerate(data.get("appendices") or [], 1)]
        if not preface and not chapters and not parts and not appendices:
            raise ValueError("manuscript must include preface, chapters, parts, or appendices")
        base = Path(base_dir)

        def prepare_chapter(chapter: Chapter) -> None:
            if not chapter.base_dir:
                chapter.base_dir = str(base)
            source_path = str(chapter.source_path or "").strip()
            if not source_path:
                return
            source = Path(source_path)
            if not source.is_absolute():
                source = Path(chapter.base_dir).expanduser().resolve() / source_path
            if source.exists():
                # Editable source files take precedence over embedded markdown.
                # This lets users revise front-matter/preface.md and rebuild.
                chapter.markdown = source.read_text(encoding="utf-8").strip() + "\n"
                chapter.base_dir = str(source.parent)

        for group in [chapters, appendices]:
            for chapter in group:
                prepare_chapter(chapter)
        if preface:
            prepare_chapter(preface)
        for part in parts:
            for chapter in part.chapters:
                prepare_chapter(chapter)
        return cls(metadata=metadata, preface=preface, chapters=chapters, parts=parts, appendices=appendices, base_dir=base)

    def all_chapters(self, include_preface: bool = True, include_appendices: bool = True) -> list[Chapter]:
        result: list[Chapter] = []
        if include_preface and self.preface:
            result.append(self.preface)
        result.extend(self.chapters)
        for part in self.parts:
            result.extend(part.chapters)
        if include_appendices:
            result.extend(self.appendices)
        return result

    def to_dict(self) -> dict[str, Any]:
        return {
            "metadata": self.metadata.to_dict(),
            "preface": self.preface.to_dict() if self.preface else None,
            "chapters": [chapter.to_dict() for chapter in self.chapters],
            "parts": [part.to_dict() for part in self.parts],
            "appendices": [chapter.to_dict() for chapter in self.appendices],
        }
