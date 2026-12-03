from __future__ import annotations

import hashlib
import mimetypes
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable
from urllib.parse import unquote, urlparse


SUPPORTED_IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".gif", ".svg", ".webp"}


@dataclass
class RegisteredAsset:
    id: str
    href: str
    media_type: str
    source_path: Path
    content: bytes
    properties: str = ""


def guess_media_type(path: Path) -> str:
    if path.suffix.lower() == ".svg":
        return "image/svg+xml"
    if path.suffix.lower() == ".webp":
        return "image/webp"
    media_type, _ = mimetypes.guess_type(str(path))
    return media_type or "application/octet-stream"


class AssetRegistry:
    def __init__(self) -> None:
        self._by_source: dict[Path, RegisteredAsset] = {}
        self._assets: list[RegisteredAsset] = []
        self._counter = 1

    @property
    def assets(self) -> list[RegisteredAsset]:
        return list(self._assets)

    def register_file(self, source_path: Path, preferred_name: str = "", properties: str = "") -> RegisteredAsset:
        source = source_path.expanduser().resolve()
        if not source.exists() or not source.is_file():
            raise FileNotFoundError(f"Asset not found: {source_path}")
        existing = self._by_source.get(source)
        if existing:
            return existing
        suffix = source.suffix.lower() or ".bin"
        digest = hashlib.sha1(str(source).encode("utf-8") + source.read_bytes()[:2048]).hexdigest()[:10]
        base_name = preferred_name.strip() or f"asset-{self._counter:04d}-{digest}{suffix}"
        base_name = re.sub(r"[^A-Za-z0-9._-]+", "-", base_name)
        if not base_name.lower().endswith(suffix):
            base_name += suffix
        href = f"assets/{base_name}"
        asset = RegisteredAsset(
            id=f"asset-{self._counter:04d}",
            href=href,
            media_type=guess_media_type(source),
            source_path=source,
            content=source.read_bytes(),
            properties=properties,
        )
        self._counter += 1
        self._by_source[source] = asset
        self._assets.append(asset)
        return asset

    def register_cover(self, source_path: Path) -> RegisteredAsset:
        suffix = source_path.suffix.lower() or ".png"
        return self.register_file(source_path, preferred_name=f"cover{suffix}", properties="cover-image")

    def resolve_reference(self, reference: str, base_dir: Path) -> Path | None:
        ref = unquote(reference.strip())
        if not ref or ref.startswith("data:"):
            return None
        parsed = urlparse(ref)
        if parsed.scheme in {"http", "https", "mailto"}:
            return None
        if parsed.scheme == "file":
            return Path(parsed.path).expanduser().resolve()
        ref = ref.split("#", 1)[0].split("?", 1)[0]
        if not ref:
            return None
        path = Path(ref)
        if not path.is_absolute():
            path = (base_dir / path).resolve()
        return path

    def rewrite_html_images(self, html: str, base_dir: Path) -> str:
        def replace(match: re.Match[str]) -> str:
            prefix, src, suffix = match.groups()
            path = self.resolve_reference(src, base_dir)
            if path is None or not path.exists() or path.suffix.lower() not in SUPPORTED_IMAGE_SUFFIXES:
                return match.group(0)
            try:
                asset = self.register_file(path)
            except FileNotFoundError:
                return match.group(0)
            # XHTML chapters live under text/, so images need ../assets/...
            return f'{prefix}../{asset.href}{suffix}'

        html = re.sub(r'(<img[^>]*\bsrc=")([^"]+)(")', replace, html, flags=re.IGNORECASE)
        html = re.sub(r"(<img[^>]*\bsrc=')([^']+)(')", replace, html, flags=re.IGNORECASE)
        return html
