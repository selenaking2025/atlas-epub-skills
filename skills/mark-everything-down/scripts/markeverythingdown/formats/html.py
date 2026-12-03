from __future__ import annotations

import html
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlparse

from ..context import ConversionContext, markdown_alt, normalize_markdown


class HTMLImageCollector(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.images: list[tuple[str, str | None]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() != "img":
            return
        attrs_dict = {key.lower(): value or "" for key, value in attrs}
        src = attrs_dict.get("src") or attrs_dict.get("data-src")
        if src:
            self.images.append((src, attrs_dict.get("alt") or None))


def extract_html_assets(context: ConversionContext) -> None:
    text = context.input_path.read_text("utf-8", errors="replace")
    collector = HTMLImageCollector()
    collector.feed(text)
    for src, alt in collector.images:
        save_html_image(src, alt, context)


def convert_html_file(context: ConversionContext) -> str:
    text = context.input_path.read_text("utf-8", errors="replace")
    return convert_html_with_optional_markdownify(
        text,
        base_path=str(context.input_path),
        image_resolver=lambda src, alt: save_html_image(src, alt, context),
    )


def save_html_image(src: str, alt: str | None, context: ConversionContext) -> str:
    parsed = urlparse(src)
    if parsed.scheme in {"http", "https"}:
        context.warnings.append(f"Left remote HTML image unchanged: {src}")
        return src
    if parsed.scheme and parsed.scheme != "file":
        context.warnings.append(f"Skipped unsupported HTML image reference: {src}")
        return src

    raw_path = unquote(parsed.path if parsed.scheme == "file" else src)
    image_path = Path(raw_path)
    if not image_path.is_absolute():
        image_path = (context.input_path.parent / image_path).resolve()
    if not image_path.exists():
        context.warnings.append(f"HTML image file not found: {src}")
        return src

    data = image_path.read_bytes()
    asset = context.save_asset(data, str(image_path), suffix=image_path.suffix, alt=alt)
    return asset.file


def convert_html_with_optional_markdownify(text: str, *, base_path: str, image_resolver) -> str:
    try:
        from bs4 import BeautifulSoup  # type: ignore
        import markdownify  # type: ignore
    except ImportError:
        parser = SimpleMarkdownHTMLParser(image_resolver=image_resolver)
        parser.feed(text)
        return parser.markdown()

    soup = BeautifulSoup(text, "html.parser")
    for tag in soup(["script", "style"]):
        tag.extract()
    for image in soup.find_all("img"):
        src = image.get("src") or image.get("data-src")
        if not src:
            continue
        image["src"] = image_resolver(src, image.get("alt"))

    body = soup.find("body") or soup
    return markdownify.markdownify(str(body), heading_style="ATX").strip()


class SimpleMarkdownHTMLParser(HTMLParser):
    def __init__(self, image_resolver):
        super().__init__(convert_charrefs=True)
        self.image_resolver = image_resolver
        self.parts: list[str] = []
        self.href_stack: list[str | None] = []
        self.list_stack: list[str] = []
        self.in_ignored = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = {key.lower(): value or "" for key, value in attrs}
        tag = tag.lower()
        if tag in {"script", "style"}:
            self.in_ignored += 1
            return
        if self.in_ignored:
            return
        if tag in {"p", "div", "section", "article"}:
            self.parts.append("\n\n")
        elif tag in {"br"}:
            self.parts.append("\n")
        elif tag in {"h1", "h2", "h3", "h4", "h5", "h6"}:
            level = int(tag[1])
            self.parts.append(f"\n\n{'#' * level} ")
        elif tag == "img":
            src = attrs_dict.get("src") or attrs_dict.get("data-src")
            alt = attrs_dict.get("alt") or ""
            if src:
                resolved = self.image_resolver(src, alt)
                self.parts.append(f"![{markdown_alt(alt)}]({resolved})")
        elif tag == "a":
            self.href_stack.append(attrs_dict.get("href"))
            self.parts.append("[")
        elif tag in {"ul", "ol"}:
            self.list_stack.append(tag)
            self.parts.append("\n")
        elif tag == "li":
            marker = "1. " if self.list_stack and self.list_stack[-1] == "ol" else "- "
            self.parts.append(f"\n{marker}")
        elif tag in {"th", "td"}:
            self.parts.append(" ")

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in {"script", "style"} and self.in_ignored:
            self.in_ignored -= 1
            return
        if self.in_ignored:
            return
        if tag in {"p", "div", "section", "article", "h1", "h2", "h3", "h4", "h5", "h6"}:
            self.parts.append("\n\n")
        elif tag == "a":
            href = self.href_stack.pop() if self.href_stack else None
            self.parts.append(f"]({href})" if href else "]")
        elif tag in {"ul", "ol"}:
            if self.list_stack:
                self.list_stack.pop()
            self.parts.append("\n")
        elif tag == "tr":
            self.parts.append("\n")
        elif tag in {"th", "td"}:
            self.parts.append(" |")

    def handle_data(self, data: str) -> None:
        if self.in_ignored:
            return
        if data:
            self.parts.append(html.unescape(data))

    def markdown(self) -> str:
        return normalize_markdown("".join(self.parts))
