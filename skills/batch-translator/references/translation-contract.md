# Atlas Translation Archive Contract

`batch-translator` accepts two source shapes:

1. A plain Markdown directory.
2. An `atlas-content-archive-v1` package produced by `web-to-markdown`.

The preferred output shape is `atlas-translated-content-archive-v1`:

```text
translated-archive/
├── content/
├── assets/
├── metadata/
├── reports/
│   ├── translation-report.json
│   └── quality-report.json
├── manifest.json
└── index.md
```

## Manifest fields

```json
{
  "schema": "atlas-translated-content-archive-v1",
  "target_language": "简体中文",
  "translation_provider": "gemini",
  "translation_model": "gemini-2.5-flash",
  "documents_total": 12,
  "documents_succeeded": 12,
  "documents_failed": 0,
  "documents": []
}
```

Downstream skills should use `manifest.json` as the source of truth and read translated Markdown from `content/`.
