from __future__ import annotations

from .models import BookBrief, CoverConcept, PromptPackage
from .style_library import get_style

SIZE_BY_FORMAT = {
    "ebook-cover": "1024x1536",
    "print-front-cover": "1024x1536",
    "full-wrap-cover": "1536x1024",
    "square-preview": "1024x1024",
    "social-preview": "1536x864",
    "wechat-cover": "1536x640",
}


def language_rules(brief: BookBrief) -> str:
    text = brief.cover_text()
    if text.language_family() == "zh":
        return "\n".join([
            "TEXT LANGUAGE RULES:",
            "- Render all visible cover text in Simplified Chinese only.",
            "- Use the Chinese title exactly as the main title.",
            "- Use the Chinese subtitle exactly as the subtitle.",
            "- Do not include the English title anywhere on the cover.",
            "- Do not invent extra English labels, fake logos, fake publisher names, or random Latin letters.",
            "- Prioritize correct Chinese characters and readability over decorative typography.",
        ])
    return "\n".join([
        "TEXT LANGUAGE RULES:",
        "- Render all visible cover text in English only.",
        "- Use the English title exactly as the main title.",
        "- Use the English subtitle exactly as the subtitle.",
        "- Do not include any Chinese text on the cover.",
        "- Do not invent extra slogans, fake awards, fake logos, or publisher names.",
        "- Prioritize exact spelling and readability over decorative typography.",
    ])


def build_positive_prompt(brief: BookBrief, concept: CoverConcept) -> str:
    style = get_style(concept.style_id)
    text = brief.cover_text()
    format_note = {
        "ebook-cover": "vertical front book cover, professional ebook cover ratio, no spine or back cover",
        "print-front-cover": "vertical print front cover with realistic publishing layout, no back cover",
        "full-wrap-cover": "complete wraparound book cover spread including back cover, spine, and front cover; keep spine text legible",
        "square-preview": "square marketing preview based on the final cover design",
        "social-preview": "wide social sharing banner based on the final cover design",
        "wechat-cover": "wide WeChat article cover banner based on the final cover design",
    }.get(brief.format, "vertical front book cover")

    exact_text_lines = [
        "EXACT COVER TEXT TO RENDER INSIDE THE IMAGE:",
        f"- Main title: {text.title}",
    ]
    if text.subtitle:
        exact_text_lines.append(f"- Subtitle: {text.subtitle}")
    if text.author:
        exact_text_lines.append(f"- Author: {text.author}")

    keyword_line = ", ".join(brief.keywords) if brief.keywords else "none provided"
    negative_elements = ", ".join(brief.negative_elements) if brief.negative_elements else "none provided"

    return "\n".join([
        "Create ONE complete final book cover image.",
        "This is AI-native final cover generation: the title, subtitle, and author must be rendered directly inside the image.",
        "Do NOT create a blank poster for later typography. Do NOT leave placeholder text.",
        "",
        f"Book format: {format_note}.",
        f"Book genre: {brief.genre}.",
        f"Audience: {brief.audience}.",
        f"Tone: {brief.tone}.",
        f"Synopsis: {brief.synopsis or 'not provided'}",
        f"Keywords: {keyword_line}",
        "",
        *exact_text_lines,
        "",
        language_rules(brief),
        "",
        "DESIGN LANGUAGE:",
        f"- Style family: {style.name}",
        f"- Style summary: {style.summary}",
        f"- Design language: {style.design_language}",
        f"- Visual traits: {', '.join(style.visual_traits)}",
        "",
        "SELECTED COVER CONCEPT:",
        f"- Concept title: {concept.concept_title}",
        f"- Core metaphor: {concept.core_metaphor}",
        f"- Main visual: {concept.main_visual}",
        f"- Composition: {concept.composition}",
        f"- Palette: {concept.palette}",
        f"- Texture: {concept.texture}",
        f"- Typography treatment: {concept.typography_treatment}",
        "",
        "ANTI-HOMOGENEITY REQUIREMENTS:",
        "- Make this cover visually specific to this book, not a reusable template.",
        "- The core metaphor, composition, color palette, and title placement must feel distinct.",
        "- Avoid making this look like another generic centered-symbol AI cover.",
        f"- Concept difference: {concept.difference_statement}",
        "",
        "QUALITY REQUIREMENTS:",
        "- Professional publishing quality.",
        "- Legible title and subtitle at thumbnail size.",
        "- Clean hierarchy: title largest, subtitle smaller, author clear but secondary.",
        "- Premium printed cover feel, not a cheap template.",
        f"- Avoid these user-provided elements: {negative_elements}",
    ])


def build_negative_prompt(brief: BookBrief, concept: CoverConcept) -> str:
    text = brief.cover_text()
    language_specific = (
        "English words, Latin letters, mixed-language text, untranslated English title"
        if text.language_family() == "zh"
        else "Chinese characters, mixed-language text"
    )
    return ", ".join([
        "garbled text",
        "misspelled title",
        "fake title",
        "placeholder text",
        "lorem ipsum",
        "random letters",
        language_specific,
        "generic template cover",
        "same centered layout as other covers",
        "stock photo look",
        "watermark",
        "fake publisher logo",
        "fake award badge",
        "illegible typography",
        "overcrowded layout",
    ])


def build_prompt_package(brief: BookBrief, concept: CoverConcept, provider: str = "mock") -> PromptPackage:
    size = SIZE_BY_FORMAT.get(brief.format, "1024x1536")
    return PromptPackage(
        brief=brief,
        style_id=concept.style_id,
        concept=concept,
        positive_prompt=build_positive_prompt(brief, concept),
        negative_prompt=build_negative_prompt(brief, concept),
        size=size,
        provider=provider,
    )
