from __future__ import annotations

import hashlib
from typing import List
from .models import BookBrief, CoverConcept, StyleDefinition

GENRE_METAPHORS = {
    "sci-fi": ["fractured hourglass dissolving into stars", "city-shaped neural constellation", "lonely archive tower beneath a black sun", "orbiting memory fragments"],
    "business": ["split compass and rising grid", "bold strategic map made of geometric blocks", "signal arrow cutting through fog", "abstract decision tree"],
    "nonfiction": ["single symbolic object carrying the argument", "layered diagram transformed into poster art", "open doorway of knowledge", "minimal icon with editorial tension"],
    "history": ["eroded map with one vivid route", "ancient seal reinterpreted as modern poster symbol", "timeline folded into a monument", "archive box glowing from within"],
    "thriller": ["keyhole shaped shadow", "single red thread across a dark corridor", "cropped silhouette behind frosted glass", "broken evidence tag"],
    "literary": ["small lonely object with broad emotional space", "abstract landscape shaped by memory", "quiet window with impossible shadow", "folded paper bird in empty room"],
    "poetry": ["thin branch crossing vast paper", "floating ink mark like a moon", "minimal object suspended in silence", "folded light on blank page"],
}

COMPOSITIONS = [
    "central iconic object with disciplined negative space",
    "asymmetrical vertical layout with title as a strong block",
    "large title-led composition with a small symbolic image",
    "framed poster composition with border and inner visual field",
    "split-field composition with image and title in dynamic tension",
    "vertical Chinese title column integrated into the image field",
    "cinematic depth with one tiny human-scale reference",
]

TYPOGRAPHY_TREATMENTS = [
    "title dominant, subtitle clearly smaller, author restrained at bottom",
    "large poster-like title integrated into the composition",
    "vertical title block with premium publishing hierarchy",
    "classic book-cover title panel with image underneath",
    "bold nonfiction title occupying the upper third",
    "quiet literary typography with generous spacing",
]

TEXTURES = [
    "screenprint grain, limited-edition poster texture",
    "matte paper editorial texture",
    "risograph ink softness and slight registration feel",
    "aged print texture without grunge excess",
    "clean premium print surface with subtle grain",
]


def _pick(options: list[str], seed: str, index: int) -> str:
    h = int(hashlib.sha256(f"{seed}:{index}".encode("utf-8")).hexdigest(), 16)
    return options[h % len(options)]


def _metaphors_for(brief: BookBrief) -> list[str]:
    genre = (brief.genre or "nonfiction").lower()
    if genre in GENRE_METAPHORS:
        base = GENRE_METAPHORS[genre]
    elif "fiction" in genre:
        base = GENRE_METAPHORS["literary"]
    else:
        base = GENRE_METAPHORS["nonfiction"]
    if brief.keywords:
        key = brief.keywords[0]
        base = [f"{m} connected to the idea of {key}" for m in base]
    return base


def plan_concepts(brief: BookBrief, style: StyleDefinition, count: int = 3) -> List[CoverConcept]:
    count = max(1, min(count, 6))
    seed = f"{brief.title}|{brief.subtitle}|{brief.genre}|{style.id}"
    metaphors = _metaphors_for(brief)
    concepts: list[CoverConcept] = []
    used: set[tuple[str, str, str]] = set()
    for i in range(count):
        metaphor = _pick(metaphors, seed, i)
        composition_pool = style.composition_patterns + COMPOSITIONS
        composition = _pick(composition_pool, seed, i + 11)
        palette = _pick(style.palette_families, seed, i + 21)
        typography = _pick(TYPOGRAPHY_TREATMENTS, seed, i + 31)
        texture = _pick(TEXTURES + style.visual_traits, seed, i + 41)
        # Enforce visible diversity by rotating if a fingerprint repeats.
        fingerprint = (metaphor, composition, palette)
        adjust = 0
        while fingerprint in used and adjust < 6:
            composition = _pick(composition_pool, seed, i + 51 + adjust)
            palette = _pick(style.palette_families, seed, i + 61 + adjust)
            fingerprint = (metaphor, composition, palette)
            adjust += 1
        used.add(fingerprint)
        concept = CoverConcept(
            concept_id=f"concept-{i+1:02d}",
            style_id=style.id,
            concept_title=f"{style.name} / Variant {i+1}",
            core_metaphor=metaphor,
            main_visual=f"A distinct book-cover visual built around {metaphor}",
            composition=composition,
            palette=palette,
            texture=texture,
            typography_treatment=typography,
            difference_statement=(
                "This concept must differ from sibling covers through its metaphor, composition, palette, and title placement. "
                "Do not reuse a generic centered template."
            ),
            anti_similarity_notes=[
                "Do not reuse the same central object from other concepts.",
                "Do not reuse the same title placement if another concept uses it.",
                "Avoid generic AI-book-cover symmetry unless the selected concept explicitly requires it.",
            ],
        )
        concepts.append(concept)
    return concepts
