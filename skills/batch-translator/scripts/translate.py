#!/usr/bin/env python3
"""Backward-compatible wrapper for the original batch-translator command.

The old command shape was:

    python3 scripts/translate.py --src SRC --dst DST --target-lang 简体中文 --provider gemini

This wrapper now delegates to the structured translation pipeline.
"""
from __future__ import annotations

import argparse
from pathlib import Path

from translation_skill.glossary import load_glossary
from translation_skill.models import TranslationConfig
from translation_skill.pipeline import translate_directory
from translation_skill.providers import provider_names


def main() -> int:
    parser = argparse.ArgumentParser(description="Backward-compatible Markdown directory translator")
    parser.add_argument("--src", required=True, type=Path)
    parser.add_argument("--dst", required=True, type=Path)
    parser.add_argument("--target-lang", required=True)
    parser.add_argument("--source-lang", default="auto")
    parser.add_argument("--provider", default="mock", choices=provider_names())
    parser.add_argument("--model", default=None)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--glob", default="*.md")
    parser.add_argument("--extra-instructions", default="")
    parser.add_argument("--timeout", type=int, default=900)
    parser.add_argument("--retries", type=int, default=3)
    parser.add_argument("--glossary", type=Path, default=None)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    config = TranslationConfig(
        target_lang=args.target_lang,
        source_lang=args.source_lang,
        provider=args.provider,
        model=args.model,
        workers=args.workers,
        timeout=args.timeout,
        retries=args.retries,
        extra_instructions=args.extra_instructions,
        glossary=load_glossary(args.glossary),
        overwrite=args.overwrite,
    )
    results = translate_directory(args.src, args.dst, config, pattern=args.glob, limit=args.limit)
    failed = sum(1 for r in results if r.status == "failed")
    return 0 if not failed else 2


if __name__ == "__main__":
    raise SystemExit(main())
