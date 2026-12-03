from __future__ import annotations

import re
from urllib.parse import parse_qs, urlparse


def is_remote_source(source: str) -> bool:
    return urlparse(source).scheme in {"http", "https"}


def is_youtube_url(source: str) -> bool:
    parsed = urlparse(source)
    host = parsed.netloc.lower()
    return parsed.scheme in {"http", "https"} and (
        host in {"youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be"}
    )


def output_stem_for_url(source: str) -> str:
    parsed = urlparse(source)
    host = parsed.netloc.lower().replace("www.", "") or "remote"
    stem = ""
    if is_youtube_url(source):
        if host == "youtu.be":
            stem = parsed.path.strip("/")
        else:
            stem = parse_qs(parsed.query).get("v", [""])[0]
        if stem:
            return sanitize_stem(f"youtube-{stem}")
    path_stem = parsed.path.rstrip("/").rsplit("/", 1)[-1]
    stem = path_stem or host
    return sanitize_stem(stem or "remote-source")


def sanitize_stem(value: str) -> str:
    value = re.sub(r"[^A-Za-z0-9._-]+", "-", value).strip(".-_")
    return value[:80] or "remote-source"
