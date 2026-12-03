from __future__ import annotations

import html
import re
from typing import Iterable

try:
    import markdown as markdown_lib
except Exception:  # pragma: no cover
    markdown_lib = None


def normalize_markdown(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"\n{4,}", "\n\n\n", text)
    return text.strip() + "\n" if text.strip() else ""


def strip_title_heading(markdown: str, title: str) -> str:
    lines = markdown.splitlines()
    if not lines:
        return markdown
    clean_title = title.strip().lower()
    first = lines[0].strip()
    if first.startswith("#"):
        candidate = re.sub(r"^#+\s*", "", first).strip().lower()
        if candidate == clean_title:
            return "\n".join(lines[1:]).lstrip()
    return markdown


def protect_math_markup(text: str) -> tuple[str, dict[str, str]]:
    placeholders: dict[str, str] = {}
    counter = 0

    def token(fragment: str) -> str:
        nonlocal counter
        key = f"@@EPUB_MATH_{counter}@@"
        counter += 1
        placeholders[key] = fragment
        return key

    def block(match: re.Match[str]) -> str:
        content = match.group(1).strip()
        return token(f'<pre class="math-block"><code>{html.escape(content)}</code></pre>')

    def inline(match: re.Match[str]) -> str:
        content = match.group(1).strip()
        return token(f'<code class="math-inline">{html.escape(content)}</code>')

    text = re.sub(r"\$\$(.+?)\$\$", block, text, flags=re.DOTALL)
    text = re.sub(r"(?<!\$)\$(?!\$)(.+?)(?<!\$)\$(?!\$)", inline, text, flags=re.DOTALL)
    return text, placeholders


def restore_placeholders(text: str, placeholders: dict[str, str]) -> str:
    for key, value in placeholders.items():
        text = text.replace(key, value)
    return text


def markdown_to_html_fragment(markdown: str) -> str:
    markdown = normalize_markdown(markdown)
    if not markdown:
        return ""
    protected, placeholders = protect_math_markup(markdown)
    if markdown_lib is not None:
        result = markdown_lib.markdown(
            protected,
            extensions=["extra", "fenced_code", "sane_lists", "tables", "toc"],
            output_format="xhtml",
        )
        return restore_placeholders(result, placeholders)
    return restore_placeholders(simple_markdown_to_html(protected), placeholders)


def simple_markdown_to_html(text: str) -> str:
    lines = text.splitlines()
    blocks: list[str] = []
    index = 0
    while index < len(lines):
        line = lines[index]
        stripped = line.strip()
        if not stripped:
            index += 1
            continue
        if stripped.startswith("```"):
            code_lines: list[str] = []
            index += 1
            while index < len(lines) and not lines[index].strip().startswith("```"):
                code_lines.append(lines[index])
                index += 1
            index += 1
            blocks.append(f"<pre><code>{html.escape(chr(10).join(code_lines))}</code></pre>")
            continue
        heading = re.match(r"^(#{1,6})\s+(.*)$", stripped)
        if heading:
            level = len(heading.group(1))
            blocks.append(f"<h{level}>{html.escape(heading.group(2).strip())}</h{level}>")
            index += 1
            continue
        if re.match(r"^[-*]\s+", stripped):
            items = []
            while index < len(lines) and re.match(r"^[-*]\s+", lines[index].strip()):
                items.append(f"<li>{inline_markdown(lines[index].strip()[2:].strip())}</li>")
                index += 1
            blocks.append("<ul>" + "".join(items) + "</ul>")
            continue
        if re.match(r"^\d+\.\s+", stripped):
            items = []
            while index < len(lines) and re.match(r"^\d+\.\s+", lines[index].strip()):
                item = re.sub(r"^\d+\.\s+", "", lines[index].strip())
                items.append(f"<li>{inline_markdown(item)}</li>")
                index += 1
            blocks.append("<ol>" + "".join(items) + "</ol>")
            continue
        if stripped.startswith(">"):
            quote_lines = []
            while index < len(lines) and lines[index].strip().startswith(">"):
                quote_lines.append(re.sub(r"^>\s?", "", lines[index].strip()))
                index += 1
            blocks.append(f"<blockquote><p>{inline_markdown(' '.join(quote_lines))}</p></blockquote>")
            continue
        paragraph_lines = [stripped]
        index += 1
        while index < len(lines):
            nxt = lines[index].strip()
            if not nxt or nxt.startswith("```") or re.match(r"^(#{1,6})\s+", nxt) or re.match(r"^[-*]\s+", nxt) or re.match(r"^\d+\.\s+", nxt) or nxt.startswith(">"):
                break
            paragraph_lines.append(nxt)
            index += 1
        blocks.append(f"<p>{inline_markdown(' '.join(paragraph_lines))}</p>")
    return "\n".join(blocks)


def inline_markdown(text: str) -> str:
    escaped = html.escape(text)
    escaped = re.sub(r"`([^`]+)`", r"<code>\1</code>", escaped)
    escaped = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)
    escaped = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", escaped)
    escaped = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", r'<img alt="\1" src="\2" />', escaped)
    escaped = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', escaped)
    return escaped


def extract_first_heading(markdown: str) -> str:
    for line in markdown.splitlines():
        match = re.match(r"^#\s+(.+)$", line.strip())
        if match:
            return match.group(1).strip()
    return ""


def estimate_word_count(text: str) -> int:
    chinese_chars = re.findall(r"[\u4e00-\u9fff]", text)
    latin_words = re.findall(r"\b[A-Za-z0-9][A-Za-z0-9'_-]*\b", text)
    return len(chinese_chars) + len(latin_words)
