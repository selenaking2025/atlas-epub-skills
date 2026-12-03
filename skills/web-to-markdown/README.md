# Web to Markdown / URL-to-Markdown

A publication-oriented URL-to-Markdown skill for the Atlas skills monorepo.

It captures one URL, a URL list, or a discovered article collection into clean Markdown with source metadata, local image assets, manifests, and quality reports. It is designed to feed the downstream Atlas skills:

```text
web-to-markdown -> batch-translator -> book-cover-generate -> epub-book-publish
```

## Why this rewrite exists

The previous implementation was a single batch downloader script. It worked for simple article lists, but it did not provide a stable content archive contract for translation and EPUB publishing.

This version adds:

- single URL, batch, and discovery modes;
- structured frontmatter and `manifest.json`;
- article-body extraction with CSS selector fallback;
- **Feishu / Lark docx & wiki capture** via your logged-in browser (auto-detected, see [the capture workflow](./references/feishu-capture.md));
- local image asset downloading and Markdown rewriting;
- article-level and image-level parallel downloading for large collections;
- raw HTML preservation option;
- validation and quality reports;
- private-network safety checks;
- tests and reference documentation.

## Install

```bash
cd web-to-markdown
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Quick start

Archive a single article:

```bash
python3 scripts/cli.py archive \
  --url "https://example.com/article" \
  --output-dir ./outputs/example-article \
  --download-images
```

Discover article links from an index:

```bash
python3 scripts/cli.py discover \
  --index-url "https://example.com/blog" \
  --output ./outputs/discovered-links.json \
  --same-domain \
  --max-links 100
```

Batch archive from config:

```bash
python3 scripts/cli.py batch --config templates/batch-config.json --workers 6 --download-images --image-workers 8
```

Validate an archive:

```bash
python3 scripts/cli.py validate --archive-dir ./outputs/example-article
```

## CLI commands

### `archive`

Captures one URL.

```bash
python3 scripts/cli.py archive \
  --url URL \
  --output-dir DIR \
  [--title TITLE] \
  [--selector CSS_SELECTOR] \
  [--extract-mode auto|article|main|readability|full|selector] \
  [--download-images] \
  [--ignore-images] \
  [--ignore-links] \
  [--save-raw]
```

### `discover`

Discovers article links on an index page and writes JSON that can be used by `batch`.

```bash
python3 scripts/cli.py discover \
  --index-url URL \
  --output discovered-links.json \
  [--same-domain] \
  [--include-regex REGEX] \
  [--exclude-regex REGEX] \
  [--max-links 100]
```

### `batch`

Captures multiple URLs from config.

```bash
python3 scripts/cli.py batch --config batch-config.json --workers 6 --download-images --image-workers 8
```

The config may contain either:

```json
{
  "project": "example-blog",
  "output_dir": "./outputs/example-blog",
  "urls": ["https://example.com/a", "https://example.com/b"]
}
```

or structured articles:

```json
{
  "project": "example-blog",
  "output_dir": "./outputs/example-blog",
  "articles": [
    {"url": "https://example.com/a", "title": "A"},
    {"url": "https://example.com/b", "title": "B"}
  ]
}
```

### `validate`

Validates an archive directory and writes a quality report.

```bash
python3 scripts/cli.py validate --archive-dir ./outputs/example-blog
```


## Parallel downloading

Large article collections should not be captured serially. Use two bounded worker pools:

```bash
python3 scripts/cli.py batch \
  --config templates/batch-config.json \
  --workers 6 \
  --download-images \
  --image-workers 8 \
  --delay 0.2
```

Concurrency can also be stored in batch config:

```json
{
  "concurrency": {
    "article_workers": 6,
    "image_workers": 8
  },
  "fetch": {
    "delay": 0.2,
    "timeout": 30,
    "retry": 2
  },
  "assets": {
    "download_images": true
  }
}
```

Recommended defaults:

- 3-6 article workers for one domain;
- 6-10 image workers per article;
- keep `--delay` at `0.2` to `1.0` seconds for public sites;
- reduce workers immediately when a site returns 429, 403, or unstable responses.

## Output structure

```text
outputs/<project>/
├── content/
├── assets/
├── metadata/
├── raw/
├── reports/
├── manifest.json
└── index.md
```

## Frontmatter contract

Every article starts with YAML frontmatter using the `atlas-content-archive-v1` contract. Downstream skills should rely on this metadata instead of parsing file names.

## Tests

```bash
PYTHONPATH=scripts python3 -m unittest discover -s tests
```

## Development notes

- Use `mock` or local HTML fixtures in tests; do not depend on live websites in CI.
- The default fetcher blocks localhost and private IPs to reduce SSRF-style accidents.
- When a site needs JavaScript rendering, use the browser/shared tooling in the monorepo as a separate future fetcher adapter rather than mixing it into the default HTTP path.
