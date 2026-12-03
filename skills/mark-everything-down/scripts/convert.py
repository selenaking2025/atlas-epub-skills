#!/usr/bin/env python3
"""Convert documents and media into Markdown archives with sibling assets."""

from __future__ import annotations

import argparse
import json
import re
import os
import tempfile
from urllib.parse import unquote, urlsplit
import sys
from pathlib import Path

from markeverythingdown.context import ConversionContext, ConversionError, normalize_markdown
from markeverythingdown.dependencies import check_dependencies, markitdown_required_message
from markeverythingdown.formats.audio import audio_fallback_markdown, is_audio_suffix
from markeverythingdown.formats.docx import convert_docx, extract_docx_assets
from markeverythingdown.formats.epub import convert_epub, extract_epub_assets
from markeverythingdown.formats.html import convert_html_file, extract_html_assets
from markeverythingdown.formats.image import IMAGE_INPUT_SUFFIXES, convert_standalone_image
from markeverythingdown.formats.pdf import convert_pdf, extract_pdf_assets
from markeverythingdown.formats.pptx import convert_pptx, extract_pptx_assets
from markeverythingdown.formats.youtube import is_remote_source, output_stem_for_url
from markeverythingdown.markdown_links import append_unreferenced_assets, rewrite_markdown_image_links
from markeverythingdown.markitdown_engine import convert_with_markitdown


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Convert DOCX, PPTX, EPUB, PDF, HTML, images, audio, or YouTube URLs into Markdown.",
    )
    parser.add_argument("input", nargs="?", help="Input document path, media path, or supported URL")
    parser.add_argument("-o", "--output", type=Path, help="Output Markdown path")
    parser.add_argument("--assets-dir", type=Path, help="Directory for extracted assets")
    parser.add_argument("--manifest", type=Path, help="Output JSON sidecar path")
    parser.add_argument("--engine", choices=["auto", "markitdown", "native"], default="auto", help="Base converter")
    parser.add_argument(
        "--pdf-layout",
        choices=["page", "reading"],
        default="page",
        help="PDF output layout: page preserves PDF pages; reading tries to build a paper-style reading Markdown.",
    )
    parser.add_argument("--no-assets", action="store_true", help="Skip local asset extraction and link rewriting")
    parser.add_argument("--check-dependencies", action="store_true", help="Check Python dependencies and print install guidance")
    parser.add_argument("--list-assets", action="store_true", help="Print extracted asset records")
    args = parser.parse_args(argv)

    if args.check_dependencies:
        return check_dependencies()

    if args.input is None:
        parser.error("input is required unless --check-dependencies is used")

    source = args.input.strip()
    remote_source = is_remote_source(source)
    if remote_source:
        input_path = Path(f"{output_stem_for_url(source)}.url")
        output_path = (args.output.expanduser() if args.output else Path.cwd() / f"{output_stem_for_url(source)}.md").resolve()
    else:
        input_path = Path(source).expanduser().resolve()
        if not input_path.exists():
            print(f"Input not found: {input_path}", file=sys.stderr)
            return 2
        output_path = (args.output.expanduser() if args.output else input_path.with_suffix(".md")).resolve()
        source = str(input_path)

    assets_dir = (
        args.assets_dir.expanduser().resolve()
        if args.assets_dir
        else output_path.with_name(f"{output_path.stem}_assets")
    )
    manifest_path = (
        args.manifest.expanduser().resolve()
        if args.manifest
        else output_path.with_suffix(".assets.json")
    )

    context = ConversionContext(
        input_path=input_path,
        source=source,
        output_path=output_path,
        assets_dir=assets_dir,
        manifest_path=manifest_path,
        engine=args.engine,
        extract_assets=not args.no_assets,
        pdf_layout=args.pdf_layout,
    )

    try:
        markdown = convert_document(context, remote_source=remote_source)
    except ConversionError as exc:
        context.status = "failed"
        context.issues.append(str(exc))
        context.write_manifest()
        print(str(exc), file=sys.stderr)
        return 1

    if not markdown.strip():
        context.status = "failed"
        context.issues.append("Conversion produced no content")
    for link in re.findall(r"!\[[^\]]*\]\(([^)]+)\)", markdown):
        parsed = urlsplit(link.strip("<>"))
        if not parsed.scheme and not (output_path.parent / unquote(parsed.path)).is_file():
            context.status = "partial"
            context.issues.append(f"Missing local image: {link}")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=output_path.parent, delete=False) as staged:
        staged.write(markdown.strip() + "\n")
    os.replace(staged.name, output_path)
    context.write_manifest()

    print(f"Wrote {output_path}")
    print(f"Wrote {manifest_path}")
    if context.assets:
        print(f"Extracted {len(context.assets)} asset(s) to {assets_dir}")
    else:
        print("Extracted 0 assets")

    if context.warnings:
        print("Warnings:")
        for warning in context.warnings:
            print(f"- {warning}")

    if args.list_assets:
        print(json.dumps([asset.__dict__ for asset in context.assets], ensure_ascii=False, indent=2))

    return 0 if context.status == "converted" else 2


