from __future__ import annotations

import hashlib
import json
import mimetypes
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable
from xml.etree import ElementTree as ET


IMAGE_SUFFIX_BY_MIME = {
    "image/jpeg": ".jpg",
    "image/jpg": ".jpg",
    "image/png": ".png",
    "image/gif": ".gif",
    "image/webp": ".webp",
    "image/svg+xml": ".svg",
    "image/tiff": ".tiff",
    "image/bmp": ".bmp",
}

IMAGE_SUFFIXES = {".bmp", ".gif", ".jpeg", ".jpg", ".png", ".svg", ".tif", ".tiff", ".webp"}


@dataclass
class AssetRecord:
    file: str
    source: str
    alt: str | None = None
    kind: str = "image"
    page: int | None = None


@dataclass
class ConversionContext:
    input_path: Path
    output_path: Path
    assets_dir: Path
    manifest_path: Path
    source: str | None = None
    engine: str = "auto"
    extract_assets: bool = True
    pdf_layout: str = "page"
    used_engine: str | None = None
    assets: list[AssetRecord] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    status: str = "converted"
    issues: list[str] = field(default_factory=list)
    _source_to_asset: dict[str, AssetRecord] = field(default_factory=dict)
    _hash_to_asset: dict[str, AssetRecord] = field(default_factory=dict)
    _asset_counter: int = 0
    _data_uri_counter: int = 0

    def asset_markdown_path(self, asset_path: Path) -> str:
        rel = os.path.relpath(asset_path, self.output_path.parent)
        return Path(rel).as_posix()

    def save_asset(
        self,
        data: bytes,
        source: str,
        *,
        suffix: str | None = None,
        alt: str | None = None,
        kind: str = "image",
        page: int | None = None,
    ) -> AssetRecord:
        source_key = f"{kind}:{page or ''}:{source}"
        existing = self._source_to_asset.get(source_key)
        if existing is not None:
            return existing

        content_hash = hashlib.sha256(data).hexdigest()
        existing_by_hash = self._hash_to_asset.get(content_hash)
        if existing_by_hash is not None:
            self._source_to_asset[source_key] = existing_by_hash
            if alt and not existing_by_hash.alt:
                existing_by_hash.alt = alt
            return existing_by_hash

        self.assets_dir.mkdir(parents=True, exist_ok=True)
        self._asset_counter += 1
        clean_suffix = normalize_suffix(suffix or Path(source).suffix)
        target = self.assets_dir / f"image-{content_hash[:20]}{clean_suffix}"
        target.write_bytes(data)

        record = AssetRecord(
            file=self.asset_markdown_path(target),
            source=source,
            alt=alt or None,
            kind=kind,
            page=page,
        )
        self.assets.append(record)
        self._source_to_asset[source_key] = record
        self._hash_to_asset[content_hash] = record
        return record

    def write_manifest(self) -> None:
        payload = {
            "schema": "atlas-document-conversion-v1",
            "status": self.status,
            "issues": self.issues,
            "source_sha256": hashlib.sha256(self.input_path.read_bytes()).hexdigest() if self.input_path.is_file() else None,
            "output_sha256": hashlib.sha256(self.output_path.read_bytes()).hexdigest() if self.output_path.is_file() else None,
            "input": self.source or str(self.input_path),
            "output": str(self.output_path),
            "assets_dir": self.asset_markdown_path(self.assets_dir),
            "requested_engine": self.engine,
            "used_engine": self.used_engine,
            "pdf_layout": self.pdf_layout,
            "assets_enabled": self.extract_assets,
            "assets": [
                {
                    "file": asset.file,
                    "source": asset.source,
                    "alt": asset.alt,
                    "kind": asset.kind,
                    "page": asset.page,
                }
                for asset in self.assets
            ],
            "warnings": self.warnings,
        }
        self.manifest_path.parent.mkdir(parents=True, exist_ok=True)
        self.manifest_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", "utf-8")


class ConversionError(RuntimeError):
    pass


def natural_sort_key(value: str) -> list[int | str]:
    return [int(part) if part.isdigit() else part for part in re.split(r"(\d+)", value)]


def first_text(root: ET.Element, query: str, namespaces: dict[str, str]) -> str | None:
    node = root.find(query, namespaces)
    if node is not None and node.text:
        return normalize_space(node.text)
    return None


def normalize_suffix(suffix: str | None) -> str:
    if not suffix:
        return ".bin"
    suffix = suffix.lower()
    if not suffix.startswith("."):
        suffix = "." + suffix
    if re.fullmatch(r"\.[a-z0-9]{1,8}", suffix):
        return suffix
    guessed = mimetypes.guess_extension(suffix)
    return guessed or ".bin"


def strip_namespace(tag: str) -> str:
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag


def normalize_space(value: str) -> str:
    return re.sub(r"[ \t\r\f\v]+", " ", value).strip()


def normalize_markdown(value: str) -> str:
    value = value.replace("\r\n", "\n").replace("\r", "\n")
    value = re.sub(r"([^\n])(!\[)", r"\1\n\2", value)
    value = re.sub(r"[ \t]+\n", "\n", value)
    value = re.sub(r"\n{3,}", "\n\n", value)
    return value.strip()


def compact_markdown(lines: Iterable[str]) -> str:
    return normalize_markdown("\n".join(lines))


def markdown_alt(value: str | None) -> str:
    if not value:
        return ""
    return value.replace("\n", " ").replace("[", r"\[").replace("]", r"\]")


def markdown_table_cell(value: str) -> str:
    return normalize_space(value).replace("|", r"\|")


def decode_bytes(raw: bytes) -> str:
    for encoding in ["utf-8", "utf-16", "latin-1"]:
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")
