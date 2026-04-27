from __future__ import annotations

import argparse
import sys

from .agent import build_context, chat_once
from .autonomy import run_autonomous_task
from .config import BehaviorMode, ControlMode, load_config, resolve_project_root, save_config
from .ollama import list_models
from .tools import PermissionError


def _choose_interface() -> str:
    print("Choose interface: [1] Terminal (CLI) or [2] Web UI")
    choice = input("> ").strip()
    return "web" if choice == "2" else "cli"


def _print_status(cfg, interface: str) -> None:
    print(f"Interface: {interface}")
    print(f"Mode: {cfg.agent.mode.value}")
    print(f"Control level: {cfg.permissions.mode.value}")
    print(f"Model: {cfg.model.model_name}")
    print(f"Project root: {resolve_project_root(cfg)}")


def _choose_model(cfg, config_path: str | None) -> None:
    try:
        models = list_models(cfg.model.ollama_host)
    except RuntimeError as exc:
        print(str(exc))
        return
    if not models:
        print("No local Ollama models found.")
        return

    print("Choose AI model:")
    for index, model in enumerate(models, start=1):
        current = " (current)" if model.name == cfg.model.model_name else ""
        print(f"[{index}] {model.name}{current}")
    print("Press Enter to keep the current model.")
    choice = input("> ").strip()
    if not choice:
        return
    try:
        selected = models[int(choice) - 1]
    except (ValueError, IndexError):
        print("Invalid model selection.")
        return
    cfg.model.model_name = selected.name
    if config_path:
        save_config(config_path, cfg)
    print(f"Model set to {cfg.model.model_name}")


def _set_model_by_name(cfg, config_path: str | None, name: str) -> int:
    try:
        models = list_models(cfg.model.ollama_host)
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    names = {model.name for model in models}
    if name not in names:
        print(f"Model not found in local Ollama list: {name}", file=sys.stderr)
        return 2
    cfg.model.model_name = name
    if config_path:
        save_config(config_path, cfg)
    print(f"model={cfg.model.model_name}")
    return 0


def _interactive_chat(cfg, config_path: str | None) -> int:
    _choose_model(cfg, config_path)
    _print_status(cfg, "CLI")
    print("Miniclaw terminal mode. Type 'exit' to quit.")
    print("Commands: /status, /model, /mode manual|autonomous, /control safe|full-control, /run <task>")
    while True:
        prompt = input("you> ").strip()
        if not prompt:
            continue
        if prompt.lower() in {"exit", "quit"}:
            return 0
        if prompt == "/status":
            _print_status(cfg, "CLI")
            continue
        if prompt == "/model":
            _choose_model(cfg, config_path)
            _print_status(cfg, "CLI")
            continue
        if prompt.startswith("/mode "):
            value = prompt.split(" ", 1)[1].strip()
            try:
                cfg.agent.mode = BehaviorMode(value)
            except ValueError:
                print("Unknown mode. Use manual or autonomous.")
                continue
            if config_path:
                save_config(config_path, cfg)
            _print_status(cfg, "CLI")
            continue
        if prompt.startswith("/control "):
            value = prompt.split(" ", 1)[1].strip()
            try:
                cfg.permissions.mode = ControlMode(value)
            except ValueError:
                print("Unknown control level. Use safe or full-control.")
                continue
            cfg.permissions.apply_mode_defaults()
            if config_path:
                save_config(config_path, cfg)
            _print_status(cfg, "CLI")
            continue
        if prompt.startswith("/run "):
            task = prompt.split(" ", 1)[1].strip()
            if cfg.agent.mode != BehaviorMode.AUTONOMOUS:
                print("Autonomous mode is off. Switch mode before running tasks.")
                continue
            try:
                result = run_autonomous_task(build_context(cfg), task)
            except RuntimeError as exc:
                print(str(exc))
                continue
            print(f"miniclaw> {result.summary}")
            print(f"log> {result.log_path}")
            continue
        resp = chat_once(cfg, prompt)
        print(f"miniclaw> {resp.text}")