def convert_document(context: ConversionContext, *, remote_source: bool = False) -> str:
    if remote_source:
        return convert_remote_source(context)

    suffix = context.input_path.suffix.lower()
    if suffix in {".md", ".markdown", ".txt"}:
        context.used_engine = "native"
        return context.input_path.read_text("utf-8")
    if suffix in IMAGE_INPUT_SUFFIXES:
        context.used_engine = "native"
        return convert_standalone_image(context)
    if suffix == ".pdf" and context.pdf_layout == "reading":
        context.used_engine = "native"
        return convert_pdf(context)

    audio_input = is_audio_suffix(suffix)
    if context.engine != "native":
        markdown = convert_with_markitdown(context)
        if markdown is not None and (markdown or audio_input):
            context.used_engine = "markitdown"
            if audio_input and not markdown.strip():
                context.warnings.append("MarkItDown did not return audio transcript text.")
                markdown = audio_fallback_markdown(context)
            if context.extract_assets:
                extract_assets_for_document(context)
                markdown = rewrite_markdown_image_links(markdown, context)
                markdown = append_unreferenced_assets(markdown, context)
            return normalize_markdown(markdown)
        if context.engine == "markitdown":
            raise ConversionError(markitdown_required_message())
        if audio_input:
            context.used_engine = "native"
            context.warnings.append("Using audio fallback because MarkItDown could not convert the audio file.")
            return audio_fallback_markdown(context)

    context.used_engine = "native"
    if context.engine == "auto":
        context.warnings.append("Using native fallback conversion because markitdown was unavailable or failed.")
    return convert_native_document(context)


def convert_remote_source(context: ConversionContext) -> str:
    if context.engine == "native":
        raise ConversionError("Remote sources require markitdown; --engine native is only for local files.")
    markdown = convert_with_markitdown(context)
    if markdown is None:
        raise ConversionError(markitdown_required_message())
    context.used_engine = "markitdown"
    return normalize_markdown(markdown)


def convert_native_document(context: ConversionContext) -> str:
    suffix = context.input_path.suffix.lower()
    if suffix == ".docx":
        return convert_docx(context)
    if suffix == ".pptx":
        return convert_pptx(context)
    if suffix == ".epub":
        return convert_epub(context)
    if suffix == ".pdf":
        return convert_pdf(context)
    if suffix in {".html", ".htm", ".xhtml"}:
        return convert_html_file(context)
    if is_audio_suffix(suffix):
        raise ConversionError("Audio conversion is provided by markitdown; use --engine auto or --engine markitdown.")
    raise ConversionError(f"Unsupported input type: {suffix or '(no extension)'}")


def extract_assets_for_document(context: ConversionContext) -> None:
    suffix = context.input_path.suffix.lower()
    extractors = {
        ".docx": extract_docx_assets,
        ".pptx": extract_pptx_assets,
        ".epub": extract_epub_assets,
        ".pdf": extract_pdf_assets,
        ".html": extract_html_assets,
        ".htm": extract_html_assets,
        ".xhtml": extract_html_assets,
    }
    extractor = extractors.get(suffix)
    if extractor is None:
        return
    try:
        extractor(context)
    except Exception as exc:
        context.warnings.append(f"Asset extraction failed for {suffix}: {exc}")


if __name__ == "__main__":
    raise SystemExit(main())
