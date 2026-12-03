from __future__ import annotations

import posixpath
import re
import zipfile
from pathlib import Path
from urllib.parse import urlparse
from xml.etree import ElementTree as ET

from ..context import (
    ConversionContext,
    ConversionError,
    compact_markdown,
    markdown_alt,
    markdown_table_cell,
    natural_sort_key,
    normalize_space,
    strip_namespace,
)


PPTX_NS = {
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
}

REL_NS = {"pr": "http://schemas.openxmlformats.org/package/2006/relationships"}


def extract_pptx_assets(context: ConversionContext) -> None:
    if not zipfile.is_zipfile(context.input_path):
        context.warnings.append(f"PPTX asset extraction skipped; not a zip package: {context.input_path}")
        return

    with zipfile.ZipFile(context.input_path) as pptx:
        slide_paths = read_pptx_slide_paths(pptx, context)
        for slide_index, slide_path in enumerate(slide_paths, start=1):
            if slide_path not in pptx.namelist():
                context.warnings.append(f"PPTX slide not found during asset extraction: {slide_path}")
                continue
            slide_root = ET.fromstring(pptx.read(slide_path))
            slide_rels = read_package_relationships(
                pptx,
                relationship_path_for_part(slide_path),
                posixpath.dirname(slide_path),
            )
            extract_pptx_images(slide_root, pptx, slide_rels, context, slide_index)


def convert_pptx(context: ConversionContext) -> str:
    if not zipfile.is_zipfile(context.input_path):
        raise ConversionError(f"Not a valid PPTX zip package: {context.input_path}")

    with zipfile.ZipFile(context.input_path) as pptx:
        slide_paths = read_pptx_slide_paths(pptx, context)
        if not slide_paths:
            raise ConversionError("PPTX contains no readable slides")

        lines = [f"# {context.input_path.stem}", ""]
        for slide_index, slide_path in enumerate(slide_paths, start=1):
            if slide_path not in pptx.namelist():
                context.warnings.append(f"PPTX slide not found in package: {slide_path}")
                continue

            slide_root = ET.fromstring(pptx.read(slide_path))
            slide_rels = read_package_relationships(
                pptx,
                relationship_path_for_part(slide_path),
                posixpath.dirname(slide_path),
            )
            title, text_lines = extract_pptx_slide_text(slide_root)

            heading = f"## Slide {slide_index}"
            if title:
                heading = f"{heading}: {title}"
            lines.append(heading)

            if text_lines:
                lines.extend(text_lines)
                lines.append("")

            for table_lines in extract_pptx_tables(slide_root):
                lines.extend(table_lines)
                lines.append("")

            image_links = extract_pptx_images(slide_root, pptx, slide_rels, context, slide_index)
            if image_links:
                lines.extend(image_links)
                lines.append("")

            notes_lines = extract_pptx_notes(pptx, slide_rels, context)
            if notes_lines:
                lines.append("### Notes")
                lines.extend(notes_lines)
                lines.append("")

    return compact_markdown(lines)


def read_pptx_slide_paths(pptx: zipfile.ZipFile, context: ConversionContext) -> list[str]:
    try:
        presentation_root = ET.fromstring(pptx.read("ppt/presentation.xml"))
    except KeyError:
        context.warnings.append("PPTX presentation.xml not found; falling back to slide filename order.")
        return list_pptx_slides_by_filename(pptx)

    rels = read_package_relationships(pptx, "ppt/_rels/presentation.xml.rels", "ppt")
    slide_paths: list[str] = []
    for slide_id in presentation_root.findall(".//p:sldId", PPTX_NS):
        rel_id = slide_id.attrib.get(f"{{{PPTX_NS['r']}}}id")
        if not rel_id:
            continue
        slide_path = rels.get(rel_id)
        if slide_path:
            slide_paths.append(slide_path)
        else:
            context.warnings.append(f"PPTX slide relationship not found: {rel_id}")

    return slide_paths or list_pptx_slides_by_filename(pptx)


