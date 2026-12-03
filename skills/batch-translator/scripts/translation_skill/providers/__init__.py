from __future__ import annotations

import os

from .base import TranslationProvider
from .mock_provider import MockProvider
from .streaming import (
    AnthropicProvider,
    DeepSeekProvider,
    GeminiProvider,
    GLMProvider,
    OpenAIProvider,
    QwenProvider,
)

PROVIDER_CLASSES: dict[str, type[TranslationProvider]] = {
    "mock": MockProvider,
    "gemini": GeminiProvider,
    "openai": OpenAIProvider,
    "anthropic": AnthropicProvider,
    "deepseek": DeepSeekProvider,
    "qwen": QwenProvider,
    "glm": GLMProvider,
}


def provider_names() -> list[str]:
    return sorted(PROVIDER_CLASSES)


def create_provider(name: str, model: str | None = None, timeout: int = 900) -> TranslationProvider:
    if name not in PROVIDER_CLASSES:
        raise ValueError(f"unknown provider: {name}")
    cls = PROVIDER_CLASSES[name]
    api_key = os.environ.get(cls.env_var) if cls.env_var else None
    if cls.env_var and not api_key:
        raise RuntimeError(f"ERROR: set {cls.env_var} env var")
    return cls(api_key=api_key, model=model, timeout=timeout)


def default_model(name: str) -> str:
    if name not in PROVIDER_CLASSES:
        raise ValueError(f"unknown provider: {name}")
    return PROVIDER_CLASSES[name].default_model
