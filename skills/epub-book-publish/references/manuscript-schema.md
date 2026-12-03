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
  toc_mode: logical
preface:
  title: 前言
  source_path: front-matter/preface.md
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

## TOC mode

`metadata.toc_mode` records how the manuscript was generated:

```text
chronological  Archive order / publication order / time order.
logical        Topic grouping / content relationship / learning path.
```

The publisher uses this mode for both the EPUB reader navigation and the visible
in-book chapter contents page. The visible contents page is inserted after the
preface and before the first body chapter.

When building directly from an archive, pass one of:

```bash
--toc-mode chronological
--toc-mode logical
```

Use chronological mode when the source order matters. Use logical mode when the final book should read by theme.

## Editable preface

A production manuscript should reference an editable preface file:

```yaml
preface:
  title: 前言
  source_path: front-matter/preface.md
```

The loader prioritizes the external `source_path` content when the file exists. This means users can edit `front-matter/preface.md` and rebuild without changing the JSON/YAML manuscript.

Inline markdown still works:

```yaml
preface:
  title: 前言
  markdown: |
    This is an inline preface.
```

But external `source_path` is preferred for real publishing because it is easier to revise.

## Chapter rules

- Put the chapter title in `title`, not inside `markdown`.
- Use `summary` only for a short promise or setup paragraph.
- Use Markdown headings beginning at `##` inside chapter bodies.
- Keep fenced code blocks balanced.
- Use relative image paths from the chapter `base_dir` or manuscript file directory.
- A chapter can use either `markdown`, `sections`, or `source_path`.

## Parts

Use `parts` when the book has a logical topic structure:

```yaml
parts:
  - title: 第一部分：基础与背景
    chapters:
      - title: 第一章
        source_path: content/001-intro.md
```

Use flat `chapters` when the book should preserve chronological order.

## Cover image

`metadata.cover_image` may be absolute or relative to the manuscript file directory. Use PNG or JPG for the most compatible EPUB cover.