def list_pptx_slides_by_filename(pptx: zipfile.ZipFile) -> list[str]:
    slide_pattern = re.compile(r"^ppt/slides/slide\d+\.xml$")
    return sorted((name for name in pptx.namelist() if slide_pattern.match(name)), key=natural_sort_key)


def read_package_relationships(package: zipfile.ZipFile, rels_path: str, base_dir: str) -> dict[str, str]:
    try:
        root = ET.fromstring(package.read(rels_path))
    except KeyError:
        return {}

    rels: dict[str, str] = {}
    for rel in root.findall("pr:Relationship", REL_NS):
        rel_id = rel.attrib.get("Id")
        target = rel.attrib.get("Target")
        if not rel_id or not target:
            continue
        parsed = urlparse(target)
        if parsed.scheme:
            normalized = target
        elif target.startswith("/"):
            normalized = target.lstrip("/")
        else:
            normalized = posixpath.normpath(posixpath.join(base_dir, target))
        rels[rel_id] = normalized
    return rels


def relationship_path_for_part(part_path: str) -> str:
    directory = posixpath.dirname(part_path)
    filename = posixpath.basename(part_path)
    return posixpath.join(directory, "_rels", f"{filename}.rels")


def extract_pptx_slide_text(slide_root: ET.Element) -> tuple[str | None, list[str]]:
    title: str | None = None
    body_lines: list[str] = []

    for shape in slide_root.findall(".//p:sp", PPTX_NS):
        text_body = shape.find("p:txBody", PPTX_NS)
        if text_body is None:
            continue
        lines = read_pptx_text_body_lines(text_body)
        if not lines:
            continue

        placeholder_type = get_pptx_placeholder_type(shape)
        if title is None and placeholder_type in {"title", "ctrTitle", "subTitle"}:
            title = strip_markdown_list_marker(lines[0])
            body_lines.extend(lines[1:])
        else:
            body_lines.extend(lines)

    return title, body_lines


def read_pptx_text_body_lines(text_body: ET.Element) -> list[str]:
    lines: list[str] = []
    for paragraph in text_body.findall("a:p", PPTX_NS):
        text = extract_pptx_paragraph_text(paragraph)
        if not text:
            continue
        paragraph_props = paragraph.find("a:pPr", PPTX_NS)
        level = 0
        bullet = False
        if paragraph_props is not None:
            level = int(paragraph_props.attrib.get("lvl", "0") or "0")
            bullet = (
                paragraph_props.find("a:buChar", PPTX_NS) is not None
                or paragraph_props.find("a:buAutoNum", PPTX_NS) is not None
            )
        if bullet or level:
            lines.append(f"{'  ' * level}- {text}")
        else:
            lines.append(text)
    return lines


def extract_pptx_paragraph_text(paragraph: ET.Element) -> str:
    parts: list[str] = []
    for child in paragraph:
        local_name = strip_namespace(child.tag)
        if local_name == "r":
            text_node = child.find("a:t", PPTX_NS)
            if text_node is not None and text_node.text:
                parts.append(text_node.text)
        elif local_name == "br":
            parts.append("\n")
        elif local_name == "fld":
            text_node = child.find("a:t", PPTX_NS)
            if text_node is not None and text_node.text:
                parts.append(text_node.text)
    return normalize_space("".join(parts))


def get_pptx_placeholder_type(shape: ET.Element) -> str | None:
    placeholder = shape.find("p:nvSpPr/p:nvPr/p:ph", PPTX_NS)
    if placeholder is None:
        return None
    return placeholder.attrib.get("type")


def strip_markdown_list_marker(value: str) -> str:
    return re.sub(r"^\s*(?:[-*+]|\d+\.)\s+", "", value).strip()


