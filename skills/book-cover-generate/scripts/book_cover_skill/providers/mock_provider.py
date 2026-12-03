from __future__ import annotations

from PIL import Image
from .base import ProviderRequest, ProviderResult

# A tiny valid PNG. The mock provider is intentionally not a cover generator.


class MockProvider:
    """Test-only provider.

    This does not produce a publishable cover. It writes a tiny placeholder PNG and a prompt
    card text file so tests and CI can run without calling an external AI image model. Real
    publication output should use openai, gemini, or openai-compatible (with custom base_url).
    """

    name = "mock"

    def generate(self, request: ProviderRequest) -> ProviderResult:
        request.output_path.parent.mkdir(parents=True, exist_ok=True)
        Image.new("RGB", (8, 8), (245, 240, 230)).save(request.output_path, format="PNG")
        request.output_path.with_suffix(".prompt-card.txt").write_text(
            "MOCK PROVIDER OUTPUT - NOT A PUBLISHABLE COVER\n\n"
            f"model: {request.model or 'mock'}\n"
            f"size: {request.size}\n\n"
            "PROMPT:\n"
            f"{request.positive_prompt}\n\n"
            "NEGATIVE PROMPT:\n"
            f"{request.negative_prompt}\n",
            encoding="utf-8",
        )
        return ProviderResult(
            output_path=request.output_path,
            status="mock",
            model=request.model or "mock",
            warnings=["Mock provider wrote a placeholder PNG only; use a real provider for final covers."],
        )
