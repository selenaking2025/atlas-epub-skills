from __future__ import annotations

import shutil
import json
import time
import urllib.error
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from .frontmatter import join_frontmatter, parse_scalar_frontmatter, split_frontmatter, update_frontmatter
from .manifest import (
    copy_archive_support_files,
    discover_archive_documents,
    discover_directory_documents,
    load_source_manifest,
    write_index,
    write_translated_manifest,
)
from .markdown import normalize_markdown, protect_markdown, restore_markdown, split_chunks
from .models import SourceDocument, TranslationConfig, TranslationResult
from .prompts import build_chunk_prompt
from .providers import create_provider, default_model
from .utils import sha256_text, utc_now_iso, write_json, write_text
from .validators.quality import validate_archive, validate_markdown_translation


def translation_fingerprint(config: TranslationConfig) -> str:
    settings = {key: getattr(config, key) for key in (
        "target_lang", "source_lang", "provider", "style", "extra_instructions", "glossary", "preserve_frontmatter", "max_chars_per_chunk",
    )}
    settings["model"] = config.model or default_model(config.provider)
    settings["prompt_revision"] = 1
    return sha256_text(json.dumps(settings, sort_keys=True, ensure_ascii=False))


def translate_markdown_text(text: str, config: TranslationConfig, *, title: str = "") -> tuple[str, list[str], int]:
    frontmatter, body = split_frontmatter(text)
    protected = protect_markdown(body)
    chunks = split_chunks(protected.text, config.max_chars_per_chunk)
    provider = create_provider(config.provider, config.model, config.timeout)
    translated_chunks: list[str] = []
    warnings: list[str] = []
    for idx, chunk in enumerate(chunks, 1):
        prompt = build_chunk_prompt(
            chunk=chunk,
            config=config,
            document_title=title,
            chunk_index=idx,
            total_chunks=len(chunks),
        )
        last_err: Exception | str | None = None
        for attempt in range(config.retries):
            try:
                translated_chunks.append(provider.translate(prompt))
                last_err = None
                break
            except urllib.error.HTTPError as exc:
                try:
                    body_err = exc.read().decode("utf-8")[:500]
                except Exception:
                    body_err = ""
                last_err = RuntimeError(f"HTTP {exc.code}: {body_err}")
            except Exception as exc:  # noqa: BLE001
                last_err = exc
            time.sleep((2 ** attempt) * 2)
        if last_err is not None:
            raise RuntimeError(f"chunk {idx}/{len(chunks)} failed: {last_err}")
    translated_body = restore_markdown("\n\n".join(translated_chunks), protected.placeholders)
    translated_body = normalize_markdown(translated_body)
    fm_updates = {
        "translated_language": config.target_lang,
        "translated_at": utc_now_iso(),
        "translation_provider": config.provider,
        "translation_model": config.model or default_model(config.provider),
        "source_sha256": sha256_text(text),
        "translation_config_sha256": translation_fingerprint(config),
    }
    if frontmatter and config.preserve_frontmatter:
        frontmatter = update_frontmatter(frontmatter, fm_updates)
        output = join_frontmatter(frontmatter, translated_body)
    else:
        output = join_frontmatter("\n".join(f"{k}: {v}" for k, v in fm_updates.items()), translated_body)
    warnings.extend(validate_markdown_translation(text, output))
    return output, warnings, len(chunks)


def translate_document(doc: SourceDocument, config: TranslationConfig, output_root: Path | None = None) -> TranslationResult:
    source_text = doc.source_path.read_text(encoding="utf-8")
    if doc.output_path.exists() and doc.output_path.stat().st_size > 0 and not config.overwrite:
        output_text = doc.output_path.read_text(encoding="utf-8")
        meta = parse_scalar_frontmatter(split_frontmatter(output_text)[0])
        if (meta.get("source_sha256") == sha256_text(source_text)
                and meta.get("translation_config_sha256") == translation_fingerprint(config)
                and not validate_markdown_translation(source_text, output_text)):
            return TranslationResult(
            source_path=str(doc.source_path),
            output_path=str(doc.output_path if output_root is None else doc.output_path.relative_to(output_root)),
            status="skipped",
            source_sha256=sha256_text(source_text),
            output_sha256=sha256_text(output_text),
            source_chars=len(source_text),
            output_chars=len(output_text),
            chunks=0,
            warnings=validate_markdown_translation(source_text, output_text),
            )
    source_text = doc.source_path.read_text(encoding="utf-8")
    try:
        output_text, warnings, chunks = translate_markdown_text(source_text, config, title=doc.title)
        doc.output_path.parent.mkdir(parents=True, exist_ok=True)
        write_text(doc.output_path, output_text)
        return TranslationResult(
            source_path=str(doc.source_path),
            output_path=str(doc.output_path if output_root is None else doc.output_path.relative_to(output_root)),
            status="translated",
            source_sha256=sha256_text(source_text),
            output_sha256=sha256_text(output_text),
            source_chars=len(source_text),
            output_chars=len(output_text),
            chunks=chunks,
            warnings=warnings,
        )
    except Exception as exc:  # noqa: BLE001
        return TranslationResult(
            source_path=str(doc.source_path),
            output_path=str(doc.output_path if output_root is None else doc.output_path.relative_to(output_root)),
            status="failed",
            source_sha256=sha256_text(source_text),
            source_chars=len(source_text),
            error=str(exc),
        )


