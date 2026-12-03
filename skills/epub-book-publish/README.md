# EPUB Book Publish Skill

`epub-book-publish` is the final publishing stage for the Atlas content workflow. It builds publication-ready EPUB files from structured manuscripts or standardized content archives.

## Position in the Skills series

```text
web-to-markdown → batch-translator → book-cover-generate → epub-book-publish
```

This skill consumes the outputs of the previous skills. It does not scrape pages, translate content, or generate images.

## Editorial publishing model

This version treats an EPUB as a book, not just a zipped collection of Markdown files.

It supports two explicit book-organization modes:

```text
chronological  Preserve archive / capture order. Use for diaries, newsletters, release notes, serialized essays, or time-sensitive collections.
logical        Group chapters by content theme. Use when the book should read like a structured guide or topic-based publication.
```

It also generates an editable professional preface:

```text
outputs/<book>/front-matter/preface.md
```

Edit this file, then rebuild from the generated `manuscript.from-archive.json`. The loader prioritizes the external `front-matter/preface.md` content, so user edits are preserved.

The generated EPUB includes both reader navigation files and a visible in-book contents page (`目录` / `Contents`) placed after the preface and before the first body chapter.

## Install

```bash
cd epub-book-publish
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Recommended production workflow

### 1. Generate a manuscript and editable preface

```bash
PYTHONPATH=scripts python3 scripts/cli.py make-manuscript \
  --archive-dir ../batch-translator/outputs/my-book-zh \
  --title "我的电子书" \
  --author "Author Name" \
  --language zh-CN \
  --toc-mode logical \
  --preface-mode professional \
  --audience "希望系统理解这个主题的读者" \
  --output outputs/my-book/manuscript.yaml
```

Then edit:

```text
outputs/my-book/front-matter/preface.md
outputs/my-book/manuscript.yaml
```

### 2. Build EPUB from the edited manuscript

```bash
PYTHONPATH=scripts python3 scripts/cli.py build \
  --input outputs/my-book/manuscript.yaml \
  --output outputs/my-book/my-book.epub \
  --output-dir outputs/my-book
```

## Fast archive build

For quick publishing, build directly from an archive:

```bash
PYTHONPATH=scripts python3 scripts/cli.py build-archive \
  --archive-dir examples/archive \
  --title "Archive Example Book" \
  --author "Atlas Skills" \
  --language zh-CN \
  --toc-mode chronological \
  --preface-mode professional \
  --output outputs/archive-example/archive-example.epub \
  --output-dir outputs/archive-example
```

`build-archive` still writes `front-matter/preface.md` and `manuscript.from-archive.json`, so you can revise and rebuild later.

## Use a custom preface file

```bash
PYTHONPATH=scripts python3 scripts/cli.py build-archive \
  --archive-dir examples/archive \
  --title "Archive Example Book" \
  --author "Atlas Skills" \
  --toc-mode logical \
  --preface-file ./my-preface.md \
  --output-dir outputs/archive-example
```

## Skip preface

```bash
PYTHONPATH=scripts python3 scripts/cli.py build-archive \
  --archive-dir examples/archive \
  --title "Archive Example Book" \
  --author "Atlas Skills" \
  --preface-mode none \
  --output-dir outputs/archive-example
```

## Build from a manuscript

```bash
PYTHONPATH=scripts python3 scripts/cli.py build \
  --input examples/manuscript/example-book.yaml \
  --output outputs/example-book/example-book.epub \
  --output-dir outputs/example-book
```

## Plan

Preview chapter order and part grouping before building:

```bash
PYTHONPATH=scripts python3 scripts/cli.py plan \
  --archive-dir examples/archive \
  --title "Archive Example Book" \
  --toc-mode logical
```

## Validate

```bash
PYTHONPATH=scripts python3 scripts/cli.py validate-archive --archive-dir examples/archive
PYTHONPATH=scripts python3 scripts/cli.py validate-manuscript --input examples/manuscript/example-book.yaml
PYTHONPATH=scripts python3 scripts/cli.py validate-epub --epub outputs/example-book/example-book.epub
```

## Test

```bash
make test
make smoke
```

## Output structure

```text
outputs/<book>/
├── <book>.epub
├── front-matter/
│   └── preface.md
├── manuscript.from-archive.json      # for archive builds
├── manuscript.normalized.json        # for manuscript builds
├── index.md
└── reports/
    ├── publish-report.json
    └── quality-report.json
```

## Why this rewrite matters

The original skill compiled a structured YAML/JSON manuscript into an EPUB. This version keeps that compatibility but adds the missing publishing workflow layer: archive-aware input, editable front matter, logical or chronological table-of-contents planning, normalized manuscript generation, validation, reporting, cover integration, and deterministic EPUB packaging.
