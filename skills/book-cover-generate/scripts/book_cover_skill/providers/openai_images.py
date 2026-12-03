from __future__ import annotations

import base64
import os
from pathlib import Path
from .base import ProviderRequest, ProviderResult, combined_prompt


class OpenAIImagesProvider:
    name = "openai"

    def generate(self, request: ProviderRequest) -> ProviderResult:
        api_key = os.environ.get("OPENAI_API_KEY")
        if not api_key:
            raise RuntimeError("OPENAI_API_KEY is required for provider=openai")
        try:
            from openai import OpenAI
        except Exception as exc:
            raise RuntimeError("Install requirements-providers.txt to use provider=openai") from exc

        request.output_path.parent.mkdir(parents=True, exist_ok=True)
        base_url = (request.metadata.get("base_url") or os.environ.get("OPENAI_BASE_URL") or "").strip() or None
        client = OpenAI(api_key=api_key, base_url=base_url) if base_url else OpenAI(api_key=api_key)
        model = request.model or os.environ.get("BOOK_COVER_OPENAI_IMAGE_MODEL", "gpt-image-1")
        prompt = combined_prompt(request)
        response = client.images.generate(model=model, prompt=prompt, size=request.size, n=1)
        item = response.data[0]
        if getattr(item, "b64_json", None):
            request.output_path.write_bytes(base64.b64decode(item.b64_json))
        elif getattr(item, "url", None):
            import requests
            r = requests.get(item.url, timeout=60)
            r.raise_for_status()
            request.output_path.write_bytes(r.content)
        else:
            raise RuntimeError("OpenAI image response did not include b64_json or url")
        return ProviderResult(output_path=request.output_path, status="ok", model=model)
