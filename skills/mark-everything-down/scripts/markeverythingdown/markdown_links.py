from __future__ import annotations

import base64
import mimetypes
import os
import posixpath
import re
from pathlib import Path
from urllib.parse import unquote, urlparse

from .context import (
    IMAGE_SUFFIX_BY_MIME,
    AssetRecord,
    ConversionContext,
    compact_markdown,
    markdown_alt,
    normalize_markdown,
)


def rewrite_markdown_image_links(markdown: str, context: ConversionContext) -> str:
    image_pattern = re.compile(r"!\[([^\]]*)\]\(([^)]*)\)")
    used_asset_files: set[str] = set()

    def local_image_link(alt: str | None, asset: AssetRecord) -> str:
        used_asset_files.add(asset.file)
        return f"![{markdown_alt(alt or asset.alt)}]({asset.file})"

    def replace(match: re.Match[str]) -> str:
        alt = match.group(1)
        target = clean_markdown_link_target(match.group(2))

        data_asset = save_markdown_data_uri(target, alt, context)
        if data_asset is not None:
            return local_image_link(alt, data_asset)

        asset = find_asset_for_markdown_target(target, context.assets)
        if asset is not None:
            return local_image_link(alt, asset)

        if is_unresolved_local_image_target(target, context):
            fallback_asset = find_next_unreferenced_asset(alt, context.assets, used_asset_files)
            if fallback_asset is not None:
                return local_image_link(alt, fallback_asset)

        return match.group(0)

    return image_pattern.sub(replace, markdown)


def clean_markdown_link_target(target: str) -> str:
    value = target.strip()
    if value.startswith("<") and value.endswith(">"):
        value = value[1:-1]
    return value.strip()


def save_markdown_data_uri(target: str, alt: str | None, context: ConversionContext) -> AssetRecord | None:
    if not target.startswith("data:"):
        return None
    match = re.match(r"^data:([^;,]+)?(;base64)?,(.*)$", target, flags=re.DOTALL)
    if not match:
        placeholder_asset = find_asset_for_data_uri_placeholder(alt, context.assets)
        if placeholder_asset is not None:
            return placeholder_asset
        context.warnings.append("Could not parse Markdown data URI image.")
        return None

    mime_type = match.group(1) or "application/octet-stream"
    is_base64 = bool(match.group(2))
    payload = match.group(3)
    try:
        data = base64.b64decode(payload, validate=False) if is_base64 else unquote(payload).encode("utf-8")
    except Exception as exc:
        context.warnings.append(f"Could not decode Markdown data URI image: {exc}")
        return None

    context._data_uri_counter += 1
    suffix = IMAGE_SUFFIX_BY_MIME.get(mime_type) or mimetypes.guess_extension(mime_type) or ".bin"
    return context.save_asset(data, f"markdown-data-uri-{context._data_uri_counter}", suffix=suffix, alt=alt)


def find_asset_for_data_uri_placeholder(alt: str | None, assets: list[AssetRecord]) -> AssetRecord | None:
    if not assets:
        return None
    if alt:
        alt_matches = [asset for asset in assets if asset.alt == alt]
        if len(alt_matches) == 1:
            return alt_matches[0]
    if len(assets) == 1:
        return assets[0]
    return None


def find_next_unreferenced_asset(
    alt: str | None,
    assets: list[AssetRecord],
    used_asset_files: set[str],
) -> AssetRecord | None:
    unused = [asset for asset in assets if asset.file not in used_asset_files]
    if not unused:
        return None
    if alt:
        alt_matches = [asset for asset in unused if asset.alt == alt]
        if len(alt_matches) == 1:
            return alt_matches[0]
    return unused[0] if len(unused) == 1 else None


def is_unresolved_local_image_target(target: str, context: ConversionContext) -> bool:
    if not target or target.startswith("#") or target.startswith("data:"):
        return False
    parsed = urlparse(target)
    if parsed.scheme in {"http", "https", "mailto"}:
        return False
    path = unquote(parsed.path or target)
    if not path:
        return False
    candidate = Path(path)
    possible_paths = [candidate] if candidate.is_absolute() else [
        context.output_path.parent / candidate,
        context.input_path.parent / candidate,
    ]
    return not any(possible_path.exists() for possible_path in possible_paths)


def find_asset_for_markdown_target(target: str, assets: list[AssetRecord]) -> AssetRecord | None:
    if not target or target.startswith("#"):
        return None
    parsed = urlparse(target)
    if parsed.scheme in {"http", "https", "mailto"}:
        return None

    path = unquote(parsed.path or target)
    if not path:
        return None

    normalized = posixpath.normpath(path).lstrip("./")
    basename = posixpath.basename(normalized)
    exact_matches: list[AssetRecord] = []
    basename_matches: list[AssetRecord] = []

    for asset in assets:
        asset_file = posixpath.normpath(asset.file).lstrip("./")
        asset_source = posixpath.normpath(asset.source).lstrip("./")
        if normalized in {asset_file, asset_source}:
            return asset
        if asset_source.endswith(normalized) or normalized.endswith(asset_source):
            exact_matches.append(asset)
        elif basename and posixpath.basename(asset_source) == basename:
            basename_matches.append(asset)

    if len(exact_matches) == 1:
        return exact_matches[0]
    if len(basename_matches) == 1:
        return basename_matches[0]
    return None


def append_unreferenced_assets(markdown: str, context: ConversionContext) -> str:
    unreferenced = [asset for asset in context.assets if asset.file not in markdown]
    if not unreferenced:
        return markdown

    suffix = context.input_path.suffix.lower()
    page_label = "Slide" if suffix == ".pptx" else "Page" if suffix == ".pdf" else None

    lines = [normalize_markdown(markdown), "", "## Extracted Images", ""]
    current_page: int | None = None
    for asset in unreferenced:
        if page_label and asset.page != current_page:
            current_page = asset.page
            if current_page is not None:
                lines.extend([f"### {page_label} {current_page}", ""])
        lines.append(f"![{markdown_alt(asset.alt)}]({asset.file})")
    return compact_markdown(lines)
