from __future__ import annotations

from html import escape

from fastapi import FastAPI, Form
from fastapi.responses import HTMLResponse, RedirectResponse

from .agent import build_context, chat_once
from .autonomy import run_autonomous_task
from .config import AppConfig, BehaviorMode, ControlMode, resolve_project_root, save_config
from .ollama import list_models


def _page(cfg: AppConfig, message: str = "", output: str = "") -> str:
    behavior_options = []
    for mode in BehaviorMode:
        selected = " selected" if cfg.agent.mode == mode else ""
        behavior_options.append(f'<option value="{mode.value}"{selected}>{mode.value}</option>')
    control_options = []
    for mode in ControlMode:
        selected = " selected" if cfg.permissions.mode == mode else ""
        control_options.append(f'<option value="{mode.value}"{selected}>{mode.value}</option>')
    model_options = []
    model_error = ""
    try:
        models = list_models(cfg.model.ollama_host)
    except RuntimeError as exc:
        models = []
        model_error = str(exc)
    for model in models:
        selected = " selected" if cfg.model.model_name == model.name else ""
        model_options.append(f'<option value="{model.name}"{selected}>{model.name}</option>')
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Miniclaw</title>
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <style>
    :root {{
      --bg: #f3efe5;
      --panel: #fffaf1;
      --ink: #1d1d1d;
      --accent: #0c7c59;
      --line: #d9ccb5;
    }}
    body {{ font-family: Georgia, serif; background: linear-gradient(135deg, #f8f3ea, #ece3d2); color: var(--ink); margin: 0; }}
    main {{ max-width: 840px; margin: 32px auto; background: var(--panel); border: 1px solid var(--line); border-radius: 18px; padding: 24px; box-shadow: 0 18px 50px rgba(0,0,0,0.08); }}
    h1 {{ margin-top: 0; }}
    form {{ display: grid; gap: 14px; }}
    textarea, input, select {{ width: 100%; padding: 12px; border-radius: 10px; border: 1px solid var(--line); background: #fff; box-sizing: border-box; }}
    button {{ padding: 12px 16px; border: 0; border-radius: 999px; background: var(--accent); color: white; cursor: pointer; }}
    .meta {{ color: #555; font-size: 14px; }}
    .card {{ margin-top: 18px; padding: 16px; border: 1px solid var(--line); border-radius: 12px; background: #fff; white-space: pre-wrap; }}
  </style>
</head>
<body>
  <main>
    <h1>Miniclaw Web UI</h1>
    <p class="meta">Interface: Web</p>
    <p class="meta">Mode: {escape(cfg.agent.mode.value)}</p>
    <p class="meta">Control level: {escape(cfg.permissions.mode.value)}</p>
    <p class="meta">Project root: {escape(str(resolve_project_root(cfg)))}</p>
    <p class="meta">Model: {escape(cfg.model.model_name)} via Ollama at {escape(cfg.model.ollama_host)}</p>
    <form method="post" action="/settings">
      <label>Agent mode</label>
      <select name="agent_mode">{''.join(behavior_options)}</select>
      <label>Control level</label>
      <select name="control_mode">{''.join(control_options)}</select>
      <label>AI model</label>
      <select name="model_name">{''.join(model_options) if model_options else f'<option value="{escape(cfg.model.model_name)}">{escape(cfg.model.model_name)}</option>'}</select>
      <label><input type="checkbox" name="allow_external_paths" {"checked" if cfg.permissions.allow_external_paths else ""}> Allow access outside project folder</label>
      <button type="submit">Update settings</button>
    </form>
    {f'<div class="card">{escape(model_error)}</div>' if model_error else ''}
    <form method="post" action="/chat">
      <label>Prompt</label>
      <textarea name="prompt" rows="8" placeholder="Ask Miniclaw something..."></textarea>
      <button type="submit">Send</button>
    </form>
    <form method="post" action="/run-task">
      <label>Autonomous task</label>
      <textarea name="task" rows="6" placeholder="Run a bounded task when autonomous mode is enabled"></textarea>
      <button type="submit">Run task</button>
    </form>
    {f'<div class="card">{escape(message)}</div>' if message else ''}
    {f'<div class="card">{escape(output)}</div>' if output else ''}
  </main>
</body>
</html>"""


def create_app(cfg: AppConfig, config_path: str | None = None) -> FastAPI:
    app = FastAPI(title="Miniclaw")

    @app.get("/", response_class=HTMLResponse)
    def home() -> str:
        return _page(cfg)

    @app.post("/settings")
    def set_mode(
        agent_mode: str = Form(...),
        control_mode: str = Form(...),
        model_name: str = Form(...),
        allow_external_paths: str | None = Form(None),
    ) -> RedirectResponse:
        cfg.agent.mode = BehaviorMode(agent_mode)
        cfg.permissions.mode = ControlMode(control_mode)
        cfg.model.model_name = model_name
        cfg.permissions.allow_external_paths = allow_external_paths is not None
        cfg.permissions.apply_mode_defaults()
        build_context(cfg)
        if config_path:
            save_config(config_path, cfg)
        return RedirectResponse(url="/", status_code=303)

    @app.post("/chat", response_class=HTMLResponse)
    def send_chat(prompt: str = Form(...)) -> str:
        response = chat_once(cfg, prompt)
        return _page(cfg, message=prompt, output=response.text)

    @app.post("/run-task", response_class=HTMLResponse)
    def run_task(task: str = Form(...)) -> str:
        if cfg.agent.mode != BehaviorMode.AUTONOMOUS:
            return _page(
                cfg,
                message=task,
                output="Autonomous mode is off. Switch mode to autonomous before running tasks.",
            )
        try:
            result = run_autonomous_task(build_context(cfg), task)
        except RuntimeError as exc:
            return _page(cfg, message=task, output=str(exc))
        return _page(cfg, message=task, output=f"{result.summary}\nlog: {result.log_path}")

    return app
