from __future__ import annotations

import json
from typing import Protocol
from urllib import error, request

from .ollama import list_models
from .models import ChatRequest, ChatResponse


class ChatBackend(Protocol):
    name: str

    def chat(self, req: ChatRequest) -> ChatResponse: ...


class OllamaBackend:
    name = "ollama"

    def __init__(self, host: str, model_name: str, context_tokens: int):
        self.host = host.rstrip("/")
        self.model_name = model_name
        self.context_tokens = context_tokens

    def ensure_model_exists(self) -> None:
        models = list_models(self.host)
        names = {model.name for model in models}
        if self.model_name not in names:
            raise RuntimeError(
                f"Ollama model '{self.model_name}' is not installed on this system. Pull it first with 'ollama pull {self.model_name}'."
            )

    def chat(self, req: ChatRequest) -> ChatResponse:
        self.ensure_model_exists()
        try:
            payload = json.dumps(
                {
                    "model": self.model_name,
                    "prompt": f"{req.system}\n\nUser: {req.prompt}\nAssistant:",
                    "stream": False,
                    "options": {
                        "num_ctx": self.context_tokens,
                        "temperature": req.temperature,
                        "num_predict": req.max_tokens,
                    },
                }
            ).encode("utf-8")
            req_obj = request.Request(
                url=f"{self.host}/api/generate",
                data=payload,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with request.urlopen(req_obj, timeout=120) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except error.URLError as exc:
            raise RuntimeError(
                f"Could not reach Ollama at {self.host}. Start Ollama first and ensure the model is pulled."
            ) from exc
        text = (data.get("response") or "").strip()
        return ChatResponse(text=text, backend=self.name, model_path=self.model_name)


def build_backend(
    backend: str,
    model_name: str,
    ollama_host: str,
    context_tokens: int,
) -> ChatBackend:
    if backend == "ollama":
        return OllamaBackend(host=ollama_host, model_name=model_name, context_tokens=context_tokens)
    raise ValueError(f"Unknown backend: {backend}")
