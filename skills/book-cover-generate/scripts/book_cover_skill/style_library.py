from __future__ import annotations

from typing import Dict, List

from .models import StyleDefinition


def _style(**kwargs) -> StyleDefinition:
    return StyleDefinition(**kwargs)


STYLE_LIBRARY: Dict[str, StyleDefinition] = {
    "symbolic-poster": _style(
        id="symbolic-poster",
        name="Symbolic Poster",
        summary="概念化主视觉、强符号、限色丝网印刷质感，适合需要高辨识度海报感的书封。",
        design_language="Conceptual poster language: symbolic reinterpretation, limited ink palette, generous negative space, collectible print feel.",
        suitable_genres=["literary", "literary-fiction", "nonfiction", "history", "sci-fi", "philosophy"],
        visual_traits=["single iconic metaphor", "screenprint grain", "limited palette", "strong negative space", "poster-like composition"],
        composition_patterns=["central symbolic object", "large negative space", "framed icon", "geometric silhouette"],
        palette_families=["charcoal + ivory + vermilion", "deep indigo + pale gold + bone", "forest green + black + cream"],
        typography_notes="Bold, integrated, poster-like title typography; text must be rendered directly and clearly inside the cover.",
        avoid=["generic stock-photo cover", "photorealistic author portrait", "overly busy collage"],
    ),
    "minimal-geometric": _style(
        id="minimal-geometric",
        name="Minimal Geometric",
        summary="极简几何与负空间，视觉克制干净，适合文学、社科、思想与商业类书。",
        design_language="Minimal geometric reduction: compact symbolic idea, disciplined grid layout, one memorable focal shape, crisp editorial hierarchy.",
        suitable_genres=["literary", "nonfiction", "business", "memoir", "essay", "academic"],
        visual_traits=["minimal shapes", "visual pun", "quiet premium atmosphere", "large typography zone"],
        composition_patterns=["small central icon", "asymmetric negative space", "split field", "title-dominant vertical block"],
        palette_families=["warm ivory + black + muted red", "dusty blue + cream + charcoal", "sand + dark olive + rust"],
        typography_notes="Clean title hierarchy; Chinese covers should look like refined publishing typography, not social-media poster text.",
        avoid=["template-like centered layouts", "random decorative ornaments"],
    ),
    "screenprint-vintage": _style(
        id="screenprint-vintage",
        name="Screenprint Vintage",
        summary="复古印刷、颗粒纹理与手工纸质感，适合历史、传记、文化与经典文本。",
        design_language="Vintage print aesthetic: risograph and screenprint texture, muted archival ink palette, tactile aged paper grain.",
        suitable_genres=["history", "biography", "culture", "classic", "memoir", "essay"],
        visual_traits=["retro ink texture", "aged paper", "limited edition print feel", "nostalgic palette"],
        composition_patterns=["ornamental frame", "off-center portrait silhouette", "stacked title block", "emblem composition"],
        palette_families=["faded ochre + ink black + brick red", "aged cream + teal + brown", "sepia + navy + parchment"],
        typography_notes="Readable vintage-inspired typography; do not create fake unreadable distressed lettering.",
        avoid=["cheap grunge", "illegible distressed text", "fake watermarks"],
    ),
    "editorial-literary": _style(
        id="editorial-literary",
        name="Editorial Literary",
        summary="高级文学出版封面：克制、留白、隐喻与纸张质感。",
        design_language="Quiet editorial restraint: matte paper texture, generous breathing room, poetic visual metaphor, and strong typographic hierarchy.",
        suitable_genres=["literary", "literary-fiction", "poetry", "essay", "memoir"],
        visual_traits=["quiet metaphor", "matte paper texture", "elegant negative space", "subtle emotional field"],
        composition_patterns=["title-led cover", "small symbolic image", "soft abstract field", "vertical text relationship"],
        palette_families=["off-white + graphite + faded rose", "mist grey + ink blue + warm cream", "clay + ivory + black"],
        typography_notes="Literary hierarchy: title dominant, subtitle measured, author restrained; direct text generation must prioritize exact characters.",
        avoid=["fantasy splash art", "overly cinematic photorealism"],
    ),
    "bold-nonfiction": _style(
        id="bold-nonfiction",
        name="Bold Nonfiction",
        summary="大标题、强图形、明确主题，适合商业、方法论、科技与知识类非虚构。",
        design_language="High-clarity nonfiction design: commanding typography, bold graphic contrast, and an immediately legible central concept.",
        suitable_genres=["business", "nonfiction", "technology", "self-help", "management", "education"],
        visual_traits=["large title block", "bold geometric visual", "high readability", "market-ready clarity"],
        composition_patterns=["big title top", "diagonal graphic system", "two-tone split", "symbol plus title grid"],
        palette_families=["black + electric blue + white", "cream + red + navy", "yellow + charcoal + white"],
        typography_notes="The title should be immediately readable at thumbnail size; subtitle smaller but still legible.",
        avoid=["generic corporate stock photo", "overcomplicated metaphors"],
    ),
    "atmospheric-sci-fi": _style(
        id="atmospheric-sci-fi",
        name="Atmospheric Sci-Fi",
        summary="克制而宏大的科幻感：宇宙尺度、文明、记忆、机器与时间的抽象视觉。",
        design_language="Architectural and cosmic abstraction: layered atmospheric depth, monumental scale, controlled mystery, limited cinematic color.",
        suitable_genres=["sci-fi", "technology", "future", "speculative", "fantasy"],
        visual_traits=["cosmic abstraction", "architectural silhouette", "glowing symbolic form", "deep atmosphere"],
        composition_patterns=["vast negative space", "tiny human scale", "floating symbolic structure", "vertical cosmic axis"],
        palette_families=["deep indigo + cyan + pale gold", "black + violet + silver", "midnight blue + orange ember + cream"],
        typography_notes="Futuristic but readable; avoid random glyphs, fake alien text, or distorted Chinese characters.",
        avoid=["cyberpunk cliche unless requested", "random neon city", "illegible pseudo text"],
    ),
    "dark-thriller": _style(
        id="dark-thriller",
        name="Dark Thriller",
        summary="悬疑、惊悚、犯罪题材：高对比、阴影轮廓与隐喻图形，避免廉价恐怖风。",
        design_language="Controlled noir tension: sharp silhouette, dramatic shadow interplay, restricted palette, and an unsettling focal metaphor.",
        suitable_genres=["thriller", "crime", "mystery", "horror", "noir"],
        visual_traits=["high contrast", "shadow silhouette", "ominous symbol", "controlled tension"],
        composition_patterns=["vertical shadow corridor", "single threatening object", "cropped face silhouette", "negative-space reveal"],
        palette_families=["black + blood red + bone", "deep green + fog grey + white", "navy + amber + black"],
        typography_notes="Sharp thriller typography; text must remain clear and not be swallowed by shadow.",
        avoid=["gore", "cheap horror poster", "unreadable scratched letters"],
    ),
    "cultural-poster": _style(
        id="cultural-poster",
        name="Cultural Editorial",
        summary="中文文化、历史与思想类内容，融合现代东方审美与克制的出版排版。",
        design_language="Modern East Asian editorial sensibility: symbolic restraint, tactile paper surface, balanced negative space, culturally grounded composition.",
        suitable_genres=["culture", "history", "essay", "nonfiction", "philosophy", "literary"],
        visual_traits=["modern Chinese editorial design", "restrained cultural symbol", "paper texture", "quiet authority"],
        composition_patterns=["vertical Chinese title block", "symbol with broad margins", "ink-like abstract shape", "museum-poster framing"],
        palette_families=["rice paper + ink black + cinnabar", "jade green + cream + gold", "warm grey + dark brown + red seal"],
        typography_notes="Chinese-only covers should use natural Chinese publishing hierarchy; no English unless explicitly requested.",
        avoid=["tourist cliche", "random calligraphy", "fake ancient seals"],
    ),
    "classic-book": _style(
        id="classic-book",
        name="Classic Book Cover",
        summary="经典出版感：规整的丛书网格与克制插图，适合经典文本、哲学与学术系列。",
        design_language="Timeless publishing grid: disciplined panel proportions, series-friendly structure, restrained illustration, and understated editorial typography.",
        suitable_genres=["classic", "literary", "academic", "philosophy", "poetry"],
        visual_traits=["classic grid", "restrained illustration", "series-ready typography", "timeless palette"],
        composition_patterns=["top title panel", "center image panel", "bottom author line", "bordered frame"],
        palette_families=["cream + black + one accent", "oxblood + ivory + dark brown", "navy + parchment + gold"],
        typography_notes="Classic hierarchy; ensure title, subtitle, and author are all visible and not decorative filler.",
        avoid=["modern app icon look", "random gradients"],
    ),
}


def normalize_style_id(style_id: str) -> str:
    return (style_id or "").strip().lower()


def get_style(style_id: str) -> StyleDefinition:
    normalized = normalize_style_id(style_id)
    if normalized not in STYLE_LIBRARY:
        raise KeyError(f"Unknown style id: {style_id}")
    return STYLE_LIBRARY[normalized]


def list_styles() -> List[StyleDefinition]:
    return list(STYLE_LIBRARY.values())
