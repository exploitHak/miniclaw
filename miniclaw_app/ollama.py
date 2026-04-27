from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any
from urllib import error, request


@dataclass(frozen=True)
class OllamaModel:
    name: str
    size_bytes: int | None = None


def _get_json(url: str, timeout: int = 30) -> dict[str, Any]:
    req = request.Request(url=url, method="GET")
    with request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def list_models(host: str) -> list[OllamaModel]:
    base = host.rstrip("/")
    try:
        payload = _get_json(f"{base}/api/tags")
    except error.URLError as exc:
        raise RuntimeError(f"Could not reach Ollama at {host}. Start Ollama first.") from exc

    models: list[OllamaModel] = []
    for item in payload.get("models", []):
        name = item.get("name")
        if not name:
            continue
        models.append(OllamaModel(name=name, size_bytes=item.get("size")))
    return models

