from __future__ import annotations

from bs4 import BeautifulSoup

from ..models import PageMetadata
from ..utils import normalize_whitespace


def _meta_content(soup: BeautifulSoup, *names: str) -> str:
    for name in names:
        tag = soup.find("meta", attrs={"property": name}) or soup.find("meta", attrs={"name": name})
        if tag and tag.get("content"):
            return normalize_whitespace(tag.get("content"))
    return ""


def _first_text(soup: BeautifulSoup, selectors: list[str]) -> str:
    for selector in selectors:
        tag = soup.select_one(selector)
        if tag:
            text = normalize_whitespace(tag.get_text(" ", strip=True))
            if text:
                return text
    return ""


def extract_metadata(soup: BeautifulSoup, source_url: str, final_url: str, status_code: int | None, content_type_header: str) -> PageMetadata:
    title = (
        _meta_content(soup, "og:title", "twitter:title")
        or _first_text(soup, ["h1", "title"])
    )
    if title and "|" in title and not soup.find("h1"):
        title = normalize_whitespace(title.split("|")[0])

    canonical = ""
    canonical_tag = soup.find("link", rel=lambda value: value and "canonical" in value)
    if canonical_tag and canonical_tag.get("href"):
        canonical = canonical_tag.get("href", "").strip()

    author = (
        _meta_content(soup, "author", "article:author", "byl", "parsely-author")
        or _first_text(soup, ["[rel='author']", ".byline", ".author", "[class*='author']"])
    )

    published = (
        _meta_content(soup, "article:published_time", "date", "pubdate", "publish-date", "parsely-pub-date")
        or _first_text(soup, ["time[datetime]"])
    )
    time_tag = soup.select_one("time[datetime]")
    if time_tag and time_tag.get("datetime"):
        published = time_tag.get("datetime", "").strip() or published

    html_tag = soup.find("html")
    language = ""
    if html_tag and html_tag.get("lang"):
        language = html_tag.get("lang", "").strip()

    site_name = _meta_content(soup, "og:site_name", "application-name")
    description = _meta_content(soup, "og:description", "twitter:description", "description")

    return PageMetadata(
        title=title,
        source_url=source_url,
        canonical_url=canonical or final_url,
        author=author,
        published_at=published,
        language=language,
        site_name=site_name,
        description=description,
        status_code=status_code,
        content_type_header=content_type_header,
    )
