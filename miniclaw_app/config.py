from __future__ import annotations

from enum import Enum
from pathlib import Path
from typing import Literal, Optional

import yaml
from pydantic import BaseModel, Field


ModelBackend = Literal["ollama"]


class BehaviorMode(str, Enum):
    MANUAL = "manual"
    AUTONOMOUS = "autonomous"


class ControlMode(str, Enum):
    SAFE = "safe"
    FULL_CONTROL = "full-control"


class ModelConfig(BaseModel):
    backend: ModelBackend = "ollama"
    model_name: str = "qwen2.5:3b-instruct-q4_K_M"
    ollama_host: str = "http://127.0.0.1:11434"
    context_tokens: int = 2048
    temperature: float = 0.7
    max_tokens: int = 256


class PermissionsConfig(BaseModel):
    mode: ControlMode = ControlMode.SAFE
    allow_shell: bool = True
    allow_fs_read: bool = True
    allow_fs_write: bool = True
    require_confirmations: bool = True
    restrict_to_project: bool = True
    allow_external_paths: bool = False

    def apply_mode_defaults(self) -> None:
        if self.mode == ControlMode.FULL_CONTROL:
            self.require_confirmations = False
        else:
            self.require_confirmations = True


class StorageConfig(BaseModel):
    base_dir: Optional[str] = None


class AgentConfig(BaseModel):
    mode: BehaviorMode = BehaviorMode.MANUAL
    max_steps: int = 8


class AppConfig(BaseModel):
    profile: str = "default"
    model: ModelConfig = Field(default_factory=ModelConfig)
    agent: AgentConfig = Field(default_factory=AgentConfig)
    permissions: PermissionsConfig = Field(default_factory=PermissionsConfig)
    storage: StorageConfig = Field(default_factory=StorageConfig)
    project_root: Optional[str] = None


def default_linux_base_dir() -> Path:
    xdg = Path.home() / ".local" / "share"
    return xdg / "miniclaw"


def load_config(path: Optional[str]) -> AppConfig:
    if not path:
        cfg = AppConfig(project_root=str(Path.cwd().resolve()))
        cfg.permissions.apply_mode_defaults()
        return cfg
    cfg_path = Path(path).expanduser()
    data = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) or {}
    cfg = AppConfig.model_validate(data)
    if not cfg.project_root:
        cfg.project_root = str(Path.cwd().resolve())
    cfg.permissions.apply_mode_defaults()
    return cfg


def save_config(path: str, cfg: AppConfig) -> None:
    cfg_path = Path(path).expanduser()
    cfg_path.parent.mkdir(parents=True, exist_ok=True)
    cfg_path.write_text(
        yaml.safe_dump(cfg.model_dump(mode="json"), sort_keys=False),
        encoding="utf-8",
    )


def resolve_storage_base_dir(cfg: AppConfig) -> Path:
    if cfg.storage.base_dir:
        return Path(cfg.storage.base_dir).expanduser()
    return default_linux_base_dir()


def resolve_project_root(cfg: AppConfig) -> Path:
    if cfg.project_root:
        return Path(cfg.project_root).expanduser().resolve()
    return Path.cwd().resolve()
