from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass(frozen=True)
class Task:
    id: str
    title: str
    created_at: str
    status: str = "open"
    notes: str = ""


class TaskStore:
    def __init__(self, base_dir: Path):
        self.base_dir = base_dir
        self.tasks_dir = base_dir / "tasks"
        self.tasks_dir.mkdir(parents=True, exist_ok=True)

    def _task_path(self, task_id: str) -> Path:
        return self.tasks_dir / f"{task_id}.json"

    def create(self, title: str) -> Task:
        task_id = datetime.now(timezone.utc).strftime("task_%Y%m%d%H%M%S%f")
        task = Task(id=task_id, title=title, created_at=_utc_now_iso())
        self._task_path(task.id).write_text(json.dumps(task.__dict__, indent=2), encoding="utf-8")
        return task

    def list(self) -> List[Task]:
        tasks: List[Task] = []
        for p in sorted(self.tasks_dir.glob("task_*.json")):
            data = json.loads(p.read_text(encoding="utf-8"))
            tasks.append(Task(**data))
        return tasks

    def get(self, task_id: str) -> Optional[Task]:
        p = self._task_path(task_id)
        if not p.exists():
            return None
        data = json.loads(p.read_text(encoding="utf-8"))
        return Task(**data)

    def update(self, task_id: str, patch: Dict[str, Any]) -> Optional[Task]:
        task = self.get(task_id)
        if not task:
            return None
        data = dict(task.__dict__)
        data.update(patch)
        new_task = Task(**data)
        self._task_path(task_id).write_text(json.dumps(new_task.__dict__, indent=2), encoding="utf-8")
        return new_task
