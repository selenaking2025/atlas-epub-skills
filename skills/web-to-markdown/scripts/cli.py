#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from url_markdown_skill.config import load_batch_config
from url_markdown_skill.extractors.links import LinkDiscoverer
from url_markdown_skill.fetchers.file import FileFetcher
from url_markdown_skill.fetchers.http import HttpFetcher
from url_markdown_skill.models import ArchiveOptions, ArticleInput, AssetOptions, ExtractionOptions, FetchOptions, OutputOptions
from url_markdown_skill.pipeline import ArchivePipeline
from url_markdown_skill.utils import write_json
from url_markdown_skill.validators.quality import QualityValidator


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Atlas URL-to-Markdown capture skill")
    sub = parser.add_subparsers(dest="command", required=True)

    archive = sub.add_parser("archive", help="Archive one URL into structured Markdown")
    archive.add_argument("--url", required=True)
    archive.add_argument("--title")
    archive.add_argument("--output-dir", required=True)
    add_common_capture_args(archive)

    discover = sub.add_parser("discover", help="Discover article links on an index page")
    discover.add_argument("--index-url", required=True)
    discover.add_argument("--output", required=True)
    discover.add_argument("--same-domain", action="store_true")
    discover.add_argument("--include-regex")
    discover.add_argument("--exclude-regex")
    discover.add_argument("--max-links", type=int, default=100)
    discover.add_argument("--timeout", type=int, default=30)
    discover.add_argument("--retry", type=int, default=2)
    discover.add_argument("--allow-private-net", action="store_true")
    discover.add_argument("--allow-file-urls", action="store_true")

    batch = sub.add_parser("batch", help="Archive URLs from a JSON config")
    batch.add_argument("--config", required=True)
    batch.add_argument("--mode", choices=["new", "resume", "update"])
    batch.add_argument("--workers", type=int, help="Override config article concurrency")
    batch.add_argument("--image-workers", type=int, help="Override config image concurrency")
    batch.add_argument("--download-images", action="store_true", help="Override config to download article images")
    batch.add_argument("--delay", type=float, help="Override config delay between article task submissions")

    validate = sub.add_parser("validate", help="Validate a generated archive")
    validate.add_argument("--archive-dir", required=True)
    validate.add_argument("--min-words", type=int, default=80)

    return parser


def add_common_capture_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--extract-mode", default="auto", choices=["auto", "article", "main", "readability", "full", "selector"])
    parser.add_argument("--selector")
    parser.add_argument("--body-width", type=int, default=0)
    parser.add_argument("--ignore-images", action="store_true")
    parser.add_argument("--ignore-links", action="store_true")
    parser.add_argument("--download-images", action="store_true")
    parser.add_argument("--save-raw", action="store_true")
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--mode", choices=["new", "resume", "update"], default="resume")
    parser.add_argument("--timeout", type=int, default=30)
    parser.add_argument("--retry", type=int, default=2)
    parser.add_argument("--delay", type=float, default=0.3)
    parser.add_argument("--workers", type=int, default=1, help="Number of article downloads to run in parallel for batch jobs")
    parser.add_argument("--max-bytes", type=int, default=20 * 1024 * 1024)
    parser.add_argument("--image-timeout", type=int, default=15)
    parser.add_argument("--image-max-size-mb", type=int, default=10)
    parser.add_argument("--image-retry", type=int, default=2)
    parser.add_argument("--image-workers", type=int, default=4, help="Number of image downloads to run in parallel per article")
    parser.add_argument("--project")
    parser.add_argument("--allow-private-net", action="store_true")
    parser.add_argument("--allow-file-urls", action="store_true")


