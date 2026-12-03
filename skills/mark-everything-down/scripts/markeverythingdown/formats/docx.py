from __future__ import annotations

import posixpath
import re
import zipfile
from pathlib import Path
from typing import Iterable
from xml.etree import ElementTree as ET

from ..context import (
    ConversionContext,
    ConversionError,
    compact_markdown,
    markdown_alt,
    markdown_table_cell,
    normalize_space,
    strip_namespace,
)


WORD_NS = {
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "pic": "http://schemas.openxmlformats.org/drawingml/2006/picture",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "v": "urn:schemas-microsoft-com:vml",
    "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
    "wp": "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing",
}

REL_NS = {"pr": "http://schemas.openxmlformats.org/package/2006/relationships"}


def extract_docx_assets(context: ConversionContext) -> None:
    if not zipfile.is_zipfile(context.input_path):
        context.warnings.append(f"DOCX asset extraction skipped; not a zip package: {context.input_path}")
        return

    with zipfile.ZipFile(context.input_path) as docx:
        rels = read_docx_relationships(docx)
        try:
            root = ET.fromstring(docx.read("word/document.xml"))
        except KeyError:
            context.warnings.append("DOCX asset extraction skipped; word/document.xml not found.")
            return
        for node in root.iter():
            if strip_namespace(node.tag) in {"drawing", "pict"}:
                list(extract_docx_images_from_node(node, docx, rels, context))


def convert_docx(context: ConversionContext) -> str:
    if not zipfile.is_zipfile(context.input_path):
        raise ConversionError(f"Not a valid DOCX zip package: {context.input_path}")

    with zipfile.ZipFile(context.input_path) as docx:
        rels = read_docx_relationships(docx)
        try:
            root = ET.fromstring(docx.read("word/document.xml"))
        except KeyError as exc:
            raise ConversionError("DOCX is missing word/document.xml") from exc

        body = root.find("w:body", WORD_NS)
        if body is None:
            raise ConversionError("DOCX document body not found")

        lines = [f"# {context.input_path.stem}", ""]
        for child in body:
            local_name = strip_namespace(child.tag)
            if local_name == "p":
                paragraph = convert_docx_paragraph(child, docx, rels, context)
                if paragraph:
                    lines.extend(paragraph)
            elif local_name == "tbl":
                table = convert_docx_table(child, docx, rels, context)
                if table:
                    lines.extend(table)

    return compact_markdown(lines)


def read_docx_relationships(docx: zipfile.ZipFile) -> dict[str, str]:
    try:
        root = ET.fromstring(docx.read("word/_rels/document.xml.rels"))
    except KeyError:
        return {}

    rels: dict[str, str] = {}
    for rel in root.findall("pr:Relationship", REL_NS):
        rel_id = rel.attrib.get("Id")
        target = rel.attrib.get("Target")
        if not rel_id or not target:
            continue
        if target.startswith("/"):
            normalized = target.lstrip("/")
        elif target.startswith("word/"):
            normalized = target
        else:
            normalized = posixpath.normpath(posixpath.join("word", target))
        rels[rel_id] = normalized
    return rels


def convert_docx_paragraph(
    paragraph: ET.Element,
    docx: zipfile.ZipFile,
    rels: dict[str, str],
    context: ConversionContext,
) -> list[str]:
    text, image_links = read_docx_inline_content(paragraph, docx, rels, context)
    text = normalize_space(text)
    style = get_docx_paragraph_style(paragraph)

    lines: list[str] = []
    if text:
        heading_level = docx_heading_level(style)
        if heading_level:
            lines.append(f"{'#' * heading_level} {text}")
        elif style and "list" in style.lower():
            lines.append(f"- {text}")
        else:
            lines.append(text)

    lines.extend(image_links)
    if lines:
        lines.append("")
    return lines


