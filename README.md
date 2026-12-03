# Atlas EPUB Skills

A composable, contract-driven Agent Skills suite that turns webpages, essay collections, or local documents/books (EPUB, PDF, DOCX, PPTX) into translated, cover-designed, validated EPUB ebooks.

一套模块化的 Agent Skills 电子书出版流水线：把网页合集或本地文档 / 外文原版书，变成结构清晰、带定制封面、通过完整性校验的 EPUB 电子书。

---

## Pipeline Architecture / 流水线架构

```text
Web / Blog / Docs ──▶ [web-to-markdown] ──┐
                                          ├──▶ [batch-translator] ──▶ [book-cover-generate] ──▶ [epub-book-publish]
Local EPUB/PDF/DOCX ─▶ [mark-everything-down] ┘
```

Instead of one fragile monolithic script—or stuffing a 500-page book into chat context—each stage is an independent Agent Skill connected by explicit archive contracts (`manifest.json`, `content/`, `assets/`, `metadata/`, `reports/`).

### Included Skills

| Skill | Role | Highlights |
| --- | --- | --- |
| [`web-to-markdown`](skills/web-to-markdown/SKILL.md) | Web capture & archiving | Single URL, index discovery, two-tier bounded concurrency (articles + images), `new`/`resume`/`update` modes, quality reports. *(Feishu/Lark browser capture is optional and requires an external `web-cli` daemon.)* |
| [`mark-everything-down`](skills/mark-everything-down/SKILL.md) | Local document & media ingestion | Converts EPUB, PDF (including arXiv LaTeX reading mode), DOCX, PPTX, HTML, audio, and YouTube URLs into portable Markdown with extracted local image assets. |
| [`batch-translator`](skills/batch-translator/SKILL.md) | Structure-safe batch translation | Zero-dependency Python stdlib streaming translator supporting Gemini, OpenAI, Anthropic, DeepSeek, Qwen, and GLM. Protects code blocks, links, and frontmatter; supports glossaries, pilot runs (`--limit`), and config-fingerprint resume. |
| [`book-cover-generate`](skills/book-cover-generate/SKILL.md) | AI-native book cover generation | Mandatory 4-style recommendation, anti-homogeneity multi-concept planning, strict CN/EN cover text purity, real image decoding checks, and independent visual text-review gate. Supports `openai`, `gemini`, and generic `openai-compatible` (`--base-url` / `OPENAI_BASE_URL`). |
| [`epub-book-publish`](skills/epub-book-publish/SKILL.md) | Editorial assembly & EPUB packaging | Consumes archives or YAML/JSON manuscripts, generates editable prefaces, supports `chronological` and `logical` TOCs, embeds covers/assets, and validates XML, spine order, TOC anchors, and asset paths. |

---

## Design Principles / 核心设计思路

1. **Composable pipeline over monoliths** — Every skill has strict boundaries and can run standalone or chained. Swap the entry skill (`web-to-markdown` vs. `mark-everything-down`) without changing a single downstream step.
2. **Contract-based handoff** — Skills communicate through standard archive packages (`atlas-content-archive-v1` → `atlas-translated-content-archive-v1` → `atlas-book-cover-ai-native-v1` → EPUB publication package) instead of asking an agent to guess file names.
3. **Separate AI reasoning from deterministic engineering** — LLMs and image models handle translation, prefaces, and visual concepts; deterministic Python scripts handle concurrency, Markdown protection, fingerprint-based resume, atomic writes, and EPUB packaging.
4. **Verification gates at every stage** — Every step emits structured quality reports. Truncated translations warn, unverified covers stay `needs-text-review`, and broken EPUB XML or dangling anchors fail validation.

---

## Installation / 安装

### As Agent Skills (Claude Code / Codex / Cursor / etc.)

```bash
npx skills add selenaking2025/atlas-epub-skills
```

Or clone directly and point your agent at the `skills/` directory:

