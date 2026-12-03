from __future__ import annotations

from .mock_provider import MockProvider
from .openai_images import OpenAIImagesProvider
from .gemini_images import GeminiImagesProvider
from .openai_compatible import OpenAICompatibleImagesProvider


def get_provider(name: str):
    normalized = (name or "mock").strip().lower()
    if normalized == "mock":
        return MockProvider()
    if normalized == "openai":
        return OpenAIImagesProvider()
    if normalized == "gemini":
        return GeminiImagesProvider()
    if normalized == "openai-compatible":
        return OpenAICompatibleImagesProvider(
            name="openai-compatible",
            base_url_env="OPENAI_BASE_URL",
            key_env="OPENAI_API_KEY",
            default_base_url="",
            default_model="gpt-image-1",
        )
    raise KeyError(f"Unknown image provider: {name}")
