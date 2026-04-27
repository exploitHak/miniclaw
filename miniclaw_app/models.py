from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class ChatRequest:
    prompt: str
    system: str = "You are Miniclaw, a concise helpful assistant."
    max_tokens: int = 256
    temperature: float = 0.7


@dataclass(frozen=True)
class ChatResponse:
    text: str
    backend: str
    model_path: Optional[str] = None

