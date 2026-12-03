# Extraction Strategy

The extractor follows a conservative fallback chain:

1. explicit CSS selector when provided;
2. `<article>` or `<main>` when requested;
3. readability-style scoring for article-like containers;
4. full body fallback.

The cleaner removes scripts, style tags, navigation, footers, asides, cookie banners, ads, related links, social widgets, and subscription blocks. If the output is too short, rerun with a stronger selector or `--extract-mode full`.

Do not depend on one website-specific class unless the user is archiving a known site. Prefer generic extraction for reusable publishing archives.
