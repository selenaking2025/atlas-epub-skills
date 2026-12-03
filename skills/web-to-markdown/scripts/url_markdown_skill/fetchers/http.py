from __future__ import annotations

import time
from typing import Any

import requests

from ..models import FetchOptions, FetchResult
from .safety import validate_fetch_url


class HttpFetcher:
    def __init__(self, options: FetchOptions):
        self.options = options
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": options.user_agent})

    def fetch(self, url: str) -> FetchResult:
        validate_fetch_url(url, allow_private_net=self.options.allow_private_net, allow_file_urls=False)
        last_error: Exception | None = None
        for attempt in range(self.options.retry + 1):
            try:
                response = self.session.get(url, timeout=self.options.timeout, stream=True, allow_redirects=True)
                response.raise_for_status()
                chunks: list[bytes] = []
                total = 0
                for chunk in response.iter_content(chunk_size=65536):
                    if not chunk:
                        continue
                    total += len(chunk)
                    if total > self.options.max_bytes:
                        raise ValueError(f"Response too large: exceeds {self.options.max_bytes} bytes")
                    chunks.append(chunk)
                raw = b"".join(chunks)
                response._content = raw
                response.encoding = response.encoding or response.apparent_encoding or "utf-8"
                return FetchResult(
                    url=url,
                    final_url=response.url,
                    status_code=response.status_code,
                    headers={k: v for k, v in response.headers.items()},
                    text=response.text,
                )
            except Exception as exc:  # noqa: BLE001
                last_error = exc
                if attempt < self.options.retry:
                    time.sleep(min(2 + attempt, 5))
        assert last_error is not None
        raise last_error
