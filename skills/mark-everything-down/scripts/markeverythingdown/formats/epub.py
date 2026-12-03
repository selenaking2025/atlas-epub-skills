from __future__ import annotations

import posixpath
import zipfile
from pathlib import Path
from urllib.parse import unquote, urlparse
from xml.etree import ElementTree as ET

from ..context import (
    IMAGE_SUFFIXES,
    ConversionContext,
    ConversionError,
    decode_bytes,
    first_text,
    normalize_space,
)
from .html import SimpleMarkdownHTMLParser, convert_html_with_optional_markdownify


EPUB_CONTAINER_NS = {
    "c": "urn:oasis:names:tc:opendocument:xmlns:container",
}

OPF_NS = {
    "opf": "http://www.idpf.org/2007/opf",
    "dc": "http://purl.org/dc/elements/1.1/",
}


def extract_epub_assets(context: ConversionContext) -> None:
    if not zipfile.is_zipfile(context.input_path):
        context.warnings.append(f"EPUB asset extraction skipped; not a zip package: {context.input_path}")
        return

    with zipfile.ZipFile(context.input_path) as epub:
        for name in epub.namelist():
            if name.endswith("/") or not is_image_package_path(name):
                continue
            data = epub.read(name)
            context.save_asset(data, name, suffix=Path(name).suffix)


def is_image_package_path(path: str) -> bool:
    return Path(path).suffix.lower() in IMAGE_SUFFIXES


def convert_epub(context: ConversionContext) -> str:
    if not zipfile.is_zipfile(context.input_path):
        raise ConversionError(f"Not a valid EPUB zip package: {context.input_path}")

    with zipfile.ZipFile(context.input_path) as epub:
        opf_path = find_epub_opf_path(epub)
        opf_root = ET.fromstring(epub.read(opf_path))
        metadata = read_epub_metadata(opf_root)
        manifest = read_epub_manifest(opf_root)
        spine = read_epub_spine(opf_root, manifest, opf_path)

        sections: list[str] = []
        title = metadata.get("title") or context.input_path.stem
        sections.append(f"# {title}\n")
        meta_lines = []
        for key in ["creator", "language", "publisher", "date", "identifier", "description"]:
            value = metadata.get(key)
            if value:
                meta_lines.append(f"**{key.capitalize()}:** {value}")
        if meta_lines:
            sections.append("\n".join(meta_lines))

        for chapter_path in spine:
            if chapter_path not in epub.namelist():
                context.warnings.append(f"EPUB spine item not found: {chapter_path}")
                continue
            raw = epub.read(chapter_path)
            markdown = convert_epub_html(raw, chapter_path, epub, context)
            if markdown.strip():
                sections.append(markdown.strip())

    return "\n\n".join(section.strip() for section in sections if section.strip())


def find_epub_opf_path(epub: zipfile.ZipFile) -> str:
    try:
        container = ET.fromstring(epub.read("META-INF/container.xml"))
    except KeyError as exc:
        raise ConversionError("EPUB is missing META-INF/container.xml") from exc

    rootfile = container.find(".//c:rootfile", EPUB_CONTAINER_NS)
    if rootfile is None:
        rootfile = container.find(".//rootfile")
    if rootfile is None:
        raise ConversionError("EPUB container does not declare an OPF rootfile")
    full_path = rootfile.attrib.get("full-path")
    if not full_path:
        raise ConversionError("EPUB OPF rootfile is missing full-path")
    return full_path


def read_epub_metadata(opf_root: ET.Element) -> dict[str, str]:
    metadata: dict[str, str] = {}
    for key in ["title", "creator", "language", "publisher", "date", "description", "identifier"]:
        value = first_text(opf_root, f".//dc:{key}", OPF_NS)
        if value:
            metadata[key] = value
    return metadata


def read_epub_manifest(opf_root: ET.Element) -> dict[str, str]:
    manifest: dict[str, str] = {}
    for item in opf_root.findall(".//opf:manifest/opf:item", OPF_NS):
        item_id = item.attrib.get("id")
        href = item.attrib.get("href")
        if item_id and href:
            manifest[item_id] = unquote(href)
    if not manifest:
        for item in opf_root.findall(".//item"):
            item_id = item.attrib.get("id")
            href = item.attrib.get("href")
            if item_id and href:
                manifest[item_id] = unquote(href)
    return manifest


def read_epub_spine(opf_root: ET.Element, manifest: dict[str, str], opf_path: str) -> list[str]:
    opf_base = posixpath.dirname(opf_path)
    spine: list[str] = []
    itemrefs = opf_root.findall(".//opf:spine/opf:itemref", OPF_NS) or opf_root.findall(".//itemref")
    for itemref in itemrefs:
        idref = itemref.attrib.get("idref")
        href = manifest.get(idref or "")
        if not href:
            continue
        spine.append(posixpath.normpath(posixpath.join(opf_base, href)))
    return spine


def convert_epub_html(raw: bytes, html_path: str, epub: zipfile.ZipFile, context: ConversionContext) -> str:
    text = decode_bytes(raw)
    try:
        return convert_html_with_optional_markdownify(
            text,
            base_path=html_path,
            image_resolver=lambda src, alt: save_epub_image(src, alt, html_path, epub, context),
        )
    except Exception as exc:
        context.warnings.append(f"Falling back to simple EPUB HTML parser for {html_path}: {exc}")
        parser = SimpleMarkdownHTMLParser(
            image_resolver=lambda src, alt: save_epub_image(src, alt, html_path, epub, context),
        )
        parser.feed(text)
        return parser.markdown()


def save_epub_image(
    src: str,
    alt: str | None,
    html_path: str,
    epub: zipfile.ZipFile,
    context: ConversionContext,
) -> str:
    parsed = urlparse(src)
    if parsed.scheme and parsed.scheme not in {"file"}:
        context.warnings.append(f"Skipped non-local EPUB image reference: {src}")
        return src

    clean_src = unquote(parsed.path or src)
    source_path = posixpath.normpath(posixpath.join(posixpath.dirname(html_path), clean_src))
    if source_path not in epub.namelist():
        context.warnings.append(f"EPUB image file not found in package: {source_path}")
        return src

    data = epub.read(source_path)
    asset = context.save_asset(data, source_path, suffix=Path(source_path).suffix, alt=alt)
    return asset.file
