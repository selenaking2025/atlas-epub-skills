# EPUB Quality Rules

A publishable EPUB should satisfy these checks:

- `mimetype` is the first zip entry and equals `application/epub+zip`.
- `META-INF/container.xml` exists.
- `OPS/content.opf` exists.
- `OPS/nav.xhtml` exists.
- `OPS/styles/book.css` exists.
- at least one `OPS/text/*.xhtml` page exists.
- declared cover image exists and is embedded.
- code fences in source Markdown are balanced.
- generated package includes `reports/publish-report.json` and `reports/quality-report.json`.
