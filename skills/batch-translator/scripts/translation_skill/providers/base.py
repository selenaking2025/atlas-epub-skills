from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class ProviderInfo:
    name: str
    model: str
    env_var: str | None = None


class TranslationProvider(ABC):
    name = "base"
    default_model = ""
    env_var: str | None = None

    def __init__(self, api_key: str | None = None, model: str | None = None, timeout: int = 900):
        self.api_key = api_key
        self.model = model or self.default_model
        self.timeout = timeout

    @abstractmethod
    def translate(self, prompt: str) -> str:
        raise NotImplementedError

    def info(self) -> ProviderInfo:
        return ProviderInfo(name=self.name, model=self.model, env_var=self.env_var)
