#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from epub_publish_skill.archive import archive_to_manuscript
from epub_publish_skill.manuscript import load_manuscript
from epub_publish_skill.pipeline import attach_editable_preface, publish_archive, publish_manuscript
from epub_publish_skill.planner import plan_from_archive, plan_from_manuscript
from epub_publish_skill.toc_builder import TOC_MODES
from epub_publish_skill.utils import dump_yaml_or_json, write_json
from epub_publish_skill.validators.archive_validator import validate_archive
from epub_publish_skill.validators.epub_validator import validate_epub
from epub_publish_skill.validators.manuscript_validator import validate_manuscript


def add_common_publish_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--output", help="Output .epub path. If omitted, writes inside --output-dir or outputs/<title>/")
    parser.add_argument("--output-dir", help="Publication package directory")
    parser.add_argument("--css-profile", default="auto", choices=["auto", "classic", "chinese", "readable"], help="CSS reading profile")


def add_editorial_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--toc-mode", default="chronological", choices=TOC_MODES, help="Book organization: chronological preserves archive order; logical groups chapters by content theme")
    parser.add_argument("--preface-mode", default="professional", choices=["professional", "none"], help="Generate a serious editable preface, or omit front matter")
    parser.add_argument("--preface-file", default="", help="Use this Markdown file as preface text, still copied to front-matter/preface.md for editing")
    parser.add_argument("--audience", default="", help="Target reader description used in the professional preface")
    parser.add_argument("--editorial-note", default="", help="Extra editorial note appended to the generated preface")
    parser.add_argument("--reading-guidance", default="", help="Custom reading guidance paragraph for the generated preface")
    parser.add_argument("--auto-preface", action="store_true", help="Backward-compatible alias for --preface-mode professional")
    parser.add_argument("--no-preface", action="store_true", help="Backward-compatible alias for --preface-mode none")


def resolve_preface_mode(args: argparse.Namespace) -> str:
    if getattr(args, "no_preface", False):
        return "none"
    if getattr(args, "auto_preface", False):
        return "professional"
    return getattr(args, "preface_mode", "professional")


def parse_subjects(value: str | None) -> list[str]:
    if not value:
        return []
    return [item.strip() for item in value.split(",") if item.strip()]


def cmd_build(args: argparse.Namespace) -> int:
    result = publish_manuscript(
        manuscript_path=args.input,
        output=args.output,
        output_dir=args.output_dir,
        css_profile=args.css_profile,
        fail_on_warnings=args.fail_on_warnings,
    )
    print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
    return 0 if result.passed else 2


def cmd_build_archive(args: argparse.Namespace) -> int:
    result = publish_archive(
        archive_dir=args.archive_dir,
        output=args.output,
        output_dir=args.output_dir,
        title=args.title,
        subtitle=args.subtitle,
        author=args.author,
        language=args.language,
        description=args.description,
        publisher=args.publisher,
        cover_image=args.cover_image,
        subjects=parse_subjects(args.subjects),
        include_source_notes=not args.no_source_notes,
        preface_mode=resolve_preface_mode(args),
        preface_file=args.preface_file or None,
        toc_mode=args.toc_mode,
        audience=args.audience,
        editorial_note=args.editorial_note,
        reading_guidance=args.reading_guidance,
        css_profile=args.css_profile,
    )
    print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
    return 0 if result.passed else 2


def cmd_plan(args: argparse.Namespace) -> int:
    if args.archive_dir:
        plan = plan_from_archive(args.archive_dir, title=args.title, author=args.author, toc_mode=args.toc_mode)
    else:
        plan = plan_from_manuscript(load_manuscript(args.input))
    if args.output:
        write_json(Path(args.output), plan)
    print(json.dumps(plan, ensure_ascii=False, indent=2))
    return 0


