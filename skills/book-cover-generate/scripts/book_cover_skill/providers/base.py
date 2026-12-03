from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Protocol


@dataclass
class ProviderRequest:
    positive_prompt: str
    negative_prompt: str
    output_path: Path
    size: str = "1024x1536"
    model: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ProviderResult:
    output_path: Path
    status: str = "ok"
    model: str = ""
    warnings: List[str] = field(default_factory=list)
    raw: Dict[str, Any] = field(default_factory=dict)


class ImageProvider(Protocol):
    name: str
    def generate(self, request: ProviderRequest) -> ProviderResult:
        ...


def combined_prompt(request: ProviderRequest) -> str:
    return request.positive_prompt + "\n\nNEGATIVE PROMPT:\n" + request.negative_prompt