```bash
git clone https://github.com/selenaking2025/atlas-epub-skills.git
cd atlas-epub-skills
```

### Python Environment

Core dependencies (covers `web-to-markdown`, `batch-translator`, `book-cover-generate`, and `epub-book-publish`):

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Optional extras:

```bash
# For local EPUB/PDF/DOCX/PPTX/audio/YouTube conversion (mark-everything-down)
pip install -r skills/mark-everything-down/requirements.txt

# For official OpenAI / Google Gemini Python SDKs in book-cover-generate
pip install -r skills/book-cover-generate/requirements-providers.txt
```

---

## Quickstart / 快速上手

### 1. Capture content (Web or Local Book)

From a webpage or article collection:

```bash
python3 skills/web-to-markdown/scripts/cli.py archive \
  --url "https://example.com/article" \
  --output-dir ./outputs/my-archive \
  --download-images
```

Or from a local EPUB / PDF / DOCX:

```bash
python3 skills/mark-everything-down/scripts/convert.py /path/to/book.epub \
  --output ./outputs/book.md
```

### 2. Batch-translate an archive

Set your provider API key as an environment variable (`GEMINI_API_KEY`, `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `DEEPSEEK_API_KEY`, `DASHSCOPE_API_KEY`, or `ZHIPUAI_API_KEY`):

```bash
PYTHONPATH=skills/batch-translator/scripts python3 skills/batch-translator/scripts/cli.py translate-archive \
  --archive-dir ./outputs/my-archive \
  --output-dir ./outputs/my-archive-zh \
  --target-lang "简体中文" \
  --provider gemini \
  --model gemini-2.5-flash \
  --workers 4
```

### 3. Generate a book cover

First recommend 4 styles, then generate concepts with your chosen style:

```bash
PYTHONPATH=skills/book-cover-generate/scripts python3 skills/book-cover-generate/scripts/cli.py recommend-styles \
  --title "我的电子书" \
  --author "作者" \
  --genre nonfiction \
  --language zh-CN \
  --output-dir ./outputs/my-cover

# Standard OpenAI or Gemini, or any OpenAI-compatible endpoint via --base-url / OPENAI_BASE_URL
PYTHONPATH=skills/book-cover-generate/scripts python3 skills/book-cover-generate/scripts/cli.py generate \
  --title "我的电子书" \
  --author "作者" \
  --genre nonfiction \
  --language zh-CN \
  --style editorial-literary \
  --concepts 3 \
  --provider openai \
  --model gpt-image-1 \
  --output-dir ./outputs/my-cover
```

For a custom OpenAI-compatible image endpoint:

```bash
export OPENAI_API_KEY="your-key"
export OPENAI_BASE_URL="https://your-endpoint.example/v1"
PYTHONPATH=skills/book-cover-generate/scripts python3 skills/book-cover-generate/scripts/cli.py generate \
  --title "我的电子书" \
  --author "作者" \
  --style editorial-literary \
  --provider openai-compatible \
  --model gpt-image-1 \
  --output-dir ./outputs/my-cover
```

### 4. Build and validate the EPUB

```bash
PYTHONPATH=skills/epub-book-publish/scripts python3 skills/epub-book-publish/scripts/cli.py build-archive \
  --archive-dir ./outputs/my-archive-zh \
  --output-dir ./outputs/my-book \
  --title "我的电子书" \
  --author "作者" \
  --language zh-CN \
  --toc-mode logical \
  --cover-image ./outputs/my-cover/final/concept-01-我的电子书.png

PYTHONPATH=skills/epub-book-publish/scripts python3 skills/epub-book-publish/scripts/cli.py validate-epub \
  --epub ./outputs/my-book/book.epub
```

---

## Testing / 运行测试

Run all skill test suites:

```bash
python3 scripts/run-tests.py
```

Or run a single skill's tests:

```bash
python3 scripts/run-tests.py epub-book-publish
```

---

## License

[MIT](LICENSE)
