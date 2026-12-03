from __future__ import annotations

import re
from urllib.parse import urljoin

try:
    import html2text  # type: ignore
except Exception:  # pragma: no cover - fallback when dependency is not installed in smoke environments
    html2text = None
from bs4 import BeautifulSoup

from .models import ExtractionOptions


def html_to_markdown(html: str, base_url: str, title: str, options: ExtractionOptions) -> str:
    normalized_html = _normalize_html_for_markdown(html, base_url)
    if html2text is not None:
        h = html2text.HTML2Text()
        h.body_width = options.body_width
        h.ignore_links = options.ignore_links
        h.ignore_images = options.ignore_images
        h.ignore_emphasis = False
        h.protect_links = True
        h.unicode_snob = True
        h.escape_snob = False
        h.mark_code = False
        md = h.handle(normalized_html)
    else:
        md = _fallback_html_to_markdown(normalized_html, options)
    md = normalize_markdown(md)
    if title and not _starts_with_h1(md, title):
        md = f"# {title}\n\n{md.lstrip()}"
    return md.rstrip() + "\n"


def _normalize_html_for_markdown(html: str, base_url: str) -> str:
    soup = BeautifulSoup(html, "lxml")
    for tag in soup.find_all(["a", "img"]):
        attr = "href" if tag.name == "a" else "src"
        value = tag.get(attr)
        if value:
            tag[attr] = urljoin(base_url, value)
    # Preserve alt text fallback for lazy images.
    for img in soup.find_all("img"):
        if not img.get("src"):
            for attr in ["data-src", "data-original", "data-lazy-src", "srcset"]:
                value = img.get(attr)
                if value:
                    img["src"] = urljoin(base_url, value.split()[0].split(",")[0])
                    break
    return str(soup)


def normalize_markdown(md: str) -> str:
    md = md.replace("\r\n", "\n").replace("\r", "\n")
    md = re.sub(r"[ \t]+\n", "\n", md)
    md = re.sub(r"\n{4,}", "\n\n\n", md)
    md = re.sub(r"(?m)^\s*#\s*$", "", md)
    # Remove common empty image artifacts.
    md = re.sub(r"!\[\]\(\s*\)\n?", "", md)
    # Normalize markdown links created with protected angle brackets.
    md = re.sub(r"\((<https?://[^>]+>)\)", lambda m: "(" + m.group(1)[1:-1] + ")", md)
    return md.strip() + "\n"


def _starts_with_h1(md: str, title: str) -> bool:
    first = md.lstrip().split("\n", 1)[0].strip()
    return first.startswith("# ")



def _fallback_html_to_markdown(html: str, options: ExtractionOptions) -> str:
    """Small dependency-free fallback for tests and constrained runtimes.

    It is intentionally conservative. Production installs should use html2text,
    but this keeps the skill usable in a fresh Python environment long enough to
    run smoke tests.
    """
    soup = BeautifulSoup(html, "lxml")
    for tag in soup.find_all(["script", "style", "noscript"]):
        tag.decompose()
    for tag in soup.find_all(["h1", "h2", "h3", "h4", "h5", "h6"]):
        level = int(tag.name[1])
        tag.insert_before("\n" + ("#" * level) + " " + tag.get_text(" ", strip=True) + "\n\n")
        tag.decompose()
    if not options.ignore_images:
        for img in soup.find_all("img"):
            alt = img.get("alt", "")
            src = img.get("src", "")
            img.replace_with(f"![{alt}]({src})")
    else:
        for img in soup.find_all("img"):
            img.decompose()
    for a in soup.find_all("a"):
        text = a.get_text(" ", strip=True)
        href = a.get("href", "")
        if href and text and not options.ignore_links:
            a.replace_with(f"[{text}]({href})")
        else:
            a.replace_with(text)
    blocks = []
    for block in soup.find_all(["p", "li", "pre", "blockquote"]):
        text = block.get_text(" ", strip=True)
        if not text:
            continue
        if block.name == "li":
            text = f"- {text}"
        elif block.name == "pre":
            text = f"```\n{text}\n```"
        elif block.name == "blockquote":
            text = "> " + text.replace("\n", "\n> ")
        blocks.append(text)
    prefix = soup.get_text("\n", strip=False)
    heading_lines = [line.strip() for line in prefix.splitlines() if line.strip().startswith("#")]
    return "\n\n".join(heading_lines + blocks)
