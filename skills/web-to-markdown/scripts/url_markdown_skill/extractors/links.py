from __future__ import annotations

import re
from dataclasses import dataclass
from urllib.parse import urldefrag, urljoin, urlparse

from bs4 import BeautifulSoup

from ..utils import normalize_whitespace


@dataclass
class DiscoveredLink:
    url: str
    title: str

    def to_dict(self) -> dict[str, str]:
        return {"url": self.url, "title": self.title}


class LinkDiscoverer:
    def discover(
        self,
        html: str,
        base_url: str,
        same_domain: bool = True,
        include_regex: str | None = None,
        exclude_regex: str | None = None,
        max_links: int = 100,
    ) -> list[DiscoveredLink]:
        soup = BeautifulSoup(html, "lxml")
        base_host = urlparse(base_url).netloc.lower()
        include = re.compile(include_regex) if include_regex else None
        exclude = re.compile(exclude_regex) if exclude_regex else None
        seen: set[str] = set()
        links: list[DiscoveredLink] = []
        for anchor in soup.find_all("a", href=True):
            href = anchor.get("href", "").strip()
            if not href or href.startswith(("#", "mailto:", "tel:", "javascript:")):
                continue
            url = urldefrag(urljoin(base_url, href))[0]
            parsed = urlparse(url)
            if parsed.scheme not in {"http", "https", "file"}:
                continue
            if same_domain and parsed.scheme != "file" and parsed.netloc.lower() != base_host:
                continue
            if include and not include.search(url):
                continue
            if exclude and exclude.search(url):
                continue
            title = normalize_whitespace(anchor.get_text(" ", strip=True))
            if not title:
                title = parsed.path.rstrip("/").split("/")[-1] or url
            if url in seen:
                continue
            seen.add(url)
            links.append(DiscoveredLink(url=url, title=title))
            if max_links and len(links) >= max_links:
                break
        return links