def _add_common(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--config", default=None, help="Path to miniclaw YAML config")
    parser.add_argument("--control", choices=["safe", "full-control"], default=None, help="Override control level")
    parser.add_argument("--allow-external-paths", action="store_true", help="Allow access outside the project folder")


def main(argv: list[str] | None = None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    parser = argparse.ArgumentParser(prog="miniclaw")
    _add_common(parser)
    sub = parser.add_subparsers(dest="cmd", required=False)

    p_chat = sub.add_parser("chat", help="Single-turn chat")
    p_chat.add_argument("--prompt", default=None)
    p_chat.add_argument("--system", default=None)
    p_chat.add_argument("--model-name", default=None)

    p_task = sub.add_parser("task", help="Task tracking")
    task_sub = p_task.add_subparsers(dest="task_cmd", required=True)
    p_task_new = task_sub.add_parser("new", help="Create a task")
    p_task_new.add_argument("title")
    task_sub.add_parser("list", help="List tasks")
    p_task_done = task_sub.add_parser("done", help="Mark task done")
    p_task_done.add_argument("id")

    p_shell = sub.add_parser("shell", help="Shell tool (permission-gated)")
    shell_sub = p_shell.add_subparsers(dest="shell_cmd", required=True)
    p_shell_run = shell_sub.add_parser("run", help="Run a shell command")
    p_shell_run.add_argument("--cwd", default=None)
    p_shell_run.add_argument("command")

    p_fs = sub.add_parser("fs", help="File tool (permission-gated)")
    fs_sub = p_fs.add_subparsers(dest="fs_cmd", required=True)
    p_fs_read = fs_sub.add_parser("read", help="Read a text file")
    p_fs_read.add_argument("path")
    p_fs_write = fs_sub.add_parser("write", help="Write a text file")
    p_fs_write.add_argument("path")
    p_fs_write.add_argument("--content", default=None, help="Inline content; if omitted, reads stdin")

    p_mode = sub.add_parser("mode", help="Show or change behavior mode")
    mode_sub = p_mode.add_subparsers(dest="mode_cmd", required=True)
    mode_sub.add_parser("show", help="Show active mode")
    p_mode_set = mode_sub.add_parser("set", help="Set behavior mode")
    p_mode_set.add_argument("value", choices=["manual", "autonomous"])

    p_control = sub.add_parser("control", help="Show or change control level")
    control_sub = p_control.add_subparsers(dest="control_cmd", required=True)
    control_sub.add_parser("show", help="Show control level")
    p_control_set = control_sub.add_parser("set", help="Set control level")
    p_control_set.add_argument("value", choices=["safe", "full-control"])

    p_agent = sub.add_parser("agent", help="Autonomous task runner")
    agent_sub = p_agent.add_subparsers(dest="agent_cmd", required=True)
    p_agent_run = agent_sub.add_parser("run", help="Run a bounded autonomous task")
    p_agent_run.add_argument("--task", required=True)

    p_models = sub.add_parser("models", help="List or select local Ollama models")
    models_sub = p_models.add_subparsers(dest="models_cmd", required=True)
    models_sub.add_parser("list", help="List installed local models")
    p_models_set = models_sub.add_parser("set", help="Set active model")
    p_models_set.add_argument("name", nargs="?")

    p_serve = sub.add_parser("serve", help="Run the Web UI")
    p_serve.add_argument("--host", default="127.0.0.1")
    p_serve.add_argument("--port", type=int, default=8000)

    args = parser.parse_args(argv)
    cfg = load_config(args.config)

    if args.control:
        cfg.permissions.mode = ControlMode(args.control)
    if args.allow_external_paths:
        cfg.permissions.allow_external_paths = True
    cfg.permissions.apply_mode_defaults()

    ctx = build_context(cfg)

    if args.cmd is None:
        interface = _choose_interface()
        if interface == "web":
            args.cmd = "serve"
            args.host = "127.0.0.1"
            args.port = 8000
        else:
            return _interactive_chat(cfg, args.config)

    if args.cmd == "chat":
        if not args.prompt:
            return _interactive_chat(cfg, args.config)
        resp = chat_once(
            cfg,
            args.prompt,
            system=args.system,
            model_name=args.model_name,
        )
        print(resp.text)
        return 0

    if args.cmd == "task":
        if args.task_cmd == "new":
            t = ctx.tasks.create(args.title)
            print(f"Created {t.id}: {t.title}")
            return 0
        if args.task_cmd == "list":
            tasks = ctx.tasks.list()
            if not tasks:
                print("(no tasks)")
                return 0
            for t in tasks:
                print(f"{t.id}\t{t.status}\t{t.title}")
            return 0
        if args.task_cmd == "done":
            t = ctx.tasks.update(args.id, {"status": "done"})
            if not t:
                print("Task not found", file=sys.stderr)
                return 2
            print(f"Done {t.id}: {t.title}")
            return 0

    if args.cmd == "shell":
        if args.shell_cmd == "run":
            try:
                r = ctx.shell.run(args.command, cwd=args.cwd)
            except PermissionError as exc:
                print(str(exc), file=sys.stderr)
                return 2
            sys.stdout.write(r.output)
            return 0 if r.ok else 2

    if args.cmd == "fs":
        if args.fs_cmd == "read":
            try:
                sys.stdout.write(ctx.files.read_text(args.path))
            except PermissionError as exc:
                print(str(exc), file=sys.stderr)
                return 2
            return 0
        if args.fs_cmd == "write":
            content = args.content
            if content is None:
                content = sys.stdin.read()
            try:
                ctx.files.write_text(args.path, content)
            except PermissionError as exc:
                print(str(exc), file=sys.stderr)
                return 2
            return 0

    if args.cmd == "mode":
        if args.mode_cmd == "show":
            print(f"mode={cfg.agent.mode.value}")
            return 0
        if args.mode_cmd == "set":
            cfg.agent.mode = BehaviorMode(args.value)
            if args.config:
                save_config(args.config, cfg)
            print(f"mode={cfg.agent.mode.value}")
            return 0

    if args.cmd == "control":
        if args.control_cmd == "show":
            print(f"control={cfg.permissions.mode.value}")
            print(f"project_root={resolve_project_root(cfg)}")
            print(f"allow_external_paths={cfg.permissions.allow_external_paths}")
            return 0
        if args.control_cmd == "set":
            cfg.permissions.mode = ControlMode(args.value)
            cfg.permissions.apply_mode_defaults()
            if args.config:
                save_config(args.config, cfg)
            print(f"control={cfg.permissions.mode.value}")
            return 0

    if args.cmd == "agent":
        if args.agent_cmd == "run":
            try:
                result = run_autonomous_task(ctx, args.task)
            except RuntimeError as exc:
                print(str(exc), file=sys.stderr)
                return 2
            print(result.summary)
            print(f"log={result.log_path}")
            return 0

    if args.cmd == "models":
        if args.models_cmd == "list":
            try:
                models = list_models(cfg.model.ollama_host)
            except RuntimeError as exc:
                print(str(exc), file=sys.stderr)
                return 2
            if not models:
                print("(no Ollama models found)")
                return 0
            for model in models:
                current = " *" if model.name == cfg.model.model_name else ""
                print(f"{model.name}{current}")
            return 0
        if args.models_cmd == "set":
            if args.name:
                return _set_model_by_name(cfg, args.config, args.name)
            _choose_model(cfg, args.config)
            return 0

    if args.cmd == "serve":
        from uvicorn import run

        from .web import create_app

        app = create_app(cfg, config_path=args.config)
        run(app, host=args.host, port=args.port)
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
