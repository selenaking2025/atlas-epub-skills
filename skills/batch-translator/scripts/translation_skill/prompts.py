from __future__ import annotations

from .glossary import format_glossary
from .models import TranslationConfig

STYLE_GUIDES = {
    "literal": "Prefer accuracy and preserve source structure even if the result is less idiomatic.",
    "fluent": "Translate naturally and idiomatically while preserving meaning and Markdown structure.",
    "publishing": "Translate as a professional editor preparing publishable long-form Markdown. Make it fluent, precise, and readable.",
    "technical": "Use precise technical terminology. Preserve identifiers, API names, commands, and code-related text.",
}


def build_chunk_prompt(
    *,
    chunk: str,
    config: TranslationConfig,
    document_title: str = "",
    chunk_index: int = 1,
    total_chunks: int = 1,
) -> str:
    glossary = format_glossary(config.glossary)
    style = STYLE_GUIDES.get(config.style, STYLE_GUIDES["publishing"])
    glossary_block = f"\nGlossary terms to enforce:\n{glossary}\n" if glossary else ""
    extra = f"\nAdditional user instructions:\n{config.extra_instructions}\n" if config.extra_instructions else ""
    title_line = f"Document title: {document_title}\n" if document_title else ""
    return f"""You are a professional translation editor.
Translate the following Markdown chunk into {config.target_lang}.
Source language: {config.source_lang}.
{title_line}Chunk: {chunk_index}/{total_chunks}.

Style requirement:
{style}
{glossary_block}{extra}
Hard requirements:
1. Output only the translated Markdown chunk. Do not add a preface, explanation, or code fence wrapper.
2. Preserve Markdown syntax, heading levels, list structure, tables, blockquotes, image syntax, and link syntax.
3. Preserve placeholder tokens that look like @@ATLAS_TRANSLATION_PROTECTED_0@@ exactly.
4. Preserve URLs, file paths, code identifiers, commands, timestamps, and machine-readable IDs.
5. Do not omit content. Do not summarize.

SOURCE CHUNK START
{chunk}
SOURCE CHUNK END
"""
