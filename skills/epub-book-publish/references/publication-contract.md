# Atlas EPUB Publication Contract

`epub-book-publish` produces `atlas-epub-publication-v1` packages.

## Inputs

Accepted inputs:

1. Structured manuscript: `.yaml`, `.yml`, or `.json`.
2. Atlas content archive: `manifest.json` plus `content/*.md`.
3. Atlas translated archive: same archive structure with translated Markdown content.
4. Optional cover image produced by `book-cover-generate`.
5. Optional custom preface Markdown file.

## Editorial decisions

Every archive-to-book run should make two explicit decisions.

### Preface

```text
--preface-mode professional
--preface-mode none
--preface-file <preface.md>
```

Professional prefaces are saved as editable front matter:

```text
front-matter/preface.md
```

The manuscript stores this path under `preface.source_path`. When the manuscript is reloaded, the external file takes precedence over embedded Markdown, so user edits are respected.

### Table of contents

```text
--toc-mode chronological
--toc-mode logical
```

Chronological mode preserves upstream manifest order. Logical mode groups chapters into topic-based parts.

## Outputs

```text
publication-package/
├── book.epub
├── front-matter/
│   └── preface.md
├── manuscript.from-archive.json
├── manuscript.normalized.json
├── index.md
└── reports/
    ├── publish-report.json
    └── quality-report.json
```

## Relationship to upstream skills

- `web-to-markdown` supplies normalized source Markdown.
- `batch-translator` supplies translated Markdown archives.
- `book-cover-generate` supplies the final cover image.
- `epub-book-publish` plans the book structure, generates editable front matter, compiles EPUB technical navigation, and validates the book package.
