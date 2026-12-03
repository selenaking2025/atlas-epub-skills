from __future__ import annotations

from pathlib import Path
import hashlib
import json
import shutil
import tempfile
import uuid
from typing import Any, Dict, List
from .models import BookBrief, GenerationResult
from .style_selector import recommend_styles, render_recommendations_markdown
from .style_library import get_style, list_styles
from .concept_planner import plan_concepts
from .prompt_builder import build_prompt_package
from .diversity_guard import diversity_report
from .providers import get_provider
from .providers.base import ProviderRequest
from .utils import ensure_dir, slugify, write_json, write_text
from .validators.brief_validator import validate_brief
from .validators.output_validator import validate_output_image, validate_text_review


def list_styles_data() -> list[dict]:
    return [s.to_dict() for s in list_styles()]


def write_style_recommendations(brief: BookBrief, output_dir: Path, limit: int = 4) -> Dict[str, Any]:
    ensure_dir(output_dir)
    recs = recommend_styles(brief, limit=limit)
    write_json(output_dir / "style-options.json", {
        "status": "style-selection-required",
        "brief": brief.to_dict(),
        "recommendations": [r.to_dict() for r in recs],
        "next_step": "Choose one style ID, then run generate --style <style-id>.",
    })
    write_text(output_dir / "style-options.md", render_recommendations_markdown(brief, recs))
    return {
        "status": "style-selection-required",
        "recommendations": [r.to_dict() for r in recs],
        "output_dir": str(output_dir),
        "next_step": "Choose one style ID, then run generate --style <style-id>.",
    }


