#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from translation_skill.glossary import load_glossary
from translation_skill.models import TranslationConfig
from translation_skill.pipeline import plan_archive, translate_archive, translate_directory, translate_file
from translation_skill.providers import default_model, provider_names
from translation_skill.validators.quality import validate_archive


def build_config(args: argparse.Namespace) -> TranslationConfig:
    glossary = load_glossary(getattr(args, "glossary", None))
    return TranslationConfig(
        target_lang=args.target_lang,
        source_lang=getattr(args, "source_lang", "auto"),
        provider=getattr(args, "provider", "mock"),
        model=getattr(args, "model", None),
        style=getattr(args, "style", "publishing"),
        workers=getattr(args, "workers", 4),
        max_chars_per_chunk=getattr(args, "max_chars_per_chunk", 6000),
        timeout=getattr(args, "timeout", 900),
        retries=getattr(args, "retries", 3),
        extra_instructions=getattr(args, "extra_instructions", ""),
        glossary=glossary,
        overwrite=getattr(args, "overwrite", False),
    )


def add_common_translation_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--target-lang", required=True, help='Target language, e.g. "简体中文", "English", "日本語"')
    parser.add_argument("--source-lang", default="auto", help="Source language label, default: auto")
    parser.add_argument("--provider", default="mock", choices=provider_names())
    parser.add_argument("--model", default=None, help="Provider-specific model. Defaults to provider default.")
    parser.add_argument("--style", default="publishing", choices=["literal", "fluent", "publishing", "technical"])
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--max-chars-per-chunk", type=int, default=6000)
    parser.add_argument("--timeout", type=int, default=900)
    parser.add_argument("--retries", type=int, default=3)
    parser.add_argument("--extra-instructions", default="")
    parser.add_argument("--glossary", type=Path, default=None)
    parser.add_argument("--overwrite", action="store_true", help="Overwrite existing non-empty translated files")


def cmd_translate_archive(args: argparse.Namespace) -> int:
    config = build_config(args)
    result = translate_archive(
        args.archive_dir,
        args.output_dir,
        config,
        pattern=args.glob,
        limit=args.limit,
        copy_assets=not args.no_copy_assets,
    )
    print(json.dumps({
        "manifest": str(args.output_dir / "manifest.json"),
        "quality_passed": result["quality"].get("passed"),
        "documents": result["manifest"].get("documents_total"),
        "failed": result["manifest"].get("documents_failed"),
    }, ensure_ascii=False, indent=2))
    return 0 if result["manifest"].get("documents_failed", 0) == 0 else 2


def cmd_translate_dir(args: argparse.Namespace) -> int:
    config = build_config(args)
    results = translate_directory(args.src, args.dst, config, pattern=args.glob, limit=args.limit)
    failed = sum(1 for r in results if r.status == "failed")
    print(json.dumps({"files": len(results), "failed": failed, "output": str(args.dst)}, ensure_ascii=False, indent=2))
    return 0 if not failed else 2


def cmd_translate_file(args: argparse.Namespace) -> int:
    config = build_config(args)
    result = translate_file(args.src, args.dst, config)
    print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
    return 0 if result.status != "failed" else 2


def cmd_plan(args: argparse.Namespace) -> int:
    plan = plan_archive(args.archive_dir, pattern=args.glob)
    print(json.dumps(plan, ensure_ascii=False, indent=2))
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    report = validate_archive(args.archive_dir)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report.get("passed") else 2


def cmd_providers(args: argparse.Namespace) -> int:
    rows = [{"provider": name, "default_model": default_model(name)} for name in provider_names()]
    print(json.dumps(rows, ensure_ascii=False, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Atlas archive-aware Markdown batch translator")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("translate-archive", help="Translate an atlas-content-archive-v1 directory")
    p.add_argument("--archive-dir", required=True, type=Path)
    p.add_argument("--output-dir", required=True, type=Path)
    p.add_argument("--glob", default="content/*.md", help="Glob relative to archive dir")
    p.add_argument("--limit", type=int, default=0)
    p.add_argument("--no-copy-assets", action="store_true")
    add_common_translation_args(p)
    p.set_defaults(func=cmd_translate_archive)

    p = sub.add_parser("translate-dir", help="Translate a plain Markdown directory")
    p.add_argument("--src", required=True, type=Path)
    p.add_argument("--dst", required=True, type=Path)
    p.add_argument("--glob", default="*.md")
    p.add_argument("--limit", type=int, default=0)
    add_common_translation_args(p)
    p.set_defaults(func=cmd_translate_dir)

    p = sub.add_parser("translate-file", help="Translate one Markdown file")
    p.add_argument("--src", required=True, type=Path)
    p.add_argument("--dst", required=True, type=Path)
    add_common_translation_args(p)
    p.set_defaults(func=cmd_translate_file)

    p = sub.add_parser("plan", help="Inspect archive size and estimated chunks")
    p.add_argument("--archive-dir", required=True, type=Path)
    p.add_argument("--glob", default="content/*.md")
    p.set_defaults(func=cmd_plan)

    p = sub.add_parser("validate", help="Validate translated archive output")
    p.add_argument("--archive-dir", required=True, type=Path)
    p.set_defaults(func=cmd_validate)

    p = sub.add_parser("providers", help="List providers and default models")
    p.set_defaults(func=cmd_providers)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except KeyboardInterrupt:
        print("Interrupted", file=sys.stderr)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
