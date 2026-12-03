from __future__ import annotations

from pathlib import Path
from typing import Any

from .models import ArticleInput, ArchiveOptions, AssetOptions, ExtractionOptions, FetchOptions, OutputOptions
from .utils import read_json


def _known(data: dict[str, Any], allowed: set[str]) -> dict[str, Any]:
    return {key: value for key, value in data.items() if key in allowed}


def load_batch_config(path: Path) -> tuple[list[ArticleInput], ArchiveOptions, dict[str, Any]]:
    data = read_json(path)
    output_dir = Path(data.get("output_dir", "outputs/url-markdown-archive")).expanduser()
    fetch_data = dict(data.get("fetch", {}))
    extraction_data = dict(data.get("extraction", {}))
    asset_data = dict(data.get("assets", {}))
    output_data = dict(data.get("output", {}))
    concurrency_data = dict(data.get("concurrency", {}))

    # Backward-compatible aliases. Users usually think in terms of workers,
    # while the dataclasses keep article and image concurrency separate.
    if "workers" in concurrency_data:
        fetch_data.setdefault("article_workers", concurrency_data["workers"])
    if "article_workers" in concurrency_data:
        fetch_data.setdefault("article_workers", concurrency_data["article_workers"])
    if "image_workers" in concurrency_data:
        asset_data.setdefault("image_workers", concurrency_data["image_workers"])
    if "workers" in fetch_data:
        fetch_data.setdefault("article_workers", fetch_data.pop("workers"))

    fetch_allowed = set(FetchOptions.__dataclass_fields__.keys())
    extraction_allowed = set(ExtractionOptions.__dataclass_fields__.keys())
    asset_allowed = set(AssetOptions.__dataclass_fields__.keys())

    options = ArchiveOptions(
        fetch=FetchOptions(**_known(fetch_data, fetch_allowed)),
        extraction=ExtractionOptions(**_known(extraction_data, extraction_allowed)),
        assets=AssetOptions(**_known(asset_data, asset_allowed)),
        output=OutputOptions(
            output_dir=output_dir,
            project=data.get("project") or output_data.get("project"),
            save_raw=bool(output_data.get("save_raw", data.get("save_raw", False))),
            overwrite=bool(output_data.get("overwrite", data.get("overwrite", False))),
            mode=output_data.get("mode", "resume"),
        ),
    )
    articles: list[ArticleInput] = []
    if "articles" in data:
        for idx, item in enumerate(data["articles"], 1):
            articles.append(ArticleInput(url=item["url"], title=item.get("title"), order=item.get("order", idx)))
    else:
        for idx, url in enumerate(data.get("urls", []), 1):
            articles.append(ArticleInput(url=url, order=idx))
    return articles, options, data