def generate_covers(
    brief: BookBrief,
    output_dir: Path,
    style_id: str,
    concepts_count: int = 3,
    provider_name: str = "mock",
    model: str = "",
    base_url: str = "",
    overwrite: bool = False,
    text_reviews: dict | None = None,
) -> Dict[str, Any]:
    ensure_dir(output_dir)
    validation = validate_brief(brief)
    if not validation.passed:
        raise ValueError("Invalid brief: " + "; ".join(validation.errors))

    style = get_style(style_id)
    concepts = plan_concepts(brief, style, count=concepts_count)
    div_report = diversity_report(concepts)
    provider = get_provider(provider_name)
    report_path = output_dir / "reports" / "generation-report.json"
    previous = json.loads(report_path.read_text()) if report_path.exists() else {}
    previous_results = {r["concept_id"]: r for r in previous.get("results", [])}
    packages = [build_prompt_package(brief, c, provider=provider_name) for c in concepts]
    fingerprints = {}
    for package in packages:
        data = package.to_dict()
        data.pop("created_at", None)
        data["model"] = model
        if base_url:
            data["base_url"] = base_url
        fingerprint = hashlib.sha256(json.dumps(data, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
        fingerprints[package.concept.concept_id] = fingerprint
        image = output_dir / "final" / f"{package.concept.concept_id}-{slugify(brief.title)}.png"
        prior = previous_results.get(package.concept.concept_id, {})
        if image.exists() and not overwrite:
            if prior.get("input_sha256") != fingerprint or prior.get("image_sha256") != hashlib.sha256(image.read_bytes()).hexdigest():
                raise ValueError("Existing cover has different or unverified inputs. Use a new output directory or --overwrite to retain a history copy.")
    if overwrite and report_path.exists():
        history = output_dir / ".history" / uuid.uuid4().hex
        for name in ("brief.json", "selected-style.json", "concepts", "prompts", "final", "reports", "notes"):
            source = output_dir / name
            if source.is_dir():
                shutil.copytree(source, history / name)
            elif source.is_file():
                history.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, history / name)

    write_json(output_dir / "brief.json", brief.to_dict())
    write_json(output_dir / "selected-style.json", style.to_dict())
    write_json(output_dir / "concepts" / "concepts.json", {
        "concepts": [c.to_dict() for c in concepts],
        "diversity": div_report,
    })

    results: List[GenerationResult] = []
    for concept, package in zip(concepts, packages):
        prompt_path = output_dir / "prompts" / f"{concept.concept_id}-final-cover-prompt.txt"
        negative_path = output_dir / "prompts" / f"{concept.concept_id}-negative-prompt.txt"
        package_path = output_dir / "prompts" / f"{concept.concept_id}-prompt-package.json"
        write_text(prompt_path, package.positive_prompt)
        write_text(negative_path, package.negative_prompt)
        write_json(package_path, package.to_dict())

        suffix = "png"
        image_path = output_dir / "final" / f"{concept.concept_id}-{slugify(brief.title)}.{suffix}"
        if image_path.exists() and not overwrite:
            val = validate_output_image(image_path, mock=provider_name == "mock")
            results.append(GenerationResult(
                concept_id=concept.concept_id,
                provider=provider_name,
                model=previous_results[concept.concept_id]["model"],
                prompt_path=str(prompt_path),
                image_path=str(image_path),
                metadata_path=str(package_path),
                status="skipped-existing" if val.passed else "failed",
                warnings=val.warnings + val.errors,
                input_sha256=fingerprints[concept.concept_id],
                image_sha256=hashlib.sha256(image_path.read_bytes()).hexdigest(),
                structure_valid=val.passed,
            ))
            continue
        image_path.parent.mkdir(parents=True, exist_ok=True)
        stage = Path(tempfile.mkdtemp(prefix=".cover-", dir=image_path.parent))
        req = ProviderRequest(
            positive_prompt=package.positive_prompt,
            negative_prompt=package.negative_prompt,
            output_path=stage / image_path.name,
            size=package.size,
            model=model,
            metadata={"concept": concept.to_dict(), "brief": brief.to_dict(), "base_url": base_url},
        )
        try:
            provider_result = provider.generate(req)
            val = validate_output_image(provider_result.output_path, mock=provider_name == "mock")
            if val.passed:
                provider_result.output_path.replace(image_path)
                for sidecar in stage.glob("*.txt"):
                    sidecar.replace(image_path.parent / sidecar.name)
        finally:
            shutil.rmtree(stage)
        warnings = list(provider_result.warnings) + validation.warnings + val.warnings
        if not val.passed:
            warnings += val.errors
        results.append(GenerationResult(
            concept_id=concept.concept_id,
            provider=provider_name,
            model=provider_result.model or model or provider_name,
            prompt_path=str(prompt_path),
            image_path=str(image_path) if val.passed else "",
            metadata_path=str(package_path),
            status=provider_result.status if val.passed else "failed",
            warnings=warnings,
            input_sha256=fingerprints[concept.concept_id],
            image_sha256=hashlib.sha256(image_path.read_bytes()).hexdigest() if val.passed else "",
            structure_valid=val.passed,
        ))

    for result in results:
        if provider_name == "mock":
            result.text_review = "not-applicable-mock"
        elif result.structure_valid and (text_reviews or {}).get(result.concept_id):
            check = validate_text_review(Path(result.image_path), brief.cover_text().to_dict(), text_reviews[result.concept_id])
            result.text_review = "passed" if check.passed else "failed"
            result.warnings.extend(check.errors)
    structure_valid = all(r.structure_valid for r in results)
    ready = structure_valid and provider_name != "mock" and all(r.text_review == "passed" for r in results)

    report = {
        "contract": "atlas-book-cover-ai-native-v1",
        "brief": brief.to_dict(),
        "style": style.to_dict(),
        "provider": provider_name,
        "model": model,
        "status": "failed" if not structure_valid or any(r.text_review == "failed" for r in results) else ("mock" if provider_name == "mock" else ("verified" if ready else "needs-text-review")),
        "structure_valid": structure_valid,
        "ready_for_publication": ready,
        "expected_text": brief.cover_text().to_dict(),
        "results": [r.to_dict() for r in results],
        "diversity": div_report,
        "warnings": validation.warnings + div_report.get("warnings", []),
    }
    write_json(output_dir / "reports" / "generation-report.json", report)
    write_text(output_dir / "notes" / "design-rationale.md", render_design_rationale(brief, style_id, concepts, div_report))
    return report


def render_design_rationale(brief: BookBrief, style_id: str, concepts, div_report) -> str:
    style = get_style(style_id)
    text = brief.cover_text()
    lines = [
        f"# Design Rationale: {text.title}",
        "",
        f"- Style: {style.name} (`{style.id}`)",
        f"- Language mode: {text.language}",
        f"- Expected title (verify against image): {text.title}",
        f"- Expected subtitle: {text.subtitle or '(none)'}",
        f"- Expected author: {text.author or '(none)'}",
        "",
        "## Why this style",
        "",
        style.summary,
        "",
        "## Concept variants",
        "",
    ]
    for c in concepts:
        lines.extend([
            f"### {c.concept_id}: {c.concept_title}",
            "",
            f"- Core metaphor: {c.core_metaphor}",
            f"- Composition: {c.composition}",
            f"- Palette: {c.palette}",
            f"- Typography: {c.typography_treatment}",
            "",
        ])
    lines.extend([
        "## Diversity guard",
        "",
        f"Passed: {div_report.get('passed')}",
        f"Warnings: {', '.join(div_report.get('warnings') or []) or 'none'}",
        "",
        "## Important production note",
        "",
        "This skill asks the AI image model to render the final cover text directly inside the image. This matches the current workflow requirement, but real models can still misspell or distort text, especially Chinese. Regenerate or revise if exact typography is not acceptable.",
    ])
    return "\n".join(lines)
