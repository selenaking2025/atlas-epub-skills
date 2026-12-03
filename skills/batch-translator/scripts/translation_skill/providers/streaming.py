from __future__ import annotations

import json
import urllib.error
import urllib.request

from .base import TranslationProvider


class GeminiProvider(TranslationProvider):
    name = "gemini"
    default_model = "gemini-2.5-flash"
    env_var = "GEMINI_API_KEY"

    def translate(self, prompt: str) -> str:
        if not self.api_key:
            raise RuntimeError(f"set {self.env_var} env var")
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model}:streamGenerateContent?alt=sse&key={self.api_key}"
        )
        body = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": 0.2,
                "maxOutputTokens": 65536,
                "thinkingConfig": {"thinkingBudget": 0},
            },
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        chunks: list[str] = []
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            for raw in resp:
                line = raw.decode("utf-8").strip()
                if not line.startswith("data:"):
                    continue
                payload = line[5:].strip()
                if not payload:
                    continue
                try:
                    data = json.loads(payload)
                    parts = data["candidates"][0]["content"]["parts"]
                    for part in parts:
                        if "text" in part:
                            chunks.append(part["text"])
                except (json.JSONDecodeError, KeyError, IndexError):
                    continue
        if not chunks:
            raise RuntimeError("empty gemini stream response")
        return "".join(chunks)


class OpenAICompatProvider(TranslationProvider):
    endpoint = ""
    name = "openai-compatible"
    default_model = ""
    env_var = None

    def translate(self, prompt: str) -> str:
        if not self.api_key:
            raise RuntimeError(f"set {self.env_var} env var")
        body = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.2,
            "stream": True,
        }
        req = urllib.request.Request(
            self.endpoint,
            data=json.dumps(body).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
            method="POST",
        )
        chunks: list[str] = []
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            for raw in resp:
                line = raw.decode("utf-8").strip()
                if not line.startswith("data:"):
                    continue
                payload = line[5:].strip()
                if payload in ("", "[DONE]"):
                    continue
                try:
                    data = json.loads(payload)
                    delta = data["choices"][0]["delta"].get("content")
                    if delta:
                        chunks.append(delta)
                except (json.JSONDecodeError, KeyError, IndexError):
                    continue
        if not chunks:
            raise RuntimeError(f"empty {self.name} stream response")
        return "".join(chunks)


class OpenAIProvider(OpenAICompatProvider):
    name = "openai"
    default_model = "gpt-4o-mini"
    env_var = "OPENAI_API_KEY"
    endpoint = "https://api.openai.com/v1/chat/completions"


class DeepSeekProvider(OpenAICompatProvider):
    name = "deepseek"
    default_model = "deepseek-chat"
    env_var = "DEEPSEEK_API_KEY"
    endpoint = "https://api.deepseek.com/v1/chat/completions"


class QwenProvider(OpenAICompatProvider):
    name = "qwen"
    default_model = "qwen-plus"
    env_var = "DASHSCOPE_API_KEY"
    endpoint = "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"


class GLMProvider(OpenAICompatProvider):
    name = "glm"
    default_model = "glm-4-flash"
    env_var = "ZHIPUAI_API_KEY"
    endpoint = "https://open.bigmodel.cn/api/paas/v4/chat/completions"


class AnthropicProvider(TranslationProvider):
    name = "anthropic"
    default_model = "claude-haiku-4-5-20251001"
    env_var = "ANTHROPIC_API_KEY"

    def translate(self, prompt: str) -> str:
        if not self.api_key:
            raise RuntimeError(f"set {self.env_var} env var")
        body = {
            "model": self.model,
            "max_tokens": 16000,
            "stream": True,
            "messages": [{"role": "user", "content": prompt}],
        }
        req = urllib.request.Request(
            "https://api.anthropic.com/v1/messages",
            data=json.dumps(body).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "x-api-key": self.api_key,
                "anthropic-version": "2023-06-01",
            },
            method="POST",
        )
        chunks: list[str] = []
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            for raw in resp:
                line = raw.decode("utf-8").strip()
                if not line.startswith("data:"):
                    continue
                payload = line[5:].strip()
                if not payload:
                    continue
                try:
                    data = json.loads(payload)
                    if data.get("type") == "content_block_delta":
                        delta = data.get("delta", {}).get("text")
                        if delta:
                            chunks.append(delta)
                except json.JSONDecodeError:
                    continue
        if not chunks:
            raise RuntimeError("empty anthropic stream response")
        return "".join(chunks)
