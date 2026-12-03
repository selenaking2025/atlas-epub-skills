# Provider Adapters

Provider adapters live under `scripts/translation_skill/providers/`.

Each provider implements:

```python
class TranslationProvider:
    name: str
    default_model: str
    env_var: str | None
    def translate(self, prompt: str) -> str: ...
```

Rules:

1. API keys are read only from environment variables.
2. Real providers should use streaming endpoints when available.
3. Providers must return plain translated Markdown text.
4. Provider-specific errors should bubble up so retry logic can handle them.
5. A deterministic `mock` provider must remain available for tests and CI.
