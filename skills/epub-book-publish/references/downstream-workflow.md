# Workflow Integration

`epub-book-publish` is the terminal step in this series:

```text
web-to-markdown → batch-translator → book-cover-generate → epub-book-publish
```

## Recommended production sequence

1. Use `web-to-markdown` to capture source articles.
2. Use `batch-translator` to produce a translated archive if needed.
3. Use `book-cover-generate` to create final cover assets.
4. Use `epub-book-publish build-archive` to compile the EPUB.
5. Run `validate-epub` and review reports.

## Contract handoff

- Markdown content lives in `content/*.md`.
- Metadata lives in `manifest.json` and Markdown frontmatter.
- Cover image is passed explicitly with `--cover-image`.
- EPUB reports are written under `reports/`.
