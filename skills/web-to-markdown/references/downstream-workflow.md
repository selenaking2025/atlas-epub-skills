# Downstream Workflow

## Translation

Run translation on the `content/` directory. Preserve YAML frontmatter and do not translate source URLs, canonical URLs, or pipeline metadata.

## Book cover generation

Use the archive title, index, descriptions, and optional summaries to build a `book-cover-generate` brief. Do not use raw article HTML as cover prompt context.

## EPUB publishing

Use `manifest.json` for article order. Convert each Markdown article into a chapter or section. The EPUB skill should treat `source_url` as citation/provenance metadata.
