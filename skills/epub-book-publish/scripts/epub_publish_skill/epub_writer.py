from __future__ import annotations

import html
import mimetypes
import re
import uuid
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape as xml_escape

from .assets import AssetRegistry, RegisteredAsset, guess_media_type
from .markdown import markdown_to_html_fragment, strip_title_heading
from .models import BookManuscript, Chapter, Part
from .styles import css_for_profile
from .utils import now_iso, safe_id, slugify


@dataclass
class EpubHtmlItem:
    id: str
    href: str
    title: str
    content: str
    nav_label: str = ""
    is_nav: bool = False


@dataclass
class BuildResult:
    epub_path: Path
    page_count: int
    asset_count: int
    nav_items: list[dict[str, Any]]
    identifier: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "epub_path": str(self.epub_path),
            "page_count": self.page_count,
            "asset_count": self.asset_count,
            "nav_items": self.nav_items,
            "identifier": self.identifier,
        }


def xhtml_document(title: str, body_html: str, language: str) -> str:
    safe_title = html.escape(title)
    lang = html.escape(language or "en")
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xml:lang="{lang}" lang="{lang}">
<head>
  <meta charset="utf-8" />
  <title>{safe_title}</title>
  <link rel="stylesheet" type="text/css" href="../styles/book.css" />
</head>
<body>
{body_html}
</body>
</html>
'''


def title_page_body(manuscript: BookManuscript) -> str:
    meta = manuscript.metadata
    pieces = ["<section class=\"title-page\">"]
    pieces.append(f"<h1>{html.escape(meta.title)}</h1>")
    if meta.subtitle:
        pieces.append(f"<p class=\"subtitle\">{html.escape(meta.subtitle)}</p>")
    pieces.append(f"<p class=\"author\">{html.escape(meta.author)}</p>")
    if meta.publisher:
        pieces.append(f"<p class=\"publisher\">{html.escape(meta.publisher)}</p>")
    pieces.append("</section>")
    return "\n".join(pieces)


def cover_page_body(cover_href: str, title: str) -> str:
    return f'<section class="cover-page"><img src="../{html.escape(cover_href, quote=True)}" alt="{html.escape(title, quote=True)} cover" /></section>'


def chapter_body(chapter: Chapter, title: str, assets: AssetRegistry) -> str:
    pieces = [f"<h1>{html.escape(title)}</h1>"]
    if chapter.summary:
        pieces.append(f'<p class="chapter-summary">{html.escape(chapter.summary)}</p>')
    if chapter.markdown:
        html_body = markdown_to_html_fragment(strip_title_heading(chapter.markdown, title))
        base_dir = Path(chapter.base_dir or ".").expanduser().resolve()
        pieces.append(assets.rewrite_html_images(html_body, base_dir))
    for section in chapter.sections:
        pieces.append(f"<h{section.level}>{html.escape(section.title)}</h{section.level}>")
        html_body = markdown_to_html_fragment(section.markdown)
        base_dir = Path(chapter.base_dir or ".").expanduser().resolve()
        pieces.append(assets.rewrite_html_images(html_body, base_dir))
    return "\n".join(pieces)


def make_item(item_id: str, href: str, title: str, body: str, language: str) -> EpubHtmlItem:
    return EpubHtmlItem(id=safe_id(item_id), href=href, title=title, content=xhtml_document(title, body, language), nav_label=title)


def contents_title(language: str) -> str:
    return "目录" if (language or "").lower().startswith("zh") else "Contents"


def contents_page_body(nav_items: list[dict[str, Any]], title: str) -> str:
    def href_for_contents_page(href: str) -> str:
        # The visible contents page lives under OPS/text/, so links to other
        # text pages should be relative to that directory.
        return href.removeprefix("text/")

    def render_items(items: list[dict[str, Any]]) -> str:
        pieces = ["<ol>"]
        for item in items:
            children = item.get("children") or []
            if children:
                pieces.append(f'<li><span class="toc-part">{html.escape(item["title"])}</span>{render_items(children)}</li>')
            else:
                href = html.escape(href_for_contents_page(item["href"]), quote=True)
                pieces.append(f'<li><a href="{href}">{html.escape(item["title"])}</a></li>')
        pieces.append("</ol>")
        return "\n".join(pieces)

    return f'''<section class="contents-page">
