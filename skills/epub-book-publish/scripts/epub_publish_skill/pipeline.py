from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .archive import archive_to_manuscript
from .epub_writer import write_epub
from .manuscript import load_manuscript
from .models import BookManuscript, Chapter
from .preface_generator import generate_professional_preface
from .utils import slugify, write_json, write_text
from .validators.archive_validator import validate_archive
from .validators.manuscript_validator import validate_manuscript
from .validators.quality import build_quality_report
from .writers.reports import write_publication_index, write_publish_report


@dataclass
class PublicationResult:
    output_dir: Path
    epub_path: Path
    manuscript_path: Path
    publish_report_path: Path
    quality_report_path: Path
    index_path: Path
    passed: bool

    def to_dict(self) -> dict[str, Any]:
        return {
            "output_dir": str(self.output_dir),
            "epub_path": str(self.epub_path),
            "manuscript_path": str(self.manuscript_path),
            "publish_report_path": str(self.publish_report_path),
            "quality_report_path": str(self.quality_report_path),
            "index_path": str(self.index_path),
            "passed": self.passed,
        }


def default_output_dir(title: str) -> Path:
    return Path("outputs") / slugify(title, "book")


def attach_editable_preface(
    manuscript: BookManuscript,
    output_dir: Path,
    preface_mode: str = "professional",
    preface_file: Path | str | None = None,
    audience: str = "",
    editorial_note: str = "",
    reading_guidance: str = "",
) -> Path | None:
    mode = (preface_mode or "none").strip().lower()
    if mode not in {"none", "professional"}:
        raise ValueError("preface_mode must be either 'none' or 'professional'")
    if mode == "none" and not preface_file:
        manuscript.preface = None
        return None

    front_dir = output_dir / "front-matter"
    front_dir.mkdir(parents=True, exist_ok=True)
    target = front_dir / "preface.md"

    if preface_file:
        source = Path(preface_file).expanduser().resolve()
        if not source.exists():
            raise FileNotFoundError(f"Preface file not found: {source}")
        markdown = source.read_text(encoding="utf-8").strip() + "\n"
        write_text(target, markdown)
    else:
        draft = generate_professional_preface(
            manuscript,
            audience=audience,
            editorial_note=editorial_note,
            reading_guidance=reading_guidance,
        )
        markdown = draft.markdown
        write_text(target, markdown)

    title = "前言" if manuscript.metadata.language.lower().startswith("zh") else "Preface"
    manuscript.preface = Chapter(
        title=title,
        markdown=markdown,
        source_path="front-matter/preface.md",
        base_dir=str(output_dir),
        order=0,
        slug="preface",
    )
    return target


def publish_manuscript(
    manuscript_path: Path | str,
    output: Path | str | None = None,
    output_dir: Path | str | None = None,
    css_profile: str = "auto",
    fail_on_warnings: bool = False,
) -> PublicationResult:
    manuscript = load_manuscript(manuscript_path)
    validation = validate_manuscript(manuscript)
    if validation.errors:
        raise ValueError("Manuscript validation failed: " + "; ".join(validation.errors))
    if fail_on_warnings and validation.warnings:
        raise ValueError("Manuscript warnings blocked publish: " + "; ".join(validation.warnings))
    out_dir = Path(output_dir).expanduser().resolve() if output_dir else default_output_dir(manuscript.metadata.title).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    epub_path = Path(output).expanduser().resolve() if output else (out_dir / f"{slugify(manuscript.metadata.title, 'book')}.epub").resolve()
    build_result = write_epub(manuscript, epub_path, css_profile=css_profile)
    manifest_path = out_dir / "manuscript.normalized.json"
    write_json(manifest_path, manuscript.to_dict())
    quality = build_quality_report(manuscript, epub_path)
    quality_path = out_dir / "reports" / "quality-report.json"
    write_json(quality_path, quality)
    report_path = write_publish_report(out_dir, build_result, manuscript, quality)
    index_path = write_publication_index(out_dir, manuscript, epub_path)
    return PublicationResult(out_dir, epub_path, manifest_path, report_path, quality_path, index_path, quality["passed"])


def publish_archive(
    archive_dir: Path | str,
    output: Path | str | None = None,
    output_dir: Path | str | None = None,
    title: str = "",
    subtitle: str = "",
    author: str = "",
    language: str = "",
    description: str = "",
    publisher: str = "",
    cover_image: str = "",
    subjects: list[str] | None = None,
    include_source_notes: bool = True,
    auto_preface: bool | None = None,
    preface_mode: str = "professional",
    preface_file: Path | str | None = None,
    toc_mode: str = "chronological",
    audience: str = "",
    editorial_note: str = "",
    reading_guidance: str = "",
    css_profile: str = "auto",
) -> PublicationResult:
    archive_result = validate_archive(archive_dir)
    if archive_result.errors:
        raise ValueError("Archive validation failed: " + "; ".join(archive_result.errors))
    if auto_preface is not None:
        preface_mode = "professional" if auto_preface else "none"
    manuscript = archive_to_manuscript(
        archive_dir,
        title=title,
        author=author or "Atlas Skills",
        subtitle=subtitle,
        language=language,
        description=description,
        publisher=publisher,
        cover_image=cover_image,
        subjects=subjects or [],
        include_source_notes=include_source_notes,
        toc_mode=toc_mode,
    )
    out_dir = Path(output_dir).expanduser().resolve() if output_dir else default_output_dir(manuscript.metadata.title).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    attach_editable_preface(
        manuscript,
        out_dir,
        preface_mode=preface_mode,
        preface_file=preface_file,
        audience=audience,
        editorial_note=editorial_note,
        reading_guidance=reading_guidance,
    )
    validation = validate_manuscript(manuscript)
    if validation.errors:
        raise ValueError("Generated manuscript validation failed: " + "; ".join(validation.errors))
    epub_path = Path(output).expanduser().resolve() if output else (out_dir / f"{slugify(manuscript.metadata.title, 'book')}.epub").resolve()
    manuscript_path = out_dir / "manuscript.from-archive.json"
    write_json(manuscript_path, manuscript.to_dict())
    build_result = write_epub(manuscript, epub_path, css_profile=css_profile)
    quality = build_quality_report(manuscript, epub_path)
    quality_path = out_dir / "reports" / "quality-report.json"
    write_json(quality_path, quality)
    report_path = write_publish_report(out_dir, build_result, manuscript, quality)
    index_path = write_publication_index(out_dir, manuscript, epub_path)
    return PublicationResult(out_dir, epub_path, manuscript_path, report_path, quality_path, index_path, quality["passed"])