def extract_pptx_tables(slide_root: ET.Element) -> list[list[str]]:
    tables: list[list[str]] = []
    for table in slide_root.findall(".//a:tbl", PPTX_NS):
        rows: list[list[str]] = []
        for table_row in table.findall("a:tr", PPTX_NS):
            cells: list[str] = []
            for cell in table_row.findall("a:tc", PPTX_NS):
                text_body = cell.find("a:txBody", PPTX_NS)
                cell_text = " ".join(read_pptx_text_body_lines(text_body)) if text_body is not None else ""
                cells.append(normalize_space(cell_text))
            if cells:
                rows.append(cells)
        if not rows:
            continue
        width = max(len(row) for row in rows)
        normalized_rows = [row + [""] * (width - len(row)) for row in rows]
        table_lines = [
            "| " + " | ".join(markdown_table_cell(cell) for cell in normalized_rows[0]) + " |",
            "| " + " | ".join("---" for _ in range(width)) + " |",
        ]
        for row in normalized_rows[1:]:
            table_lines.append("| " + " | ".join(markdown_table_cell(cell) for cell in row) + " |")
        tables.append(table_lines)
    return tables


def extract_pptx_images(
    slide_root: ET.Element,
    pptx: zipfile.ZipFile,
    slide_rels: dict[str, str],
    context: ConversionContext,
    slide_index: int,
) -> list[str]:
    image_links: list[str] = []
    seen_rel_ids: set[str] = set()

    for picture in slide_root.findall(".//p:pic", PPTX_NS):
        alt_text = None
        c_nv_pr = picture.find(".//p:cNvPr", PPTX_NS)
        if c_nv_pr is not None:
            alt_text = c_nv_pr.attrib.get("descr") or c_nv_pr.attrib.get("title")
        for blip in picture.findall(".//a:blip", PPTX_NS):
            link = save_pptx_blip(blip, pptx, slide_rels, context, slide_index, alt_text)
            rel_id = pptx_blip_rel_id(blip)
            if rel_id:
                seen_rel_ids.add(rel_id)
            if link and link not in image_links:
                image_links.append(link)

    for blip in slide_root.findall(".//a:blip", PPTX_NS):
        rel_id = pptx_blip_rel_id(blip)
        if rel_id and rel_id in seen_rel_ids:
            continue
        link = save_pptx_blip(blip, pptx, slide_rels, context, slide_index, None)
        if link and link not in image_links:
            image_links.append(link)

    return image_links


def save_pptx_blip(
    blip: ET.Element,
    pptx: zipfile.ZipFile,
    slide_rels: dict[str, str],
    context: ConversionContext,
    slide_index: int,
    alt_text: str | None,
) -> str | None:
    rel_id = pptx_blip_rel_id(blip)
    if not rel_id:
        return None
    target = slide_rels.get(rel_id)
    if not target:
        context.warnings.append(f"PPTX image relationship not found on slide {slide_index}: {rel_id}")
        return None
    parsed = urlparse(target)
    if parsed.scheme in {"http", "https"}:
        context.warnings.append(f"Skipped linked remote PPTX image on slide {slide_index}: {target}")
        return None
    if target not in pptx.namelist():
        context.warnings.append(f"PPTX image file not found in package on slide {slide_index}: {target}")
        return None
    data = pptx.read(target)
    asset = context.save_asset(data, target, suffix=Path(target).suffix, alt=alt_text, page=slide_index)
    return f"![{markdown_alt(alt_text)}]({asset.file})"


def pptx_blip_rel_id(blip: ET.Element) -> str | None:
    return blip.attrib.get(f"{{{PPTX_NS['r']}}}embed") or blip.attrib.get(f"{{{PPTX_NS['r']}}}link")


def extract_pptx_notes(
    pptx: zipfile.ZipFile,
    slide_rels: dict[str, str],
    context: ConversionContext,
) -> list[str]:
    notes_path = next((target for target in slide_rels.values() if "/notesSlides/" in target), None)
    if not notes_path:
        return []
    if notes_path not in pptx.namelist():
        context.warnings.append(f"PPTX notes file not found in package: {notes_path}")
        return []

    notes_root = ET.fromstring(pptx.read(notes_path))
    lines: list[str] = []
    for shape in notes_root.findall(".//p:sp", PPTX_NS):
        placeholder_type = get_pptx_placeholder_type(shape)
        if placeholder_type in {"sldImg", "sldNum", "dt", "hdr", "ftr"}:
            continue
        text_body = shape.find("p:txBody", PPTX_NS)
        if text_body is not None:
            lines.extend(read_pptx_text_body_lines(text_body))
    return lines