<h1>{html.escape(title)}</h1>
{render_items(nav_items)}
</section>'''


def build_html_items(manuscript: BookManuscript, assets: AssetRegistry) -> tuple[list[EpubHtmlItem], list[dict[str, Any]], list[str]]:
    language = manuscript.metadata.language
    items: list[EpubHtmlItem] = []
    nav: list[dict[str, Any]] = []
    spine: list[str] = []

    title_item = make_item("title-page", "text/title-page.xhtml", manuscript.metadata.title, title_page_body(manuscript), language)
    items.append(title_item)
    spine.append(title_item.id)

    if manuscript.metadata.cover_image:
        cover_path = (manuscript.base_dir / manuscript.metadata.cover_image).expanduser().resolve()
        if cover_path.exists():
            cover_asset = assets.register_cover(cover_path)
            cover_item = make_item("cover-page", "text/cover.xhtml", "Cover", cover_page_body(cover_asset.href, manuscript.metadata.title), language)
            items.append(cover_item)
            spine.insert(0, cover_item.id)
            nav.insert(0, {"title": "Cover", "href": cover_item.href})

    if manuscript.preface:
        preface_item = make_item("preface", "text/preface.xhtml", manuscript.preface.title, chapter_body(manuscript.preface, manuscript.preface.title, assets), language)
        items.append(preface_item)
        spine.append(preface_item.id)
        nav.append({"title": manuscript.preface.title, "href": preface_item.href})

    contents_spine_index = len(spine)
    contents_nav_index = len(nav)
    content_nav: list[dict[str, Any]] = []
    chapter_counter = 1
    for chapter in manuscript.chapters:
        slug = slugify(chapter.slug or chapter.title, f"chapter-{chapter_counter:03d}")
        href = f"text/chapter-{chapter_counter:03d}-{slug[:48]}.xhtml"
        item = make_item(f"chapter-{chapter_counter:03d}", href, chapter.title, chapter_body(chapter, chapter.title, assets), language)
        items.append(item)
        spine.append(item.id)
        content_nav.append({"title": chapter.title, "href": item.href})
        chapter_counter += 1

    for part_index, part in enumerate(manuscript.parts, start=1):
        part_entries: list[dict[str, Any]] = []
        for chapter in part.chapters:
            slug = slugify(chapter.slug or chapter.title, f"chapter-{chapter_counter:03d}")
            href = f"text/chapter-{chapter_counter:03d}-{slug[:48]}.xhtml"
            item = make_item(f"chapter-{chapter_counter:03d}", href, chapter.title, chapter_body(chapter, chapter.title, assets), language)
            items.append(item)
            spine.append(item.id)
            part_entries.append({"title": chapter.title, "href": item.href})
            chapter_counter += 1
        content_nav.append({"title": part.title, "children": part_entries})

    if manuscript.appendices:
        appendix_entries: list[dict[str, Any]] = []
        for appendix in manuscript.appendices:
            slug = slugify(appendix.slug or appendix.title, f"appendix-{chapter_counter:03d}")
            href = f"text/appendix-{chapter_counter:03d}-{slug[:48]}.xhtml"
            item = make_item(f"appendix-{chapter_counter:03d}", href, appendix.title, chapter_body(appendix, appendix.title, assets), language)
            items.append(item)
            spine.append(item.id)
            appendix_entries.append({"title": appendix.title, "href": item.href})
            chapter_counter += 1
        content_nav.append({"title": "Appendices", "children": appendix_entries})

    if content_nav:
        title = contents_title(language)
        contents_item = make_item("contents", "text/contents.xhtml", title, contents_page_body(content_nav, title), language)
        items.append(contents_item)
        spine.insert(contents_spine_index, contents_item.id)
        nav.insert(contents_nav_index, {"title": title, "href": contents_item.href})
    nav.extend(content_nav)

    return items, nav, spine


def nav_html(nav_items: list[dict[str, Any]], title: str, language: str) -> str:
    def render_items(items: list[dict[str, Any]]) -> str:
        pieces = ["<ol>"]
        for item in items:
            if item.get("children"):
                pieces.append(f"<li><span>{html.escape(item['title'])}</span>{render_items(item['children'])}</li>")
            else:
                href = html.escape(item["href"], quote=True)
                pieces.append(f"<li><a href=\"{href}\">{html.escape(item['title'])}</a></li>")
        pieces.append("</ol>")
        return "\n".join(pieces)

    body = f'''<nav epub:type="toc" id="toc">
  <h1>Table of Contents</h1>
  {render_items(nav_items)}
</nav>'''
    return f'''<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" xml:lang="{html.escape(language)}" lang="{html.escape(language)}">
<head>
  <meta charset="utf-8" />
  <title>{html.escape(title)} - Table of Contents</title>
  <link rel="stylesheet" type="text/css" href="styles/book.css" />
</head>
<body>
{body}
</body>
</html>
'''


def ncx_xml(nav_items: list[dict[str, Any]], title: str, identifier: str) -> str:
    counter = 1
    def render_items(items: list[dict[str, Any]], depth: int = 1) -> str:
        nonlocal counter
        pieces: list[str] = []
        for item in items:
            current = counter
            counter += 1
            label = xml_escape(item["title"])
            src = xml_escape(item.get("href", "nav.xhtml"))
            pieces.append(f'<navPoint id="navPoint-{current}" playOrder="{current}"><navLabel><text>{label}</text></navLabel><content src="{src}"/>')
            if item.get("children"):
                pieces.append(render_items(item["children"], depth + 1))
            pieces.append("</navPoint>")
        return "\n".join(pieces)

    return f'''<?xml version="1.0" encoding="UTF-8"?>
