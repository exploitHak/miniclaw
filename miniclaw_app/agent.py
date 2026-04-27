from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from .config import AppConfig, resolve_project_root, resolve_storage_base_dir
from .model_backends import build_backend
from .models import ChatRequest, ChatResponse
from .storage import TaskStore
from .tools import FileTool, ShellTool


@dataclass
class AgentContext:
    cfg: AppConfig
    tasks: TaskStore
    shell: ShellTool
    files: FileTool


def build_context(cfg: AppConfig) -> AgentContext:
    base_dir = resolve_storage_base_dir(cfg)
    project_root = resolve_project_root(cfg)
    base_dir.mkdir(parents=True, exist_ok=True)
    return AgentContext(
        cfg=cfg,
        tasks=TaskStore(base_dir=base_dir),
        shell=ShellTool(cfg.permissions, project_root=project_root),
        files=FileTool(cfg.permissions, project_root=project_root),
    )


def chat_once(
    cfg: AppConfig,
    prompt: str,
    *,
    system: Optional[str] = None,
    model_name: Optional[str] = None,
) -> ChatResponse:
    backend_name = cfg.model.backend
    backend = build_backend(
        backend=backend_name,
        model_name=(model_name or cfg.model.model_name),
        ollama_host=cfg.model.ollama_host,
        context_tokens=cfg.model.context_tokens,
    )
    req = ChatRequest(
        prompt=prompt,
        system=system or "You are Miniclaw, a concise helpful assistant.",
        max_tokens=cfg.model.max_tokens,
        temperature=cfg.model.temperature,
    )
    return backend.chat(req)
