from __future__ import annotations

import re

from .base import TranslationProvider


class MockProvider(TranslationProvider):
    """Deterministic provider for tests and smoke runs.

    It intentionally does not attempt real translation. It marks translatable text while
    preserving Markdown control lines and protected placeholders.
    """

    name = "mock"
    default_model = "mock-translation-model"
    env_var = None

    def translate(self, prompt: str) -> str:
        chunk = self._extract_source(prompt)
        target = self._extract_target(prompt)
        return self._mock_translate_markdown(chunk, target)

    @staticmethod
    def _extract_source(prompt: str) -> str:
        match = re.search(r"SOURCE CHUNK START\n(?P<body>[\s\S]*?)\nSOURCE CHUNK END", prompt)
        return match.group("body") if match else prompt

    @staticmethod
    def _extract_target(prompt: str) -> str:
        match = re.search(r"into ([^\.\n]+)", prompt)
        return match.group(1).strip() if match else "translated"

    @staticmethod
    def _mock_translate_markdown(text: str, target: str) -> str:
        out: list[str] = []
        in_fence = False
        for line in text.splitlines():
            stripped = line.strip()
            if stripped.startswith(("```", "~~~")):
                in_fence = not in_fence
                out.append(line)
                continue
            if not stripped or in_fence:
                out.append(line)
                continue
            if stripped.startswith("@@ATLAS_TRANSLATION_PROTECTED_") and stripped.endswith("@@"):
                out.append(line)
                continue
            if stripped.startswith(("- ", "* ", "> ")):
                prefix = line[: len(line) - len(line.lstrip())]
                marker = line.lstrip()[:2]
                content = line.lstrip()[2:]
                out.append(f"{prefix}{marker}[{target}] {content}")
                continue
            if re.match(r"^#{1,6}\s+", stripped):
                hashes, content = stripped.split(" ", 1)
                leading = line[: len(line) - len(line.lstrip())]
                out.append(f"{leading}{hashes} [{target}] {content}")
                continue
            out.append(f"[{target}] {line}")
        return "\n".join(out)
