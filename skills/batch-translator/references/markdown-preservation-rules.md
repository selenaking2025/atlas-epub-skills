# Markdown Preservation Rules

The translator must preserve:

- YAML frontmatter boundaries.
- Markdown heading levels.
- Ordered and unordered lists.
- Tables.
- Blockquotes.
- Code fences and inline code.
- URLs and link destinations.
- Image syntax.
- Timestamps and speaker labels in transcripts.

The translator may translate:

- Human-readable heading text.
- Paragraphs.
- Link labels, but not link URLs.
- Image alt text, but not image paths.
- Selected frontmatter fields such as `title`, `description`, `summary`, and `subtitle` when a provider is explicitly asked to translate the whole Markdown file.

The current pipeline protects code blocks, inline code, and URLs before model calls, then restores them after translation.
