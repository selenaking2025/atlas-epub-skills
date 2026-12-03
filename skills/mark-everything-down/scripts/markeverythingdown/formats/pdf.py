from __future__ import annotations

from ..context import ConversionContext, ConversionError, compact_markdown
from .arxiv import convert_arxiv_pdf_to_reading_markdown
from ..markitdown_engine import convert_with_markitdown


def extract_pdf_assets(context: ConversionContext) -> None:
    try:
        import fitz  # type: ignore
    except ImportError:
        context.warnings.append(
            "PyMuPDF is not installed, so PDF images were not extracted. Install pymupdf for image-aware PDF asset extraction."
        )
        return

    doc = fitz.open(context.input_path)
    for page_index, page in enumerate(doc, start=1):
        for image_index, image_info in enumerate(page.get_images(full=True), start=1):
            xref = image_info[0]
            try:
                image = doc.extract_image(xref)
            except Exception as exc:
                context.warnings.append(f"Could not extract PDF page {page_index} image {image_index}: {exc}")
                continue
            data = image.get("image")
            if not data:
                continue
            extension = "." + image.get("ext", "bin").lower().lstrip(".")
            source = f"page-{page_index}-xref-{xref}"
            context.save_asset(data, source, suffix=extension, page=page_index)


def convert_pdf(context: ConversionContext) -> str:
    if context.pdf_layout == "reading":
        return convert_pdf_reading(context)

    return convert_pdf_pages(context)


def convert_pdf_reading(context: ConversionContext) -> str:
    if context.extract_assets:
        extract_pdf_assets(context)
    try:
        markdown = convert_arxiv_pdf_to_reading_markdown(context)
    except (ValueError, OSError, RuntimeError) as exc:
        context.warnings.append(f"arXiv reading conversion failed; preserving PDF page fallback: {exc}")
        markdown = None
    if markdown is not None:
        return markdown
    context.warnings.append("PDF reading layout is currently best-effort without arXiv source; using page layout fallback.")
    return convert_pdf_pages(context)


def convert_pdf_pages(context: ConversionContext) -> str:
    try:
        import fitz  # type: ignore
    except ImportError:
        context.warnings.append(
            "PyMuPDF is not installed, so PDF images were not extracted. Install pymupdf for image-aware PDF conversion."
        )
        markdown = convert_with_markitdown(context)
        if markdown:
            return markdown
        raise ConversionError("PDF conversion requires PyMuPDF or markitdown to be installed.")

    doc = fitz.open(context.input_path)
    lines = [f"# {context.input_path.stem}", ""]
    for page_index, page in enumerate(doc, start=1):
        lines.append(f"## Page {page_index}")
        text = page.get_text("text").strip()
        if text:
            lines.append(text)
            lines.append("")
        else:
            context.status = "partial"
            context.issues.append(f"Page {page_index} has no extracted text; OCR or visual review is required")
        page_image_links: list[str] = []
        for image_index, image_info in enumerate(page.get_images(full=True) if context.extract_assets else [], start=1):
            xref = image_info[0]
            try:
                image = doc.extract_image(xref)
            except Exception as exc:
                context.warnings.append(f"Could not extract PDF page {page_index} image {image_index}: {exc}")
                continue
            data = image.get("image")
            if not data:
                continue
            extension = "." + image.get("ext", "bin").lower().lstrip(".")
            source = f"page-{page_index}-xref-{xref}"
            asset = context.save_asset(data, source, suffix=extension, page=page_index)
            page_image_links.append(f"![]({asset.file})")
        if page_image_links:
            lines.append(f"### Page {page_index} images")
            lines.extend(page_image_links)
            lines.append("")

    return compact_markdown(lines)
