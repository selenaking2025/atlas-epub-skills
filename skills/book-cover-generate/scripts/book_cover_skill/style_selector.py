from __future__ import annotations

from typing import List
from .models import BookBrief, StyleRecommendation
from .style_library import list_styles


def recommend_styles(brief: BookBrief, limit: int = 4) -> List[StyleRecommendation]:
    genre = (brief.genre or "").lower()
    text = " ".join([brief.title, brief.subtitle, brief.synopsis, " ".join(brief.keywords)]).lower()
    recs: list[StyleRecommendation] = []
    for style in list_styles():
        score = 50
        notes: list[str] = []
        if genre in [g.lower() for g in style.suitable_genres]:
            score += 30
            notes.append(f"matches genre '{brief.genre}'")
        for g in style.suitable_genres:
            if g.lower() in text:
                score += 8
                notes.append(f"keyword fit: {g}")
        if any(k in text for k in ["时间", "宇宙", "文明", "memory", "cosmic", "future", "ai", "人工智能"]):
            if "sci-fi" in style.id or "symbolic" in style.id:
                score += 15
                notes.append("fits abstract time/civilization/future themes")
        if any(k in text for k in ["商业", "strategy", "management", "增长", "product", "business"]):
            if "bold-nonfiction" in style.id:
                score += 18
                notes.append("fits market-facing nonfiction")
        if any(k in text for k in ["悬疑", "murder", "crime", "thriller", "秘密", "dark"]):
            if "dark-thriller" in style.id:
                score += 20
                notes.append("fits suspense/thriller mood")
        if brief.language.lower().startswith("zh") and "cultural" in style.id:
            score += 8
            notes.append("supports Chinese publishing hierarchy")
        if not notes:
            notes.append("general editorial cover style")
        reason = style.summary
        recs.append(StyleRecommendation(style.id, style.name, score, reason, notes))
    recs.sort(key=lambda r: r.score, reverse=True)
    return recs[:limit]


def render_recommendations_markdown(brief: BookBrief, recommendations: List[StyleRecommendation]) -> str:
    lines = [
        f"# Cover Style Recommendations: {brief.title}",
        "",
        "Choose one of these four style IDs, then run `generate --style <style-id>`.",
        "",
    ]
    for idx, rec in enumerate(recommendations, 1):
        lines.extend([
            f"## {idx}. {rec.name}",
            "",
            f"- Style ID: `{rec.style_id}`",
            f"- Score: {rec.score}",
            f"- Why: {rec.reason}",
            f"- Fit notes: {', '.join(rec.fit_notes)}",
            "",
        ])
    return "\n".join(lines)
