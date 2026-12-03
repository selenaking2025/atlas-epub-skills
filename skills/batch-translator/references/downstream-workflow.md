# Downstream Workflow

The translation output is designed for later Skills:

```text
web-to-markdown -> batch-translator -> book-cover-generate -> epub-book-publish
```

`book-cover-generate` can use:

- translated `manifest.json`
- translated `index.md`
- frontmatter title and description
- article summaries or first chapter content

`epub-book-publish` can use:

- translated `content/*.md`
- copied `assets/`
- translated archive `manifest.json`
- `metadata/` for source URLs and chapter metadata

The translator should not flatten archive structure or discard metadata.
