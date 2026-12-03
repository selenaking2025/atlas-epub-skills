from __future__ import annotations

from pathlib import Path
from urllib.parse import unquote, urlparse

from ..models import FetchResult


class FileFetcher:
    def fetch(self, url: str) -> FetchResult:
        parsed = urlparse(url)
        if parsed.scheme != "file":
            raise ValueError("FileFetcher only supports file:// URLs")
        path = Path(unquote(parsed.path))
        if not path.exists():
            raise FileNotFoundError(path)
        return FetchResult(
            url=url,
            final_url=url,
            status_code=200,
            headers={"Content-Type": "text/html; charset=utf-8"},
            text=path.read_text(encoding="utf-8"),
        )
