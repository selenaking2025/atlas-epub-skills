from __future__ import annotations

import base64
import hashlib
import mimetypes
import os
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests

from .fetchers.safety import validate_fetch_url
from .models import AssetOptions, AssetResult, FetchOptions

IMG_MD_RE = re.compile(r"!\[([^\]]*)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
MIME_EXT = {
    "image/jpeg": ".jpg",
    "image/jpg": ".jpg",
    "image/png": ".png",
    "image/gif": ".gif",
    "image/webp": ".webp",
    "image/svg+xml": ".svg",
    "image/bmp": ".bmp",
    "image/x-icon": ".ico",
    "image/avif": ".avif",
}


def _ext_from_url(url: str) -> str:
    _, ext = os.path.splitext(urlparse(url).path)
    ext = ext.lower()
    if ext and len(ext) <= 6 and re.match(r"^\.[a-z0-9]+$", ext):
        return ext
    return ""


def _ext_from_content_type(content_type: str) -> str:
    content_type = (content_type or "").split(";")[0].strip().lower()
    return MIME_EXT.get(content_type) or mimetypes.guess_extension(content_type) or ""


class AssetManager:
    def __init__(self, options: AssetOptions, fetch_options: FetchOptions):
        self.options = options
        self.fetch_options = fetch_options
        self.cache: dict[str, str] = {}
        self._cache_lock = threading.Lock()
        self._local = threading.local()

    def _session(self) -> requests.Session:
        session = getattr(self._local, "session", None)
        if session is None:
            session = requests.Session()
            session.headers.update({"User-Agent": self.fetch_options.user_agent})
            self._local.session = session
        return session

    def process_markdown(self, markdown: str, page_url: str, article_assets_dir: Path, rel_prefix: str) -> AssetResult:
        if not self.options.download_images:
            return AssetResult(markdown=markdown)
        article_assets_dir.mkdir(parents=True, exist_ok=True)
        matches = list(IMG_MD_RE.finditer(markdown))
        if not matches:
            return AssetResult(markdown=markdown)

        scheduled_urls: dict[str, None] = {}
        downloaded: dict[str, dict | None] = {}
        assets_by_path: dict[str, dict] = {}

        for match in matches:
            src = match.group(2)
            if src.startswith("data:"):
                continue
            abs_url = urljoin(page_url, src)
            if not abs_url.startswith(("http://", "https://")):
                continue
            with self._cache_lock:
                cached = self.cache.get(abs_url)
            if cached:
                downloaded[abs_url] = {"source_url": abs_url, "relative_path": cached, "bytes": 0, "mime_type": ""}
                continue
            scheduled_urls.setdefault(abs_url, None)

        workers = max(1, int(self.options.image_workers or 1))
        if scheduled_urls:
            if workers == 1:
                for url in scheduled_urls:
                    downloaded[url] = self._download_image(url, article_assets_dir, rel_prefix)
            else:
                with ThreadPoolExecutor(max_workers=workers, thread_name_prefix="url-md-image") as executor:
                    future_to_url = {
                        executor.submit(self._download_image, url, article_assets_dir, rel_prefix): url
                        for url in scheduled_urls
                    }
                    for future in as_completed(future_to_url):
                        url = future_to_url[future]
                        try:
                            downloaded[url] = future.result()
                        except Exception:  # noqa: BLE001 - image failures should not fail the article
                            downloaded[url] = None
            for url, result in downloaded.items():
                if result:
                    with self._cache_lock:
                        self.cache[url] = result["relative_path"]
                    assets_by_path[result["relative_path"]] = result

        ok = 0
        fail = 0

        def replace(match: re.Match[str]) -> str:
            nonlocal ok, fail
            alt, src = match.group(1), match.group(2)
            if src.startswith("data:"):
                result = self._write_data_uri(src, article_assets_dir, rel_prefix)
                if result:
                    ok += 1
                    assets_by_path[result["relative_path"]] = result
                    return f"![{alt}]({result['relative_path']})"
                fail += 1
                return match.group(0)
            abs_url = urljoin(page_url, src)
            if not abs_url.startswith(("http://", "https://")):
                return match.group(0)
            with self._cache_lock:
                cached = self.cache.get(abs_url)
            result = downloaded.get(abs_url)
            if cached and not result:
                result = {"source_url": abs_url, "relative_path": cached, "bytes": 0, "mime_type": ""}
            if result:
                ok += 1
                return f"![{alt}]({result['relative_path']})"
            fail += 1
            return match.group(0)

        new_md = IMG_MD_RE.sub(replace, markdown)
        return AssetResult(markdown=new_md, images_downloaded=ok, images_failed=fail, assets=list(assets_by_path.values()))

    def _write_data_uri(self, src: str, assets_dir: Path, rel_prefix: str) -> dict | None:
        match = re.match(r"data:([^;,]+)(;base64)?,(.*)", src, flags=re.S)
        if not match:
            return None
        mime, is_b64, data = match.group(1), match.group(2), match.group(3)
        try:
            raw = base64.b64decode(data) if is_b64 else data.encode("utf-8")
        except Exception:
            return None
        ext = MIME_EXT.get(mime, ".bin")
        name = hashlib.sha256(raw).hexdigest()[:16] + ext
        path = assets_dir / name
        if not path.exists():
            path.write_bytes(raw)
        return {"source_url": "data-uri", "relative_path": f"{rel_prefix}/{name}", "bytes": len(raw), "mime_type": mime}

    def _download_image(self, url: str, assets_dir: Path, rel_prefix: str) -> dict | None:
        try:
            validate_fetch_url(url, allow_private_net=self.fetch_options.allow_private_net, allow_file_urls=False)
        except Exception:
            return None
        for attempt in range(self.options.image_retry + 1):
            try:
                response = self._session().get(url, timeout=self.options.image_timeout, stream=True, allow_redirects=True)
                response.raise_for_status()
                content_length = response.headers.get("Content-Length")
                max_bytes = self.options.image_max_size_mb * 1024 * 1024
                if content_length and int(content_length) > max_bytes:
                    return None
                chunks: list[bytes] = []
                total = 0
                for chunk in response.iter_content(chunk_size=65536):
                    if not chunk:
                        continue
                    total += len(chunk)
                    if total > max_bytes:
                        return None
                    chunks.append(chunk)
                raw = b"".join(chunks)
                ext = _ext_from_url(response.url) or _ext_from_content_type(response.headers.get("Content-Type", "")) or ".bin"
                name = hashlib.sha256(response.url.encode("utf-8")).hexdigest()[:16] + ext
                path = assets_dir / name
                if not path.exists():
                    path.write_bytes(raw)
                return {
                    "source_url": response.url,
                    "relative_path": f"{rel_prefix}/{name}",
                    "bytes": len(raw),
                    "mime_type": response.headers.get("Content-Type", "").split(";")[0],
                }
            except Exception:  # noqa: BLE001
                if attempt < self.options.image_retry:
                    time.sleep(1 + attempt)
        return None
