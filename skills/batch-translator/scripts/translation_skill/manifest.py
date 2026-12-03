from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

from .frontmatter import parse_scalar_frontmatter, split_frontmatter
from .models import SourceDocument, TranslationResult
from .utils import read_json, safe_rel, utc_now_iso, write_json


def discover_archive_documents(archive_dir: Path, output_dir: Path, pattern: str = "content/*.md", limit: int = 0) -> list[SourceDocument]:
    docs: list[SourceDocument] = []
    manifest = load_source_manifest(archive_dir) or {}
    entries = manifest.get("articles", manifest.get("documents"))
    if entries is not None:
        if not isinstance(entries, list):
            raise ValueError("Archive document list must be an array")
        files = []
        for entry in entries:
            if entry.get("status") == "failed" or entry.get("error"):
                continue
            rel = entry.get("content_path") or entry.get("output_path")
            if not isinstance(rel, str) or not rel:
                raise ValueError("Manifest document has no content path")
            source = (archive_dir / rel).resolve()
            source.relative_to(archive_dir.resolve())
            if not source.is_file():
                raise ValueError(f"Missing manifest document: {rel}")
            if source not in files:
                files.append(source)
    else:
        files = sorted(archive_dir.glob(pattern))
    if limit:
        files = files[:limit]
    for src in files:
        rel = src.resolve().relative_to(archive_dir.resolve())
        out = output_dir / rel
        md = src.read_text(encoding="utf-8")
        fm, _ = split_frontmatter(md)
        scalars = parse_scalar_frontmatter(fm)
        metadata_path = archive_dir / "metadata" / (src.stem + ".json")
        docs.append(
            SourceDocument(
                source_path=src,
                relative_path=rel,
                output_path=out,
                metadata_path=metadata_path if metadata_path.exists() else None,
                title=scalars.get("title", src.stem),
                source_url=scalars.get("source_url", scalars.get("url", "")),
                canonical_url=scalars.get("canonical_url", ""),
            )
        )
    return docs


def discover_directory_documents(src_dir: Path, dst_dir: Path, pattern: str = "*.md", limit: int = 0) -> list[SourceDocument]:
    files = sorted(src_dir.glob(pattern))
    if limit:
        files = files[:limit]
    docs: list[SourceDocument] = []
    for src in files:
        rel = src.relative_to(src_dir)
        out = dst_dir / rel
        md = src.read_text(encoding="utf-8")
        fm, _ = split_frontmatter(md)
        scalars = parse_scalar_frontmatter(fm)
        docs.append(
            SourceDocument(
                source_path=src,
                relative_path=rel,
                output_path=out,
                title=scalars.get("title", src.stem),
                source_url=scalars.get("source_url", scalars.get("url", "")),
                canonical_url=scalars.get("canonical_url", ""),
            )
        )
    return docs


def copy_archive_support_files(source_archive: Path, output_archive: Path, copy_assets: bool = True) -> None:
    source_archive, output_archive = source_archive.resolve(), output_archive.resolve()
    if source_archive.is_relative_to(output_archive) or output_archive.is_relative_to(source_archive):
        raise ValueError("Source and translated archive directories must be separate")
    if copy_assets and (source_archive / "assets").exists():
        dst = output_archive / "assets"
        shutil.copytree(source_archive / "assets", dst, dirs_exist_ok=True)
    if (source_archive / "metadata").exists():
        dst = output_archive / "metadata"
        shutil.copytree(source_archive / "metadata", dst, dirs_exist_ok=True)


def write_translated_manifest(
    *,
    output_dir: Path,
    source_dir: Path,
    target_lang: str,
    provider: str,
    model: str,
    results: list[TranslationResult],
    source_manifest: dict[str, Any] | None = None,
) -> dict[str, Any]:
    manifest = {
        "schema": "atlas-translated-content-archive-v1",
        "created_at": utc_now_iso(),
        "source_archive": str(source_dir),
        "source_contract": (source_manifest or {}).get("output_contract") or (source_manifest or {}).get("schema") or (source_manifest or {}).get("contract") or "unknown",
        "target_language": target_lang,
        "translation_provider": provider,
        "translation_model": model,
        "documents_total": len(results),
        "documents_succeeded": sum(1 for r in results if r.status in {"translated", "skipped"}),
        "documents_failed": sum(1 for r in results if r.status == "failed"),
        "documents": [r.to_dict() for r in results],
    }
    write_json(output_dir / "manifest.json", manifest)
    return manifest


def write_index(output_dir: Path, manifest: dict[str, Any]) -> None:
    lines = [
        "# Translated Content Archive",
        "",
        f"- Target language: {manifest.get('target_language', '')}",
        f"- Provider: {manifest.get('translation_provider', '')}",
        f"- Model: {manifest.get('translation_model', '')}",
        f"- Created at: {manifest.get('created_at', '')}",
        "",
        "## Documents",
        "",
    ]
    for idx, doc in enumerate(manifest.get("documents", []), 1):
        output_path = doc.get("output_path", "")
        title = Path(output_path).stem if output_path else f"Document {idx}"
        rel = output_path
        try:
            rel = safe_rel(output_dir / output_path, output_dir)
        except Exception:
            pass
        status = doc.get("status", "")
        lines.append(f"{idx}. [{title}]({rel}) — `{status}`")
    (output_dir / "index.md").write_text("\n".join(lines).strip() + "\n", encoding="utf-8")


def load_source_manifest(archive_dir: Path) -> dict[str, Any] | None:
    manifest = read_json(archive_dir / "manifest.json", default=None)
    return manifest if isinstance(manifest, dict) else None
