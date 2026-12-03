# Atlas Content Archive Contract v1

`web-to-markdown` emits an archive that downstream skills can consume without guessing structure.

## Directory contract

```text
content/     Markdown articles with frontmatter
assets/      downloaded images and related local files
metadata/    per-article JSON metadata mirrors frontmatter plus fetch details
raw/         optional raw HTML snapshots
reports/     validation and quality reports
manifest.json
index.md
```

## Manifest fields

- `project`: archive/project name
- `output_contract`: must be `atlas-content-archive-v1`
- `generated_at`: UTC ISO timestamp
- `articles`: ordered list of article outputs
- `failed`: failed captures with URL and error

## Downstream usage

- `batch-translator` should translate files under `content/` and preserve frontmatter.
- `book-cover-generate` can use title, description, index, and selected article summaries as cover brief inputs.
- `epub-book-publish` can turn ordered `content/*.md` files into chapters or use `manifest.json` to build a manuscript schema.