<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1">
  <head>
    <meta name="dtb:uid" content="{xml_escape(identifier)}" />
    <meta name="dtb:depth" content="2" />
    <meta name="dtb:totalPageCount" content="0" />
    <meta name="dtb:maxPageNumber" content="0" />
  </head>
  <docTitle><text>{xml_escape(title)}</text></docTitle>
  <navMap>
    {render_items(nav_items)}
  </navMap>
</ncx>
'''


def opf_xml(
    manuscript: BookManuscript,
    identifier: str,
    html_items: list[EpubHtmlItem],
    assets: list[RegisteredAsset],
    spine_ids: list[str],
    css_href: str = "styles/book.css",
) -> str:
    meta = manuscript.metadata
    created = now_iso()
    manifest_items = [
        '<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>',
        '<item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>',
        f'<item id="style" href="{xml_escape(css_href)}" media-type="text/css"/>',
    ]
    for item in html_items:
        manifest_items.append(f'<item id="{xml_escape(item.id)}" href="{xml_escape(item.href)}" media-type="application/xhtml+xml"/>')
    for asset in assets:
        props = f' properties="{xml_escape(asset.properties)}"' if asset.properties else ""
        manifest_items.append(f'<item id="{xml_escape(asset.id)}" href="{xml_escape(asset.href)}" media-type="{xml_escape(asset.media_type)}"{props}/>')
    spine_items = [f'<itemref idref="{xml_escape(item_id)}"/>' for item_id in spine_ids]
    subjects = "\n".join(f"    <dc:subject>{xml_escape(subject)}</dc:subject>" for subject in meta.subjects)
    description = f"    <dc:description>{xml_escape(meta.description)}</dc:description>\n" if meta.description else ""
    publisher = f"    <dc:publisher>{xml_escape(meta.publisher)}</dc:publisher>\n" if meta.publisher else ""
    published = f"    <dc:date>{xml_escape(meta.published)}</dc:date>\n" if meta.published else ""
    rights = f"    <dc:rights>{xml_escape(meta.rights)}</dc:rights>\n" if meta.rights else ""
    subtitle_meta = f"    <meta property=\"dcterms:title\">{xml_escape(meta.title + (': ' + meta.subtitle if meta.subtitle else ''))}</meta>\n" if meta.subtitle else ""
    return f'''<?xml version="1.0" encoding="utf-8"?>
<package xmlns="http://www.idpf.org/2007/opf" unique-identifier="book-id" version="3.0">
  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:opf="http://www.idpf.org/2007/opf">
    <dc:identifier id="book-id">{xml_escape(identifier)}</dc:identifier>
    <dc:title>{xml_escape(meta.title)}</dc:title>
    <dc:creator>{xml_escape(meta.author)}</dc:creator>
    <dc:language>{xml_escape(meta.language)}</dc:language>
{description}{publisher}{published}{rights}{subjects}
    <meta property="dcterms:modified">{created}</meta>
{subtitle_meta}  </metadata>
  <manifest>
    {chr(10).join(manifest_items)}
  </manifest>
  <spine toc="ncx">
    {chr(10).join(spine_items)}
  </spine>
</package>
'''


def container_xml() -> str:
    return '''<?xml version="1.0" encoding="UTF-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
  <rootfiles>
    <rootfile full-path="OPS/content.opf" media-type="application/oebps-package+xml"/>
  </rootfiles>
</container>
'''


def write_epub(manuscript: BookManuscript, output_path: Path | str, css_profile: str = "auto") -> BuildResult:
    out = Path(output_path).expanduser().resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    identifier = manuscript.metadata.identifier or f"urn:uuid:{uuid.uuid4()}"
    assets = AssetRegistry()
    html_items, nav_items, spine_ids = build_html_items(manuscript, assets)
    css = css_for_profile(css_profile, manuscript.metadata.language)
    with zipfile.ZipFile(out, "w") as zf:
        zf.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        zf.writestr("META-INF/container.xml", container_xml(), compress_type=zipfile.ZIP_DEFLATED)
        zf.writestr("OPS/styles/book.css", css, compress_type=zipfile.ZIP_DEFLATED)
        zf.writestr("OPS/nav.xhtml", nav_html(nav_items, manuscript.metadata.title, manuscript.metadata.language), compress_type=zipfile.ZIP_DEFLATED)
        zf.writestr("OPS/toc.ncx", ncx_xml(nav_items, manuscript.metadata.title, identifier), compress_type=zipfile.ZIP_DEFLATED)
        for item in html_items:
            zf.writestr(f"OPS/{item.href}", item.content, compress_type=zipfile.ZIP_DEFLATED)
        for asset in assets.assets:
            zf.writestr(f"OPS/{asset.href}", asset.content, compress_type=zipfile.ZIP_DEFLATED)
        zf.writestr("OPS/content.opf", opf_xml(manuscript, identifier, html_items, assets.assets, spine_ids), compress_type=zipfile.ZIP_DEFLATED)
    return BuildResult(
        epub_path=out,
        page_count=len(html_items),
        asset_count=len(assets.assets),
        nav_items=nav_items,
        identifier=identifier,
    )
