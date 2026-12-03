from __future__ import annotations

import os
from .base import ProviderRequest, ProviderResult, combined_prompt


class GeminiImagesProvider:
    name = "gemini"

    def generate(self, request: ProviderRequest) -> ProviderResult:
        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            raise RuntimeError("GEMINI_API_KEY is required for provider=gemini")
        try:
            from google import genai
        except Exception as exc:
            raise RuntimeError("Install requirements-providers.txt to use provider=gemini") from exc

        request.output_path.parent.mkdir(parents=True, exist_ok=True)
        model = request.model or os.environ.get("BOOK_COVER_GEMINI_IMAGE_MODEL", "gemini-2.5-flash-image-preview")
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(model=model, contents=[combined_prompt(request)])
        for candidate in getattr(response, "candidates", []) or []:
            content = getattr(candidate, "content", None)
            for part in getattr(content, "parts", []) or []:
                inline = getattr(part, "inline_data", None)
                if inline and getattr(inline, "data", None):
                    request.output_path.write_bytes(inline.data)
                    return ProviderResult(output_path=request.output_path, status="ok", model=model)
        raise RuntimeError("Gemini image response did not include inline image data")
