---
name: mark-everything-down
namespace: atlas
canonical_name: atlas-mark-everything-down
description: >-
  Convert documents and supported media such as DOCX, PPTX, EPUB, PDF, HTML,
  images, audio files, and YouTube URLs into portable Markdown archives with
  embedded images preserved as local files. Use when the user wants Word,
  PowerPoint, PDF, EPUB, HTML, audio, or YouTube converted to Markdown. For
  readable transcripts with chapters use video-transcript; for subtitle files
  or subtitled videos use youtube-subtitle-studio.
---

# Mark Everything Down

Use this skill when the user wants a local document, supported media file, or
YouTube URL turned into Markdown. The default path is: use `markitdown` for the
base Markdown, then run a local asset pass for formats that contain images and
write an asset manifest.

## Output Contract

For an input such as `report.docx`, produce:

```text
report.md
report_assets/
  image-001.png
  image-002.jpg
report.assets.json
```

Markdown image links must point to local files:

```markdown
![diagram](report_assets/image-001.png)
```

The JSON sidecar records the original source for each extracted asset and any
warnings from conversion.

## Workflow

1. Choose the output Markdown path. If the user does not specify one, place it
   beside the input file with the same base name and `.md`.
   Treat local asset extraction as enabled unless the user explicitly asks for
   text-only output.
2. Check dependencies. If required dependencies are missing, install them before
   converting. Use a fresh virtual environment rather than installing into the
   system Python or reusing an older environment that may contain unrelated
   optional dependencies:

   ```bash
   python3 SKILL_DIR/scripts/convert.py --check-dependencies
   python3 -m venv /tmp/mark-everything-down-media-venv
   /tmp/mark-everything-down-media-venv/bin/python -m pip install -r SKILL_DIR/requirements.txt
   ```

   Replace `SKILL_DIR` with the actual skill directory path.

3. Run the converter script:

   ```bash
   /tmp/mark-everything-down-media-venv/bin/python \
     SKILL_DIR/scripts/convert.py /absolute/path/to/input.docx
   ```

   For an arXiv PDF where the user wants a readable article-style Markdown
   instead of a page-faithful PDF dump, use:

   ```bash
   /tmp/mark-everything-down-media-venv/bin/python \
     SKILL_DIR/scripts/convert.py \
     /absolute/path/to/paper.pdf \
     --pdf-layout reading
   ```

4. If the user asked for a specific output path:

   ```bash
   /tmp/mark-everything-down-media-venv/bin/python \
     SKILL_DIR/scripts/convert.py \
     /absolute/path/to/input.epub \
     --output /absolute/path/to/output.md
   ```

5. Verify the result before reporting back:
   - the Markdown file exists and is non-empty
   - the assets directory exists when images were found
   - Markdown image links point to files that exist
   - `*.assets.json` exists and contains the asset list and warnings
   - for PDF files, report any warning about missing optional PDF dependencies
   - for audio and YouTube, report transcript/network warnings if MarkItDown
     could not produce transcript text

## Conversion Pipeline

The common script has one public entry point and delegates format-specific work
to modules under `scripts/markeverythingdown/formats/`:

```bash
python3 SKILL_DIR/scripts/convert.py INPUT
```

Internally it follows this order:

1. Convert the body or transcript with `markitdown`.
2. For image-bearing local formats, select the matching local asset extractor by
   file extension.
3. Save extracted images into the sibling assets directory.
4. Rewrite Markdown image links from embedded, package-relative, or data URI
   references to local paths.
5. Append any extracted image not referenced by `markitdown` so images are not
   silently dropped.
6. Write `*.assets.json`.

Use `--engine native` only for debugging or when `markitdown` cannot handle a
specific file. Use `--engine markitdown` when the run must fail instead of
falling back.

## File Type Notes

- DOCX: `markitdown` handles the body; the DOCX extractor copies embedded images
  from the Word package.
- PPTX: `markitdown` handles slide content; the PPTX extractor copies embedded
  slide images and groups unreferenced images under their slide number.
- EPUB: `markitdown` handles the book text; the EPUB extractor copies packaged
  image files and rewrites chapter image links when possible.
- PDF: `markitdown` handles the body; `PyMuPDF` is used only for extracting page
  images into local files. The default `--pdf-layout page` preserves PDF pages.
  Use `--pdf-layout reading` for arXiv research PDFs when the user wants a
  logical reading layout: title, abstract, sections, subsections, tables,
  references, appendices, glossary, and notes. This mode detects the arXiv ID,
  downloads the arXiv source package, and converts the LaTeX structure to
  Markdown; if the source cannot be fetched or parsed, it falls back to the page
  layout and records a warning.
- HTML: `markitdown` handles the body; the HTML extractor copies local image
  files. Remote image download is intentionally not automatic.
- Audio: `markitdown` handles `.wav`, `.mp3`, `.m4a`, and `.mp4` transcript
  conversion through its audio-transcription dependencies. Audio files do not
  produce an assets folder unless future extractors add one.
- YouTube: pass the watch URL directly. `markitdown` fetches the page metadata
  and transcript when available through its YouTube transcription dependency.

## Script Options

```bash
python3 SKILL_DIR/scripts/convert.py INPUT \
  --output OUTPUT.md \
  --assets-dir OUTPUT_assets \
  --manifest OUTPUT.assets.json \
  --engine auto \
  --pdf-layout page
```

Use `--list-assets` to print the extracted asset records after conversion.
Use `--no-assets` only when the user explicitly asks for text-only output.
Use `--pdf-layout reading` only when a readable article-style layout is preferred
over preserving the original PDF page structure.

## Quality Rules

- Keep the Markdown portable: prefer relative local paths and avoid absolute
  machine-specific paths.
- Do not silently discard images. If an image cannot be extracted, leave a
  warning in the manifest and mention it to the user.
- Do not promise precise PDF figure placement unless it has been visually checked
  for that specific PDF.
- For scanned PDFs, run OCR separately before treating the Markdown text as
  complete.

## 可靠性与续跑

`.assets.json` 包含来源/输出指纹、转换状态、图片清单和问题。音频只得到占位信息时为 `partial`，命令返回非零；空结果或转换失败不得当成完整转换。PDF 没有文本的页需要 OCR/人工读图。arXiv reading 遇到损坏或未展开的多文件 TeX 时回退到 PDF 页文本并记录原因。图片按内容指纹命名，避免不同运行覆盖旧图片。
