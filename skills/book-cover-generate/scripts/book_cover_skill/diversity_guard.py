from __future__ import annotations

from typing import Iterable
from .models import CoverConcept


def concept_fingerprint(concept: CoverConcept) -> tuple[str, str, str, str]:
    return (
        concept.core_metaphor.strip().lower(),
        concept.composition.strip().lower(),
        concept.palette.strip().lower(),
        concept.typography_treatment.strip().lower(),
    )


def diversity_report(concepts: Iterable[CoverConcept]) -> dict:
    concepts = list(concepts)
    fingerprints = [concept_fingerprint(c) for c in concepts]
    unique = len(set(fingerprints))
    warnings: list[str] = []
    if unique < len(fingerprints):
        warnings.append("Some cover concepts share the same design fingerprint.")
    pairs = []
    for i, a in enumerate(concepts):
        for j, b in enumerate(concepts):
            if j <= i:
                continue
            overlap = sum(1 for x, y in zip(concept_fingerprint(a), concept_fingerprint(b)) if x == y)
            if overlap >= 3:
                warnings.append(f"{a.concept_id} and {b.concept_id} are too similar.")
            pairs.append({"a": a.concept_id, "b": b.concept_id, "matching_dimensions": overlap})
    return {
        "concepts": len(concepts),
        "unique_fingerprints": unique,
        "passed": not warnings,
        "warnings": warnings,
        "pairwise_similarity": pairs,
    }