def options_from_args(args: argparse.Namespace) -> ArchiveOptions:
    return ArchiveOptions(
        fetch=FetchOptions(
            timeout=args.timeout,
            retry=args.retry,
            delay=args.delay,
            max_bytes=args.max_bytes,
            allow_private_net=args.allow_private_net,
            allow_file_urls=args.allow_file_urls,
            article_workers=args.workers,
        ),
        extraction=ExtractionOptions(
            mode=args.extract_mode,
            selector=args.selector,
            body_width=args.body_width,
            ignore_images=args.ignore_images,
            ignore_links=args.ignore_links,
        ),
        assets=AssetOptions(
            download_images=args.download_images,
            image_timeout=args.image_timeout,
            image_max_size_mb=args.image_max_size_mb,
            image_retry=args.image_retry,
            image_workers=args.image_workers,
        ),
        output=OutputOptions(
            output_dir=Path(args.output_dir).expanduser(),
            project=args.project,
            save_raw=args.save_raw,
            overwrite=args.overwrite,
            mode=args.mode,
        ),
    )


def command_archive(args: argparse.Namespace) -> int:
    options = options_from_args(args)
    manifest = ArchivePipeline(options).archive([ArticleInput(url=args.url, title=args.title, order=1)])
    print_summary(manifest, options.output.output_dir if options.output else None)
    return 0 if not manifest.failed else 1


def command_batch(args: argparse.Namespace) -> int:
    articles, options, _ = load_batch_config(Path(args.config).expanduser())
    if not articles:
        print("No articles found in config", file=sys.stderr)
        return 2
    if args.workers is not None:
        options.fetch.article_workers = args.workers
    if args.mode is not None:
        options.output.mode = args.mode
    if args.image_workers is not None:
        options.assets.image_workers = args.image_workers
    if args.download_images:
        options.assets.download_images = True
    if args.delay is not None:
        options.fetch.delay = args.delay
    manifest = ArchivePipeline(options).archive(articles)
    print_summary(manifest, options.output.output_dir if options.output else None)
    return 0 if not manifest.failed else 1


def command_discover(args: argparse.Namespace) -> int:
    fetch_options = FetchOptions(
        timeout=args.timeout,
        retry=args.retry,
        allow_private_net=args.allow_private_net,
        allow_file_urls=args.allow_file_urls,
    )
    if args.index_url.startswith("file://"):
        if not args.allow_file_urls:
            raise ValueError("file:// URLs require --allow-file-urls")
        result = FileFetcher().fetch(args.index_url)
    else:
        result = HttpFetcher(fetch_options).fetch(args.index_url)
    links = LinkDiscoverer().discover(
        result.text,
        base_url=result.final_url,
        same_domain=args.same_domain,
        include_regex=args.include_regex,
        exclude_regex=args.exclude_regex,
        max_links=args.max_links,
    )
    output = Path(args.output).expanduser()
    payload = {
        "project": output.stem,
        "output_dir": str(output.parent / output.stem),
        "articles": [link.to_dict() for link in links],
        "fetch": {"delay": 0.3},
        "extraction": {"mode": "auto"},
        "assets": {"download_images": False},
        "output": {"save_raw": False},
    }
    write_json(output, payload)
    print(f"Discovered {len(links)} links -> {output}")
    return 0


def command_validate(args: argparse.Namespace) -> int:
    report = QualityValidator().validate_archive(Path(args.archive_dir).expanduser(), min_words=args.min_words)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report.get("passed") else 1


def print_summary(manifest, output_dir: Path | None) -> None:
    print(f"Project: {manifest.project}")
    if output_dir:
        print(f"Output: {output_dir}")
    print(f"Articles: {len(manifest.articles)}")
    print(f"Failed: {len(manifest.failed)}")
    if manifest.failed:
        for item in manifest.failed:
            print(f"- FAIL {item.get('number')}: {item.get('url')} — {item.get('error')}")


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "archive":
        return command_archive(args)
    if args.command == "batch":
        return command_batch(args)
    if args.command == "discover":
        return command_discover(args)
    if args.command == "validate":
        return command_validate(args)
    parser.error("unknown command")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
