# Manuscript Schema

Use a YAML or JSON manuscript with these top-level fields:

```yaml
metadata:
  title: The Book Title
  subtitle: Optional subtitle
  author: Author Name
  language: zh-CN
  identifier: urn:uuid:optional-id
  description: Book description
  publisher: Publisher
  published: 2026-04-28
  subjects:
    - subject one
  rights: Copyright notice
  cover_image: assets/cover.png
preface:
  title: Preface
  markdown: |
    Preface body.
chapters:
  - title: Chapter 1
    summary: Optional one-sentence promise.
    markdown: |
      Chapter body.
parts:
  - title: Part I
    chapters:
      - title: Chapter 2
        markdown: |
          Body text.
appendices:
  - title: Appendix A
    markdown: |
      Reference material.
```

## Required fields

- `metadata.title`
- `metadata.author`
- `metadata.language`
- at least one of `preface`, `chapters`, `parts`, or `appendices`

## Chapter rules

- Put the chapter title in `title`, not inside `markdown`.
- Use `summary` only for a short promise or setup paragraph.
- Use Markdown headings beginning at `##` inside chapter bodies.
- Keep fenced code blocks balanced.
- Use relative image paths from the manuscript file directory.

## Cover image

`metadata.cover_image` may be absolute or relative to the manuscript file directory. Use PNG or JPG for the most compatible EPUB cover.
