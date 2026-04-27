from __future__ import annotations

import shlex
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from .config import PermissionsConfig


@dataclass(frozen=True)
class ToolResult:
    ok: bool
    output: str


class PermissionError(RuntimeError):
    pass


def _confirm(prompt: str) -> bool:
    ans = input(f"{prompt} [y/N]: ").strip().lower()
    return ans in {"y", "yes"}


class ShellTool:
    def __init__(self, permissions: PermissionsConfig, project_root: Path):
        self.permissions = permissions
        self.project_root = project_root.resolve()

    def _resolve_cwd(self, cwd: Optional[str]) -> Path:
        if cwd:
            candidate = Path(cwd).expanduser()
            if not candidate.is_absolute():
                candidate = self.project_root / candidate
            base = candidate.resolve()
        else:
            base = self.project_root
        if self.permissions.restrict_to_project and not self.permissions.allow_external_paths:
            if self.project_root not in (base, *base.parents):
                raise PermissionError(f"Path outside project root is blocked: {base}")
        return base

    def run(self, command: str, *, cwd: Optional[str] = None) -> ToolResult:
        if not self.permissions.allow_shell:
            raise PermissionError("Shell tool disabled (enable allow_shell).")
        if self.permissions.require_confirmations:
            pretty = command if len(command) <= 200 else command[:200] + "..."
            if not _confirm(f"Run shell command: {pretty}?"):
                return ToolResult(ok=False, output="Cancelled by user.")
        args = shlex.split(command)
        p = subprocess.run(
            args,
            cwd=self._resolve_cwd(cwd),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        return ToolResult(ok=p.returncode == 0, output=p.stdout)


class FileTool:
    def __init__(self, permissions: PermissionsConfig, project_root: Path):
        self.permissions = permissions
        self.project_root = project_root.resolve()

    def _resolve_path(self, path: str) -> Path:
        p = Path(path).expanduser()
        if not p.is_absolute():
            p = self.project_root / p
        p = p.resolve()
        if self.permissions.restrict_to_project and not self.permissions.allow_external_paths:
            if self.project_root not in (p, *p.parents):
                raise PermissionError(f"Path outside project root is blocked: {p}")
        return p

    def read_text(self, path: str) -> str:
        if not self.permissions.allow_fs_read:
            raise PermissionError("File read disabled (enable allow_fs_read).")
        p = self._resolve_path(path)
        return p.read_text(encoding="utf-8")

    def write_text(self, path: str, content: str) -> None:
        if not self.permissions.allow_fs_write:
            raise PermissionError("File write disabled (enable allow_fs_write).")
        if self.permissions.require_confirmations:
            if not _confirm(f"Write file: {path}?"):
                return
        p = self._resolve_path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
