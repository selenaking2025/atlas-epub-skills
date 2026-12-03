---
name: batch-translator
namespace: atlas
canonical_name: atlas-batch-translator
description: >-
  Batch translate Markdown files and atlas-content-archive-v1 packages into a target language with Markdown preservation,
  frontmatter retention, glossary support, resume-safe processing, quality reports, and downstream-ready translated archives.
  Use when the user asks to translate a folder of Markdown files, a web-to-markdown archive, or bulk-translate
  articles, transcripts, or documentation with a specific provider or model.
---

# Batch Translator

Use this skill when the user wants to translate a folder of Markdown articles, a web-to-markdown archive, transcripts, documentation, newsletters, or an article collection into another language.

This skill is designed as the second step in the Atlas publishing workflow:

```text
web-to-markdown -> batch-translator -> book-cover-generate -> epub-book-publish
```

## Core principle

Do not translate large collections inline in chat. Use the scripts in this skill. The translator preserves Markdown structure, YAML frontmatter, links, code blocks, timestamps, and downstream archive metadata.

## Preferred entry point

All commands below use `SKILL_DIR` for the absolute path of this skill directory:

```bash
SKILL_DIR=/absolute/path/to/batch-translator
```

```bash
PYTHONPATH="$SKILL_DIR/scripts" python3 "$SKILL_DIR/scripts/cli.py" translate-archive \
  --archive-dir /path/to/web-to-markdown-output \
  --output-dir /path/to/translated-archive \
  --target-lang "简体中文" \
  --provider gemini \
  --model gemini-2.5-flash \
  --workers 4
```

## Backward-compatible entry point

The legacy command still works for simple directory translation:

```bash
read -rsp "GEMINI_API_KEY: " GEMINI_API_KEY
export GEMINI_API_KEY
python3 "$SKILL_DIR/scripts/translate.py" \
  --src /path/to/source_dir \
  --dst /path/to/output_dir \
  --target-lang "简体中文" \
  --provider gemini \
  --model gemini-2.5-flash \
  --workers 4
unset GEMINI_API_KEY
```

## When to use

- Translate `web-to-markdown` archives while preserving `manifest.json`, `content/`, `metadata/`, and `assets/` structure.
- Translate a folder of Markdown documents with resume support.
- Translate podcast transcripts, article collections, documentation, newsletters, or book chapters.
- Generate translation reports for later EPUB publishing.
- Use a glossary or style guide for consistent terminology.

## Supported providers

- `mock` — local deterministic provider for tests and dry runs.
- `gemini` — Google Gemini streaming endpoint, env var `GEMINI_API_KEY`.
- `openai` — OpenAI-compatible chat completions, env var `OPENAI_API_KEY`.
- `anthropic` — Anthropic Messages streaming endpoint, env var `ANTHROPIC_API_KEY`.
- `deepseek` — OpenAI-compatible endpoint, env var `DEEPSEEK_API_KEY`.
- `qwen` — DashScope OpenAI-compatible endpoint, env var `DASHSCOPE_API_KEY`.
- `glm` — Zhipu BigModel OpenAI-compatible endpoint, env var `ZHIPUAI_API_KEY`.

Never write API keys to files, logs, command history, examples, reports, or output artifacts. Read keys from environment variables only.

## Recommended workflow for agents

1. Inspect the source archive or folder:

```bash
PYTHONPATH="$SKILL_DIR/scripts" python3 "$SKILL_DIR/scripts/cli.py" plan \
  --archive-dir /path/to/source-archive
```

2. Run a small pilot:

```bash
PYTHONPATH="$SKILL_DIR/scripts" python3 "$SKILL_DIR/scripts/cli.py" translate-archive \
  --archive-dir /path/to/source-archive \
  --output-dir /path/to/translated-archive \
  --target-lang "简体中文" \
  --provider gemini \
  --limit 3
```

3. Review one translated Markdown file for quality.

4. Run the full job without `--limit`.

5. Validate the translated archive:

```bash
PYTHONPATH="$SKILL_DIR/scripts" python3 "$SKILL_DIR/scripts/cli.py" validate \
  --archive-dir /path/to/translated-archive
```

## Output contract

The preferred output is an `atlas-translated-content-archive-v1` package:

```text
translated-archive/
├── content/
│   ├── 001-title.md
│   └── 002-title.md
├── assets/
├── metadata/
├── reports/
│   ├── translation-report.json
│   └── quality-report.json
├── manifest.json
└── index.md
```

The output can be consumed by `book-cover-generate` and `epub-book-publish` without guessing file locations.

## Quality rules

The skill validates:

- Markdown files exist and are non-empty.
- Frontmatter is still closed.
- Code fence count remains balanced.
- Source URL and canonical URL are preserved.
- Obvious placeholder tokens did not leak into output.
- Output is not suspiciously shorter than source.
- Failure and warning counts are written into reports.

## Proven behavior to preserve

- Use streaming endpoints for real providers.
- Use skip-if-exists resume by default.
- Preserve code blocks and inline code by protecting them before model calls.
- Preserve URLs and selected machine-readable frontmatter fields.
- Keep worker count conservative by default; use `--workers 3` or `--workers 4` for public APIs.

## 可靠性与续跑

归档输入优先读取 `manifest.json` 中的文章或文档顺序；只有旧格式缺少清单列表时才扫描目录。续跑同时核对原文、语言、模型、术语和配置指纹。变更会重新翻译，输出原子替换；失败时保留已有译文。原归档与译文归档必须分开。报告保留上游 `output_contract`、`schema` 或 `contract`，不可将旧译文标记为新来源的产物。
