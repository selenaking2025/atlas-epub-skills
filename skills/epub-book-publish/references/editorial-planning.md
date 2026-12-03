# Editorial Planning Rules

`epub-book-publish` supports two editorial decisions before EPUB generation: preface strategy and table-of-contents mode.

## Preface strategy

A generated preface should be a real book preface, not a build note. It should explain:

1. what the book collects;
2. why the material belongs together;
3. what problem or theme the book addresses;
4. how the chapters connect;
5. who the reader is;
6. how to read the book;
7. how source material is preserved.

Generated prefaces are written to:

```text
front-matter/preface.md
```

Users should edit that file before the final build.

## TOC modes

### chronological

Use when the archive order is meaningful:

- date-based essays;
- newsletters;
- diaries or logs;
- serialized posts;
- release notes;
- original web index order.

Output shape:

```yaml
chapters:
  - title: ...
  - title: ...
```

### logical

Use when the book needs a topic-based reading path:

- guides;
- technical explainers;
- thematic article collections;
- learning materials;
- research digests.

Output shape:

```yaml
parts:
  - title: 第一部分：基础与背景
    chapters: [...]
  - title: 第二部分：方法与流程
    chapters: [...]
```

## Recommended production path

1. Run `make-manuscript` with the chosen `--toc-mode`.
2. Edit `front-matter/preface.md`.
3. Edit `manuscript.yaml` if chapter grouping needs refinement.
4. Run `build` from the edited manuscript.
