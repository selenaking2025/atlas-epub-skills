# Downstream workflow

This skill is the cover step in the content production chain:

```text
web-to-markdown
  ↓
batch-translator
  ↓
book-cover-generate
  ↓
epub-book-publish
```

The output contract is `atlas-book-cover-ai-native-v1`.

The EPUB skill should consume:

- `final/*.png`
- `brief.json`
- `selected-style.json`
- `concepts/concepts.json`
- `reports/generation-report.json`

For publishing, select one final cover image and pass it to `epub-book-publish --cover-image`.