def run_documents(docs: list[SourceDocument], config: TranslationConfig, *, output_root: Path | None = None) -> list[TranslationResult]:
    results: list[TranslationResult] = []
    print(
        f"provider={config.provider} model={config.model or default_model(config.provider)} "
        f"workers={config.workers} todo={len(docs)} target={config.target_lang}",
        flush=True,
    )
    with ThreadPoolExecutor(max_workers=max(1, config.workers)) as executor:
        futures = {executor.submit(translate_document, doc, config, output_root): doc for doc in docs}
        for idx, future in enumerate(as_completed(futures), 1):
            result = future.result()
            results.append(result)
            label = "OK" if result.status in {"translated", "skipped"} else "FAIL"
            print(f"[{idx}/{len(docs)}] {label} {Path(result.source_path).name} {result.status}", flush=True)
    order = {str(doc.source_path): index for index, doc in enumerate(docs)}
    return sorted(results, key=lambda r: order[r.source_path])


def _augment_copied_metadata(
    output_dir: Path,
    docs: list[SourceDocument],
    results: list[TranslationResult],
    config: TranslationConfig,
    provider_model: str,
) -> None:
    result_by_source = {Path(r.source_path).resolve(): r for r in results}
    for doc in docs:
        if doc.metadata_path is None:
            continue
        out_meta = output_dir / "metadata" / (doc.metadata_path.stem + ".json")
        if not out_meta.exists():
            continue
        try:
            data = __import__("json").loads(out_meta.read_text(encoding="utf-8"))
        except Exception:
            continue
        result = result_by_source.get(doc.source_path.resolve())
        data["translation"] = {
            "skill": "atlas-batch-translator",
            "target_language": config.target_lang,
            "provider": config.provider,
            "model": provider_model,
            "status": result.status if result else "unknown",
            "translated_at": utc_now_iso(),
            "output_path": result.output_path if result else "",
        }
        write_json(out_meta, data)


def translate_archive(
    archive_dir: Path,
    output_dir: Path,
    config: TranslationConfig,
    *,
    pattern: str = "content/*.md",
    limit: int = 0,
    copy_assets: bool = True,
) -> dict:
    archive_dir = archive_dir.resolve()
    output_dir = output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    docs = discover_archive_documents(archive_dir, output_dir, pattern=pattern, limit=limit)
    copy_archive_support_files(archive_dir, output_dir, copy_assets=copy_assets)
    results = run_documents(docs, config, output_root=output_dir)
    provider_model = config.model or default_model(config.provider)
    _augment_copied_metadata(output_dir, docs, results, config, provider_model)
    source_manifest = load_source_manifest(archive_dir)
    manifest = write_translated_manifest(
        output_dir=output_dir,
        source_dir=archive_dir,
        target_lang=config.target_lang,
        provider=config.provider,
        model=provider_model,
        results=results,
        source_manifest=source_manifest,
    )
    write_index(output_dir, manifest)
    reports_dir = output_dir / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    write_json(reports_dir / "translation-report.json", {
        "config": config.to_dict(),
        "results": [r.to_dict() for r in results],
        "summary": {
            "total": len(results),
            "translated": sum(1 for r in results if r.status == "translated"),
            "skipped": sum(1 for r in results if r.status == "skipped"),
            "failed": sum(1 for r in results if r.status == "failed"),
        },
    })
    quality = validate_archive(output_dir)
    return {"manifest": manifest, "quality": quality}


def translate_directory(
    src_dir: Path,
    dst_dir: Path,
    config: TranslationConfig,
    *,
    pattern: str = "*.md",
    limit: int = 0,
) -> list[TranslationResult]:
    docs = discover_directory_documents(src_dir, dst_dir, pattern=pattern, limit=limit)
    dst_dir.mkdir(parents=True, exist_ok=True)
    results = run_documents(docs, config, output_root=dst_dir)
    reports_dir = dst_dir / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    write_json(reports_dir / "translation-report.json", {"config": config.to_dict(), "results": [r.to_dict() for r in results]})
    return results


def translate_file(src: Path, dst: Path, config: TranslationConfig) -> TranslationResult:
    doc = SourceDocument(source_path=src, relative_path=Path(src.name), output_path=dst, title=src.stem)
    return translate_document(doc, config, output_root=dst.parent)


def plan_archive(archive_dir: Path, pattern: str = "content/*.md") -> dict:
    manifest = load_source_manifest(archive_dir)
    docs = discover_archive_documents(archive_dir, archive_dir / ".plan-output", pattern=pattern)
    total_chars = sum(len(d.source_path.read_text(encoding="utf-8")) for d in docs)
    return {
        "archive_dir": str(archive_dir),
        "source_contract": (manifest or {}).get("output_contract") or (manifest or {}).get("schema") or (manifest or {}).get("contract") or "unknown",
        "documents": len(docs),
        "total_chars": total_chars,
        "estimated_chunks_6000": sum(max(1, (len(d.source_path.read_text(encoding="utf-8")) + 5999) // 6000) for d in docs),
        "has_assets": (archive_dir / "assets").exists(),
        "has_metadata": (archive_dir / "metadata").exists(),
        "sample_documents": [d.relative_path.as_posix() for d in docs[:10]],
    }
