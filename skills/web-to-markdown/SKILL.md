---
name: web-to-markdown
namespace: atlas
canonical_name: atlas-web-to-markdown
description: >-
  Capture one URL, a list of URLs, or a website article index into clean, structured Markdown archives with source metadata, images, manifests, and quality reports. Use this as the entry skill for the Atlas publishing pipeline before batch translation, book cover generation, or EPUB publishing.
---

# Web to Markdown — URL-to-Markdown Capture Skill

Use this skill when the user wants to convert webpages, articles, documentation pages, newsletters, blogs, or article collections into publication-ready Markdown.

This skill is the first step in the Atlas content pipeline:

```text
web-to-markdown -> batch-translator -> book-cover-generate -> epub-book-publish
```

It is not just a downloader. It produces a structured Markdown archive with stable metadata and reports so downstream skills can safely translate, summarize, design covers, and build EPUBs.

## Core principles

1. Preserve source provenance: every Markdown file includes `source_url`, `canonical_url`, capture time, title, author/date when available, and extraction mode.
2. Prefer clean article body over full-page chrome: remove navigation, footers, cookie banners, scripts, and unrelated widgets.
3. Keep Markdown stable: normalize headings, links, images, code blocks, whitespace, and frontmatter.
4. Keep the source chain reproducible: write `manifest.json`, per-page metadata, and `quality-report.json`.
5. Do not hardcode local paths. Always use user-provided output directories or relative output paths.
6. Be polite: use bounded concurrency, delay, retry, timeout, and domain limits for batch jobs.
7. Avoid private-network fetches by default unless the user explicitly allows them.

## Primary commands

All commands below use `SKILL_DIR` for the absolute path of this skill directory:

```bash
SKILL_DIR=/absolute/path/to/web-to-markdown
```

Archive a single URL:

```bash
python3 "$SKILL_DIR/scripts/cli.py" archive \
  --url "https://example.com/article" \
  --output-dir ./outputs/example-article \
  --download-images
```

Discover article links from an index page:

```bash
python3 "$SKILL_DIR/scripts/cli.py" discover \
  --index-url "https://example.com/blog" \
  --output ./outputs/discovered-links.json \
  --same-domain \
  --max-links 100
```

Archive a batch from a config file:

```bash
python3 "$SKILL_DIR/scripts/cli.py" batch \
  --config "$SKILL_DIR/templates/batch-config.json"
```

Validate an existing archive:

```bash
python3 "$SKILL_DIR/scripts/cli.py" validate \
  --archive-dir ./outputs/example-article
```

## Feishu / Lark documents

Feishu and Lark use the logged-in browser adapter. Read [capture prerequisites, limitations and tuning](references/feishu-capture.md) when handling these URLs. Virtualized documents and unsupported blocks require completeness review.

## Parallel downloading

Large article collections should not be captured serially. Use two bounded worker pools:

```bash
python3 "$SKILL_DIR/scripts/cli.py" batch \
  --config "$SKILL_DIR/templates/batch-config.json" \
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

## Output contract

The generated archive uses this structure:

```text
outputs/<project>/
├── content/
│   ├── 001-title.md
│   └── 002-title.md
├── assets/
│   └── 001/
│       └── image-hash.png
├── metadata/
│   ├── 001-title.json
│   └── 002-title.json
├── raw/
│   └── 001-title.html          # only when --save-raw is enabled
├── reports/
│   └── quality-report.json
├── manifest.json
└── index.md
```

Each Markdown file starts with YAML frontmatter:

```yaml
---
title: "Article title"
source_url: "https://example.com/article"
canonical_url: "https://example.com/article"
author: "Author Name"
published_at: "2026-04-28"
captured_at: "2026-04-28T12:00:00Z"
language: "en"
site_name: "Example"
description: "Short source description"
content_type: "article"
word_count: 1200
reading_time_minutes: 6
assets:
  images_downloaded: 3
  images_failed: 0
pipeline:
  skill: "atlas-web-to-markdown"
  output_contract: "atlas-content-archive-v1"
---
```

Downstream skills should read `manifest.json` first, then process files under `content/`.

## Workflow for agents

When the user provides a single URL, run `archive`.

When the user provides an index page or asks to archive a site/blog/newsletter collection:

1. Run `discover` with `--same-domain` unless cross-domain links are explicitly requested.
2. Show a preview of discovered title/URL pairs if user review is useful.
3. Run `batch` with the selected URLs.
4. Validate the generated archive.
5. Report the output path, number of files, failures, and quality warnings.

Do not manually scrape pages inline when the script can handle the job.

## Important options

- `--download-images`: downloads remote images into `assets/<article-number>/` and rewrites Markdown image paths.
- `--workers N`: runs up to N article captures in parallel for batch jobs.
- `--image-workers N`: runs up to N image downloads in parallel per article.
- `--ignore-images`: strips image tags from Markdown.
- `--ignore-links`: keeps text but removes link destinations.
- `--selector`: CSS selector for a known article container.
- `--extract-mode`: `auto`, `article`, `main`, `readability`, `full`, or `selector`.
- `--include-regex` / `--exclude-regex`: filter discovered links.
- `--same-domain`: keep discovery to the index page domain.
- `--save-raw`: save raw fetched HTML for reproducibility.
- `--allow-private-net`: allow localhost/private-network URLs; disabled by default.

## Quality rules

A publishable archive should have:

- non-empty title for every article;
- source URL and canonical URL where available;
- Markdown length above the configured minimum;
- no obvious navigation-only extraction;
- valid frontmatter;
- stable relative image paths when images are downloaded;
- `manifest.json` and `reports/quality-report.json`.

If validation fails, inspect `reports/quality-report.json` and rerun with a better selector or `--extract-mode full` as a fallback.

## 可靠性与续跑

归档支持 `--mode new|resume|update`，默认 `resume`。`new` 要求空目录；`resume` 复用清单中验证有效的当前版本；`update` 更新稳定文章路径并保存历史。翻译和成书以 `manifest.json` 为当前有效清单，不扫描历史稿。空清单或失败条目会在质量报告中明确标记。
