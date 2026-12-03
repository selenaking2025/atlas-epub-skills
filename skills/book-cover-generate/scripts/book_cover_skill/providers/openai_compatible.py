from __future__ import annotations

import base64
import os
import requests
from .base import ProviderRequest, ProviderResult, combined_prompt


class OpenAICompatibleImagesProvider:
    def __init__(self, name: str, base_url_env: str, key_env: str, default_base_url: str = "", default_model: str = ""):
        self.name = name
        self.base_url_env = base_url_env
        self.key_env = key_env
        self.default_base_url = default_base_url
        self.default_model = default_model

    def generate(self, request: ProviderRequest) -> ProviderResult:
        api_key = os.environ.get(self.key_env)
        if not api_key:
            raise RuntimeError(f"{self.key_env} is required for provider={self.name}")
        base_url = (request.metadata.get("base_url") or os.environ.get(self.base_url_env, self.default_base_url) or "").strip().rstrip("/")
        if not base_url:
            raise RuntimeError(f"{self.base_url_env} or --base-url is required for provider={self.name}")
        model = request.model or self.default_model or os.environ.get("BOOK_COVER_IMAGE_MODEL", "")
        payload = {
            "model": model,
            "prompt": combined_prompt(request),
            "size": request.size,
            "n": 1,
            "response_format": "b64_json",
        }
        request.output_path.parent.mkdir(parents=True, exist_ok=True)
        resp = requests.post(
            f"{base_url}/images/generations",
            json=payload,
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=120,
        )
        resp.raise_for_status()
        data = resp.json()
        item = (data.get("data") or [{}])[0]
        if item.get("b64_json"):
            request.output_path.write_bytes(base64.b64decode(item["b64_json"]))
        elif item.get("url"):
            r = requests.get(item["url"], timeout=60)
            r.raise_for_status()
            request.output_path.write_bytes(r.content)
        else:
            raise RuntimeError(f"{self.name} image response did not include b64_json or url")
        return ProviderResult(output_path=request.output_path, status="ok", model=model)
