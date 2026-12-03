from __future__ import annotations

import copy
from dataclasses import replace

from bs4 import BeautifulSoup, Tag

from ..models import ExtractedArticle, ExtractionOptions, FetchResult
from ..utils import normalize_whitespace
from .metadata import extract_metadata

REMOVE_SELECTORS = [
    "script", "style", "noscript", "iframe", "svg", "canvas",
    "nav", "header", "footer", "aside", "form",
    ".cookie", ".cookies", ".cookie-banner", ".consent", ".newsletter", ".subscribe",
    ".share", ".social", ".related", ".recommended", ".advertisement", ".ads", ".ad",
    "[role='banner']", "[role='navigation']", "[role='complementary']", "[aria-label*='cookie' i]",
]

ARTICLE_CANDIDATES = [
    "article",
    "main article",
    "main",
    "[role='main']",
    ".post-content",
    ".entry-content",
    ".article-content",
    ".article-body",
    ".content-body",
    ".post-body",
    ".markdown-body",
    ".prose",
]


class ArticleExtractor:
    def __init__(self, options: ExtractionOptions):
        self.options = options

    def extract(self, result: FetchResult, title_override: str | None = None) -> ExtractedArticle:
        soup = BeautifulSoup(result.text, "lxml")
        metadata = extract_metadata(
            soup,
            source_url=result.url,
            final_url=result.final_url,
            status_code=result.status_code,
            content_type_header=result.headers.get("Content-Type", ""),
        )
        if title_override:
            metadata.title = title_override

        cleaned = self._clean_soup(soup)
        selected, mode, hints = self._select_body(cleaned)
        text = normalize_whitespace(selected.get_text(" ", strip=True)) if selected else ""
        if not metadata.title:
            h1 = selected.find("h1") if selected else None
            if h1:
                metadata.title = normalize_whitespace(h1.get_text(" ", strip=True))
            if not metadata.title:
                metadata.title = "Untitled"
        metadata = replace(metadata, extraction_mode=mode, selector=self.options.selector or "")
        return ExtractedArticle(
            html=str(selected or cleaned),
            text=text,
            metadata=metadata,
            extraction_mode=mode,
            quality_hints=hints,
        )

    def _clean_soup(self, soup: BeautifulSoup) -> BeautifulSoup:
        cloned = copy.deepcopy(soup)
        for selector in REMOVE_SELECTORS:
            for tag in cloned.select(selector):
                tag.decompose()
        return cloned

    def _select_body(self, soup: BeautifulSoup) -> tuple[Tag, str, list[str]]:
        mode = self.options.mode or "auto"
        hints: list[str] = []

        if self.options.selector:
            tag = soup.select_one(self.options.selector)
            if tag:
                return tag, "selector", hints
            hints.append(f"selector not found: {self.options.selector}")
            if mode == "selector":
                raise ValueError(f"CSS selector not found: {self.options.selector}")

        if mode == "full":
            return soup.body or soup, "full", hints

        if mode in {"article", "main"}:
            selector = "article" if mode == "article" else "main"
            tag = soup.select_one(selector)
            if tag:
                return tag, mode, hints
            hints.append(f"{mode} element not found; using readability fallback")

        if mode in {"auto", "readability", "article", "main", "selector"}:
            best = self._best_candidate(soup)
            if best:
                text_len = len(best.get_text(" ", strip=True))
                if text_len < self.options.min_text_chars:
                    hints.append(f"short extraction: {text_len} chars")
                return best, "readability", hints

        body = soup.body or soup
        hints.append("fallback to full body")
        return body, "full", hints

    def _best_candidate(self, soup: BeautifulSoup) -> Tag | None:
        for selector in ARTICLE_CANDIDATES:
            tag = soup.select_one(selector)
            if tag and len(normalize_whitespace(tag.get_text(" ", strip=True))) >= 120:
                return tag

        candidates: list[tuple[float, Tag]] = []
        for tag in soup.find_all(["article", "main", "section", "div"]):
            text = normalize_whitespace(tag.get_text(" ", strip=True))
            if len(text) < 120:
                continue
            p_count = len(tag.find_all("p"))
            heading_count = len(tag.find_all(["h1", "h2", "h3"]))
            link_text = " ".join(a.get_text(" ", strip=True) for a in tag.find_all("a"))
            link_density = len(link_text) / max(len(text), 1)
            score = len(text) + (p_count * 80) + (heading_count * 40) - (link_density * 500)
            candidates.append((score, tag))
        if not candidates:
            return soup.body or soup
        candidates.sort(key=lambda item: item[0], reverse=True)
        return candidates[0][1]
