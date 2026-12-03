#!/usr/bin/env python3
"""Backward-compatible entry point for the old epub-book-publish command."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from epub_publish_skill.pipeline import publish_manuscript


def main() -> int:
    parser = argparse.ArgumentParser(description="Build an EPUB book from a YAML or JSON manuscript.")
    parser.add_argument("--input", required=True, help="Path to the manuscript file")
    parser.add_argument("--output", required=True, help="Path to the output .epub file")
    parser.add_argument("--css-profile", default="auto", choices=["auto", "classic", "chinese", "readable"])
    args = parser.parse_args()
    result = publish_manuscript(args.input, output=args.output, css_profile=args.css_profile)
    print(f"Wrote EPUB: {result.epub_path}")
    print(f"Publication package: {result.output_dir}")
    print(f"Quality passed: {result.passed}")
    return 0 if result.passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
