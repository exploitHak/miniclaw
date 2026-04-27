from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .agent import AgentContext, chat_once
from .config import AppConfig, BehaviorMode, resolve_storage_base_dir
from .tools import PermissionError


@dataclass
class LoopResult:
    ok: bool
    summary: str
    log_path: Path


def _now_stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def _append_log(log_path: Path, event: dict[str, Any]) -> None:
    payload = {"timestamp": datetime.now(timezone.utc).isoformat(), **event}
    with log_path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload) + "\n")


def _extract_json(text: str) -> dict[str, Any]:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        if len(lines) >= 3:
            cleaned = "\n".join(lines[1:-1]).strip()
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start == -1 or end == -1 or end < start:
        raise ValueError("Model did not return a JSON object.")
    return json.loads(cleaned[start : end + 1])


def _build_system_prompt(cfg: AppConfig) -> str:
    return (
        "You are Miniclaw running in autonomous mode.\n"
        "Return exactly one JSON object and no extra prose.\n"
        "Allowed actions: respond, read_file, write_file, run_shell, finish.\n"
        "Schema:\n"
        '{"plan_step":"short step","action":"respond|read_file|write_file|run_shell|finish",'
        '"path":"optional path","cwd":"optional cwd","command":"optional command",'
        '"content":"optional file content","message":"optional operator message"}\n'
        "Rules:\n"
        "- Stay within the provided project root unless explicit outside access is allowed.\n"
        "- Do not ask for background loops.\n"
        "- Prefer read_file before write_file.\n"
        "- Use run_shell only when necessary.\n"
        "- Use finish when the task is complete or blocked.\n"
        f"- Max steps available: {cfg.agent.max_steps}."
    )


def _build_user_prompt(cfg: AppConfig, task: str, history: list[dict[str, Any]]) -> str:
    serialized = json.dumps(history[-10:], indent=2)
    return (
        f"Project root: {cfg.project_root}\n"
        f"Behavior mode: {cfg.agent.mode.value}\n"
        f"Control level: {cfg.permissions.mode.value}\n"
        f"External paths allowed: {cfg.permissions.allow_external_paths}\n"
        f"Task: {task}\n"
        f"Recent log: {serialized}"
    )


def _run_action(ctx: AgentContext, action: dict[str, Any]) -> str:
    action_type = action.get("action")
    if action_type == "respond":
        return str(action.get("message") or "")
    if action_type == "read_file":
        path = str(action.get("path") or "")
        return ctx.files.read_text(path)
    if action_type == "write_file":
        path = str(action.get("path") or "")
        content = str(action.get("content") or "")
        ctx.files.write_text(path, content)
        return f"Wrote {path}"
    if action_type == "run_shell":
        command = str(action.get("command") or "")
        cwd = action.get("cwd")
        result = ctx.shell.run(command, cwd=str(cwd) if cwd else None)
        return result.output
    if action_type == "finish":
        return str(action.get("message") or "Task finished.")
    raise ValueError(f"Unknown action: {action_type}")


def run_autonomous_task(ctx: AgentContext, task: str) -> LoopResult:
    if ctx.cfg.agent.mode != BehaviorMode.AUTONOMOUS:
        raise RuntimeError("Autonomous task execution is disabled in manual mode.")

    logs_dir = resolve_storage_base_dir(ctx.cfg) / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)
    log_path = logs_dir / f"autonomy_{_now_stamp()}.jsonl"
    history: list[dict[str, Any]] = []

    _append_log(log_path, {"type": "session_start", "task": task})

    for step_number in range(1, ctx.cfg.agent.max_steps + 1):
        planner_text = chat_once(
            ctx.cfg,
            _build_user_prompt(ctx.cfg, task, history),
            system=_build_system_prompt(ctx.cfg),
        ).text
        _append_log(log_path, {"type": "planner_raw", "step": step_number, "text": planner_text})

        try:
            action = _extract_json(planner_text)
        except Exception as exc:
            _append_log(log_path, {"type": "error", "step": step_number, "message": str(exc)})
            return LoopResult(ok=False, summary=str(exc), log_path=log_path)

        _append_log(log_path, {"type": "planner_action", "step": step_number, "action": action})

        try:
            output = _run_action(ctx, action)
        except (PermissionError, Exception) as exc:
            _append_log(log_path, {"type": "blocked", "step": step_number, "message": str(exc)})
            return LoopResult(ok=False, summary=str(exc), log_path=log_path)

        step_record = {
            "step": step_number,
            "plan_step": action.get("plan_step", ""),
            "action": action.get("action", ""),
            "output": output[:4000],
        }
        history.append(step_record)
        _append_log(log_path, {"type": "step_result", **step_record})

        if action.get("action") == "finish":
            return LoopResult(ok=True, summary=output, log_path=log_path)

    summary = "Step limit reached before completion."
    _append_log(log_path, {"type": "error", "message": summary})
    return LoopResult(ok=False, summary=summary, log_path=log_path)
