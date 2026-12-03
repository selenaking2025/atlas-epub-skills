from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable

from .markdown import estimate_word_count
from .models import BookManuscript, Chapter
from .utils import first_non_empty


@dataclass
class PrefaceDraft:
    title: str
    markdown: str
    mode: str = "professional"


def _is_zh(language: str) -> bool:
    return (language or "").lower().startswith("zh")


def _clean_sentence(text: str, max_len: int = 140) -> str:
    text = re.sub(r"\s+", " ", (text or "").strip())
    if len(text) <= max_len:
        return text
    return text[: max_len - 1].rstrip() + "…"


def _iter_body_chapters(manuscript: BookManuscript) -> list[Chapter]:
    chapters: list[Chapter] = []
    chapters.extend(manuscript.chapters)
    for part in manuscript.parts:
        chapters.extend(part.chapters)
    return chapters


def _chapter_theme_lines(chapters: Iterable[Chapter], language: str, limit: int = 6) -> list[str]:
    result: list[str] = []
    zh = _is_zh(language)
    for index, chapter in enumerate(chapters, start=1):
        summary = _clean_sentence(chapter.summary, 120)
        if zh:
            line = f"- 第 {index} 章《{chapter.title}》"
            if summary:
                line += f"：{summary}"
        else:
            line = f"- Chapter {index}, *{chapter.title}*"
            if summary:
                line += f": {summary}"
        result.append(line)
        if len(result) >= limit:
            break
    return result


def generate_professional_preface(
    manuscript: BookManuscript,
    audience: str = "",
    editorial_note: str = "",
    reading_guidance: str = "",
) -> PrefaceDraft:
    """Create a publishable, editable preface draft from a normalized manuscript.

    This intentionally does not call an LLM. It produces a serious editorial
    draft that users can revise in front-matter/preface.md before rebuilding.
    """
    meta = manuscript.metadata
    chapters = _iter_body_chapters(manuscript)
    chapter_count = len(chapters)
    total_words = sum(estimate_word_count(ch.markdown) for ch in chapters)
    zh = _is_zh(meta.language)
    book_title = meta.title
    subtitle = meta.subtitle
    description = meta.description
    source_contract = meta.source_contract or "content archive"
    archive_name = meta.source_archive.split("/")[-1] if meta.source_archive else "上游内容归档"
    themes = _chapter_theme_lines(chapters, meta.language)

    if zh:
        title = "前言"
        subtitle_text = f"《{book_title}：{subtitle}》" if subtitle else f"《{book_title}》"
        audience_text = audience or "希望系统理解这一主题的读者"
        description_text = description or "本书围绕同一主题下的若干文章展开，试图把分散的内容整理成可以连续阅读、可以反复查阅的知识结构。"
        editorial_note = editorial_note.strip()
        reading_guidance = reading_guidance.strip() or "阅读时不必把每一章都看作彼此孤立的文章。更好的方式，是先把目录当作一条线索：从问题的提出，到方法的展开，再到最终的应用场景，逐步建立完整理解。"
        theme_block = "\n".join(themes) if themes else "- 本书正文由上游内容归档生成，章节将在后续编辑中继续完善。"
        markdown = f"""# {title}

{subtitle_text}不是一组材料的机械拼接，而是一次有意识的内容整理。它来自 `{archive_name}`，经过 Markdown 归档、结构化处理和出版编排，最终形成现在这本可以连续阅读的电子书。

{description_text}

整理这本书时，我们最关心的并不是把网页原文简单搬进 EPUB，而是让这些内容获得更清晰的阅读顺序、更稳定的章节边界和更明确的知识脉络。对于{audience_text}来说，真正有价值的不是单篇文章的信息量，而是这些文章放在一起之后呈现出的整体问题意识。

本书目前共收录 {chapter_count} 个正文章节，约 {total_words} 字。它们大致构成了以下阅读线索：

{theme_block}

{reading_guidance}

{editorial_note + chr(10) + chr(10) if editorial_note else ""}需要说明的是，本书保留了来源信息和章节出处。这样做不是为了增加阅读负担，而是为了让读者在需要时能够回到原始材料，核对上下文，或者继续深入探索。电子书版本提供的是一次重新组织后的阅读入口，而不是对原始来源的替代。

如果你只是想快速了解主题，可以按目录顺序通读；如果你已经熟悉相关背景，也可以把本书当作一份结构化索引，从感兴趣的章节进入。无论采取哪种方式，希望这本书都能帮助你把零散信息转化为更稳定的理解。
"""
        return PrefaceDraft(title=title, markdown=markdown.strip() + "\n")

    title = "Preface"
    display_title = f"*{book_title}: {subtitle}*" if subtitle else f"*{book_title}*"
    audience_text = audience or "readers who want a coherent entry point into this subject"
    description_text = description or "This book gathers a set of related articles and reorganizes them into a continuous reading experience."
    editorial_note = editorial_note.strip()
    reading_guidance = reading_guidance.strip() or "The chapters are best read as a guided sequence rather than as isolated articles: each one adds context for the next and helps build a more complete view of the subject."
    theme_block = "\n".join(themes) if themes else "- The body chapters were generated from the upstream content archive and can be further edited before publication."
    markdown = f"""# {title}

{display_title} is not a mechanical bundle of source pages. It is an editorially organized publication built from `{archive_name}`, normalized into Markdown, arranged into a manuscript, and prepared as an EPUB for focused reading.

{description_text}

The purpose of this edition is not merely to preserve web content. It is to give {audience_text} a clearer path through the material: a sequence of chapters, a stable reading order, and enough source context to make the collection useful beyond a one-time scan.

This edition contains {chapter_count} body chapter{'s' if chapter_count != 1 else ''}, with an estimated length of {total_words} words. The main reading path is:

{theme_block}

{reading_guidance}

{editorial_note + chr(10) + chr(10) if editorial_note else ""}Source information has been preserved where available. That decision is intentional: it allows readers to trace ideas back to their original context while still benefiting from a cleaner, book-like presentation.

Read this book straight through if you want a structured introduction. Use it as a reference if you already know the field. In either case, the goal is the same: to turn scattered material into a coherent, reusable body of knowledge.
"""
    return PrefaceDraft(title=title, markdown=markdown.strip() + "\n")
