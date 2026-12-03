## Preferred workflow: make manuscript first

For production-quality books, first generate the manuscript and editable preface:

```bash
PYTHONPATH=SKILL_DIR/scripts python3 SKILL_DIR/scripts/cli.py make-manuscript \
  --archive-dir <translated-archive-dir> \
  --title "My Book" \
  --author "Author Name" \
  --language zh-CN \
  --toc-mode logical \
  --preface-mode professional \
  --audience "target readers" \
  --output <publication-package-dir>/manuscript.yaml
```

Then edit:

```text
<publication-package-dir>/front-matter/preface.md
<publication-package-dir>/manuscript.yaml
```

Then build:

```bash
PYTHONPATH=SKILL_DIR/scripts python3 SKILL_DIR/scripts/cli.py build \
  --input <publication-package-dir>/manuscript.yaml \
  --output <publication-package-dir>/book.epub \
  --output-dir <publication-package-dir>
```

## Fast workflow: build from archive

```bash
PYTHONPATH=SKILL_DIR/scripts python3 SKILL_DIR/scripts/cli.py build-archive \
  --archive-dir <translated-archive-dir> \
  --title "My Book" \
  --author "Author Name" \
  --language zh-CN \
  --cover-image <cover-image-path> \
  --toc-mode chronological \
  --preface-mode professional \
  --output-dir <publication-package-dir>
```

`build-archive` also writes `front-matter/preface.md` and `manuscript.from-archive.json`, so it can still be revised after the first build.

## Custom preface

```bash
PYTHONPATH=SKILL_DIR/scripts python3 SKILL_DIR/scripts/cli.py build-archive \
  --archive-dir <archive-dir> \
  --title "My Book" \
  --author "Author Name" \
  --toc-mode logical \
  --preface-file <preface.md> \
  --output-dir <publication-package-dir>
```

## No preface

```bash
PYTHONPATH=SKILL_DIR/scripts python3 SKILL_DIR/scripts/cli.py build-archive \
  --archive-dir <archive-dir> \
  --title "My Book" \
  --author "Author Name" \
  --preface-mode none \
  --output-dir <publication-package-dir>
```
