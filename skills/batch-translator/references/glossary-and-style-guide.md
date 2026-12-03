# Glossary and Style Guide

Use glossaries to keep terminology stable across large batches.

Supported glossary formats:

```json
{
  "prompt engineering": "提示词工程",
  "large language model": "大语言模型"
}
```

or:

```text
prompt engineering,提示词工程
large language model,大语言模型
```

Style modes:

- `literal`: accuracy-first, low editorial rewriting.
- `fluent`: natural idiomatic translation.
- `publishing`: professional long-form publishing tone.
- `technical`: preserve technical names, commands, and identifiers aggressively.
