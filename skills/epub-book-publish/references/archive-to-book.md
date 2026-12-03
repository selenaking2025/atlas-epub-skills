# Archive to Book Strategy

When building from an Atlas content archive, the skill converts each Markdown file into a chapter and then organizes those chapters into a book.

## Discovery order

1. Prefer document entries listed in `manifest.json`.
2. Fall back to sorted `content/*.md`.
3. Use Markdown frontmatter `title`, then manifest entry `title`, then first `# Heading`, then filename.

## TOC modes

### Chronological mode

```bash
--toc-mode chronological
```

Preserves upstream order. Use when the original order is meaningful:

- dated essays;
- newsletters;
- diaries and logs;
- serialized articles;
- publication history.

Output shape:

```yaml
chapters:
  - title: First item
  - title: Second item
```

### Logical mode

```bash
--toc-mode logical
```

Groups chapters by content signal. Use when the final product should read like a book rather than a capture log.

Output shape:

```yaml
parts:
  - title: 第一部分：背景与基础
    chapters: [...]
  - title: 第二部分：方法与流程
    chapters: [...]
```

Users can edit the generated `manuscript.yaml` or `manuscript.from-archive.json` to refine the grouping.

## Preface

Professional prefaces are generated into:

```text
front-matter/preface.md
```

This file is intentionally separated from the manuscript so the user can edit it before the final build.

## Source notes

By default, each chapter receives a source note when a `source_url` is available. Disable with `--no-source-notes`.

## Translated archives

Translated archives should preserve source metadata. `epub-book-publish` reads the same structure and does not need to know whether the content came from the original archive or the translated archive.
