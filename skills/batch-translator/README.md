# Batch Translator Skill

`batch-translator` translates Markdown collections and Atlas content archives into a target language while preserving structure for downstream publishing.

It is intended to sit after `web-to-markdown` and before `book-cover-generate` / `epub-book-publish`:

```text
web-to-markdown -> batch-translator -> book-cover-generate -> epub-book-publish
```

## What this refactor changes

The previous shape of this skill was a single `scripts/translate.py` script. This version keeps that backward-compatible entry point, but adds a structured translation system:

- archive-aware translation for `atlas-content-archive-v1` packages
- deterministic local `mock` provider for tests
- streaming provider adapters
- Markdown protection for code blocks, inline code, URLs, and fenced regions
- chunked translation for large files
- glossary and style guide support
- resume-safe output
- translation manifest and quality reports
- validation command for release-grade checks

## Install

```bash
cd batch-translator
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

This package uses the Python standard library for core behavior. Real API providers are implemented with `urllib.request` so no heavy client dependency is required.

## Translate a web-to-markdown archive

```bash
PYTHONPATH=scripts python3 scripts/cli.py translate-archive \
  --archive-dir ../web-to-markdown/outputs/my-archive \
  --output-dir ./outputs/my-archive-zh \
  --target-lang "简体中文" \
  --provider mock \
  --workers 4
```

Use `mock` for smoke tests. For real translation:

```bash
read -rsp "GEMINI_API_KEY: " GEMINI_API_KEY
export GEMINI_API_KEY
PYTHONPATH=scripts python3 scripts/cli.py translate-archive \
  --archive-dir ../web-to-markdown/outputs/my-archive \
  --output-dir ./outputs/my-archive-zh \
  --target-lang "简体中文" \
  --provider gemini \
  --model gemini-2.5-flash \
  --workers 4
unset GEMINI_API_KEY
```

## Translate a plain Markdown directory

```bash
PYTHONPATH=scripts python3 scripts/cli.py translate-dir \
  --src ./examples/archive/content \
  --dst ./outputs/plain-dir-zh/content \
  --target-lang "简体中文" \
  --provider mock
```

## Legacy command

```bash
python3 scripts/translate.py \
  --src ./examples/archive/content \
  --dst ./outputs/legacy-zh \
  --target-lang "简体中文" \
  --provider mock
```

## Plan a job

```bash
PYTHONPATH=scripts python3 scripts/cli.py plan \
  --archive-dir ./examples/archive
```

## Validate output

```bash
PYTHONPATH=scripts python3 scripts/cli.py validate \
  --archive-dir ./outputs/my-archive-zh
```

## Glossary

Glossaries can be JSON:

```json
{
  "LLM": "大语言模型",
  "prompt engineering": "提示词工程"
}
```

or CSV-like text:

```text
LLM,大语言模型
prompt engineering,提示词工程
```

Pass it with:

```bash
--glossary ./examples/glossaries/ai-terms.json
```

## Output structure

```text
outputs/<project>-<lang>/
├── content/
│   └── translated markdown files
├── assets/
│   └── copied source assets when present
├── metadata/
│   └── copied and augmented article metadata
├── reports/
│   ├── translation-report.json
│   └── quality-report.json
├── manifest.json
└── index.md
```

Each translated Markdown file keeps the source frontmatter and adds translation metadata such as `translated_language`, `translated_at`, `translation_provider`, and `source_sha256`.

## Tests

```bash
PYTHONPATH=scripts python3 -m unittest discover -s tests
```

## Provider environment variables

| Provider | Env var |
|---|---|
| `gemini` | `GEMINI_API_KEY` |
| `openai` | `OPENAI_API_KEY` |
| `anthropic` | `ANTHROPIC_API_KEY` |
| `deepseek` | `DEEPSEEK_API_KEY` |
| `qwen` | `DASHSCOPE_API_KEY` |
| `glm` | `ZHIPUAI_API_KEY` |

API keys must come from environment variables only.