def cmd_make_manuscript(args: argparse.Namespace) -> int:
    output = Path(args.output).expanduser().resolve()
    manuscript = archive_to_manuscript(
        args.archive_dir,
        title=args.title,
        subtitle=args.subtitle,
        author=args.author or "Atlas Skills",
        language=args.language,
        description=args.description,
        publisher=args.publisher,
        cover_image=args.cover_image,
        subjects=parse_subjects(args.subjects),
        include_source_notes=not args.no_source_notes,
        toc_mode=args.toc_mode,
    )
    attach_editable_preface(
        manuscript,
        output.parent,
        preface_mode=resolve_preface_mode(args),
        preface_file=args.preface_file or None,
        audience=args.audience,
        editorial_note=args.editorial_note,
        reading_guidance=args.reading_guidance,
    )
    dump_yaml_or_json(output, manuscript.to_dict())
    print(f"Wrote manuscript: {output}")
    if manuscript.preface:
        print(f"Editable preface: {output.parent / 'front-matter' / 'preface.md'}")
    print(f"TOC mode: {manuscript.metadata.toc_mode}")
    return 0


def cmd_validate_archive(args: argparse.Namespace) -> int:
    result = validate_archive(args.archive_dir)
    print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
    return 0 if result.passed else 2


def cmd_validate_manuscript(args: argparse.Namespace) -> int:
    result = validate_manuscript(load_manuscript(args.input))
    print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
    return 0 if result.passed else 2


def cmd_validate_epub(args: argparse.Namespace) -> int:
    result = validate_epub(args.epub)
    print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
    return 0 if result.passed else 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Build publication-grade EPUB packages from manuscripts or Atlas content archives.")
    sub = parser.add_subparsers(dest="command", required=True)

    build = sub.add_parser("build", help="Build an EPUB from a structured YAML/JSON manuscript")
    build.add_argument("--input", required=True, help="Manuscript .yaml/.yml/.json file")
    add_common_publish_args(build)
    build.add_argument("--fail-on-warnings", action="store_true", help="Treat validation warnings as build blockers")
    build.set_defaults(func=cmd_build)

    archive = sub.add_parser("build-archive", help="Build an EPUB directly from an Atlas content archive")
    archive.add_argument("--archive-dir", required=True, help="Archive directory with manifest.json and content/*.md")
    archive.add_argument("--title", default="", help="Override book title")
    archive.add_argument("--subtitle", default="", help="Book subtitle")
    archive.add_argument("--author", default="", help="Book author")
    archive.add_argument("--language", default="", help="Book language, e.g. zh-CN or en")
    archive.add_argument("--description", default="", help="Book description")
    archive.add_argument("--publisher", default="", help="Publisher name")
    archive.add_argument("--subjects", default="", help="Comma-separated subjects")
    archive.add_argument("--cover-image", default="", help="Path to cover image relative to archive dir or absolute")
    archive.add_argument("--no-source-notes", action="store_true", help="Do not append source URL notes to chapters")
    add_editorial_args(archive)
    add_common_publish_args(archive)
    archive.set_defaults(func=cmd_build_archive)

    make = sub.add_parser("make-manuscript", help="Convert an Atlas content archive to a structured manuscript JSON/YAML")
    make.add_argument("--archive-dir", required=True)
    make.add_argument("--output", required=True)
    make.add_argument("--title", default="")
    make.add_argument("--subtitle", default="")
    make.add_argument("--author", default="")
    make.add_argument("--language", default="")
    make.add_argument("--description", default="")
    make.add_argument("--publisher", default="")
    make.add_argument("--subjects", default="")
    make.add_argument("--cover-image", default="")
    make.add_argument("--no-source-notes", action="store_true")
    add_editorial_args(make)
    make.set_defaults(func=cmd_make_manuscript)

    plan = sub.add_parser("plan", help="Inspect a manuscript or archive and produce a publish plan")
    source = plan.add_mutually_exclusive_group(required=True)
    source.add_argument("--archive-dir")
    source.add_argument("--input")
    plan.add_argument("--title", default="")
    plan.add_argument("--author", default="")
    plan.add_argument("--toc-mode", default="chronological", choices=TOC_MODES)
    plan.add_argument("--output", default="")
    plan.set_defaults(func=cmd_plan)

    va = sub.add_parser("validate-archive", help="Validate an Atlas content archive")
    va.add_argument("--archive-dir", required=True)
    va.set_defaults(func=cmd_validate_archive)

    vm = sub.add_parser("validate-manuscript", help="Validate a structured manuscript")
    vm.add_argument("--input", required=True)
    vm.set_defaults(func=cmd_validate_manuscript)

    ve = sub.add_parser("validate-epub", help="Validate generated EPUB package structure")
    ve.add_argument("--epub", required=True)
    ve.set_defaults(func=cmd_validate_epub)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