def read_docx_inline_content(
    element: ET.Element,
    docx: zipfile.ZipFile,
    rels: dict[str, str],
    context: ConversionContext,
) -> tuple[str, list[str]]:
    text_parts: list[str] = []
    image_links: list[str] = []

    for node in element.iter():
        local_name = strip_namespace(node.tag)
        if local_name == "t" and node.text:
            text_parts.append(node.text)
        elif local_name == "tab":
            text_parts.append("\t")
        elif local_name == "br":
            text_parts.append("\n")
        elif local_name in {"drawing", "pict"}:
            for image_link in extract_docx_images_from_node(node, docx, rels, context):
                if image_link not in image_links:
                    image_links.append(image_link)

    return "".join(text_parts), image_links


def extract_docx_images_from_node(
    node: ET.Element,
    docx: zipfile.ZipFile,
    rels: dict[str, str],
    context: ConversionContext,
) -> Iterable[str]:
    rel_ids: list[str] = []
    alt_text = None

    for doc_pr in node.findall(".//wp:docPr", WORD_NS):
        alt_text = doc_pr.attrib.get("descr") or doc_pr.attrib.get("title") or alt_text

    for blip in node.findall(".//a:blip", WORD_NS):
        rel_id = blip.attrib.get(f"{{{WORD_NS['r']}}}embed") or blip.attrib.get(f"{{{WORD_NS['r']}}}link")
        if rel_id:
            rel_ids.append(rel_id)

    for image_data in node.findall(".//v:imagedata", WORD_NS):
        rel_id = image_data.attrib.get(f"{{{WORD_NS['r']}}}id")
        if rel_id:
            rel_ids.append(rel_id)

    for rel_id in rel_ids:
        target = rels.get(rel_id)
        if not target:
            context.warnings.append(f"DOCX image relationship not found: {rel_id}")
            continue
        try:
            data = docx.read(target)
        except KeyError:
            context.warnings.append(f"DOCX image file not found in package: {target}")
            continue
        asset = context.save_asset(data, target, suffix=Path(target).suffix, alt=alt_text)
        yield f"![{markdown_alt(alt_text)}]({asset.file})"


def get_docx_paragraph_style(paragraph: ET.Element) -> str | None:
    style_node = paragraph.find("w:pPr/w:pStyle", WORD_NS)
    if style_node is None:
        return None
    return style_node.attrib.get(f"{{{WORD_NS['w']}}}val")


def docx_heading_level(style: str | None) -> int | None:
    if not style:
        return None
    normalized = style.lower().replace(" ", "")
    match = re.match(r"heading([1-6])", normalized)
    if match:
        return int(match.group(1))
    if normalized in {"title"}:
        return 1
    return None


def convert_docx_table(
    table: ET.Element,
    docx: zipfile.ZipFile,
    rels: dict[str, str],
    context: ConversionContext,
) -> list[str]:
    rows: list[list[str]] = []
    post_table_images: list[str] = []
    for row in table.findall("w:tr", WORD_NS):
        cells: list[str] = []
        for cell in row.findall("w:tc", WORD_NS):
            cell_parts: list[str] = []
            for paragraph in cell.findall("w:p", WORD_NS):
                text, images = read_docx_inline_content(paragraph, docx, rels, context)
                if normalize_space(text):
                    cell_parts.append(normalize_space(text))
                post_table_images.extend(images)
            cells.append(" ".join(cell_parts))
        if cells:
            rows.append(cells)

    if not rows:
        return []

    width = max(len(row) for row in rows)
    normalized_rows = [row + [""] * (width - len(row)) for row in rows]
    lines = [
        "| " + " | ".join(markdown_table_cell(cell) for cell in normalized_rows[0]) + " |",
        "| " + " | ".join("---" for _ in range(width)) + " |",
    ]
    for row in normalized_rows[1:]:
        lines.append("| " + " | ".join(markdown_table_cell(cell) for cell in row) + " |")
    lines.append("")
    if post_table_images:
        lines.extend(post_table_images)
        lines.append("")
    return lines
