# Miniclaw

`miniclaw` is a Linux-first local agent scaffold for low-spec systems such as 8 GB RAM machines with i5/i7-class CPUs.

This version is built around:

- Ollama as the only model backend
- Small 2B-4B local models
- Two interfaces: terminal CLI and lightweight Web UI
- Two behavior modes: `manual` and `autonomous`
- Two control levels: `safe` and `full-control`
- Project-folder containment by default

## Default behavior

`miniclaw` starts as:

- Mode: `manual`
- Control level: `safe`

That means it behaves like a controlled assistant by default. It does not run autonomous loops unless you explicitly enable autonomous mode.

## Recommended models

Good low-RAM Ollama starting points:

- `qwen2.5:3b-instruct-q4_K_M`
- `phi3.5:3.8b-mini-instruct-q4_K_M`
- `gemma2:2b-instruct-q4_K_M`

## Startup

Running `miniclaw` with no subcommand asks:

```text
Choose interface: [1] Terminal (CLI) or [2] Web UI
```

- `1` starts the CLI
- `2` starts the Web UI on `127.0.0.1:8000`
- any other input falls back to CLI

Both interfaces show:

- interface
- mode
- control level

## Quick start

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
cp config/miniclaw.example.yaml config/miniclaw.yaml
miniclaw --config config/miniclaw.yaml
```

## GitHub clone flow

```bash
git clone https://github.com/YOURNAME/miniclaw.git
cd miniclaw
chmod +x scripts/install_linux.sh scripts/smoke_test.sh scripts/miniclaw
./scripts/smoke_test.sh
```

Helpful files:

- `requirements.txt`
- `TROUBLESHOOTING.md`
- `scripts/smoke_test.sh`

## Ollama setup

`miniclaw` expects Ollama to already be installed on the Linux machine where you run it.
It does not install Ollama for you.
It does not need an Ollama API key for local-only use.

Example:

```bash
ollama pull qwen2.5:3b-instruct-q4_K_M
miniclaw --config config/miniclaw.yaml chat --prompt "Say hello"
```

## Behavior modes

Manual mode:

- default
- does not run autonomous task loops
- responds to direct commands only
- can suggest actions, but task execution must be invoked explicitly

Autonomous mode:

- must be enabled manually
- allows bounded step-by-step task execution
- logs every planner step and action result
- still obeys control level and folder boundaries

CLI commands:

```bash
miniclaw --config config/miniclaw.yaml mode show
miniclaw --config config/miniclaw.yaml mode set manual
miniclaw --config config/miniclaw.yaml mode set autonomous
```

## Control levels

Safe:

- default
- confirms system-changing actions before they run

Full control:

- must be enabled manually
- removes confirmations

CLI commands:

```bash
miniclaw --config config/miniclaw.yaml control show
miniclaw --config config/miniclaw.yaml control set safe
miniclaw --config config/miniclaw.yaml control set full-control
```

## Project-folder boundary

By default, file reads, file writes, and shell working directories are limited to the project root.

To allow outside paths explicitly:

```bash
miniclaw --config config/miniclaw.yaml --allow-external-paths fs read /etc/os-release
```

## CLI usage

Interactive CLI:

```bash
miniclaw --config config/miniclaw.yaml
```

At CLI startup, Miniclaw scans local Ollama models and lets you pick which installed model to use.

Interactive CLI commands:

```text
/status
/model
/mode manual
/mode autonomous
/control safe
/control full-control
/run update the README with a short project summary
```

Model commands:

```bash
miniclaw --config config/miniclaw.yaml models list
miniclaw --config config/miniclaw.yaml models set
miniclaw --config config/miniclaw.yaml models set qwen2.5:3b-instruct-q4_K_M
```

Single commands:

```bash
miniclaw --config config/miniclaw.yaml chat --prompt "Summarize this folder"
miniclaw --config config/miniclaw.yaml shell run "ls -la"
miniclaw --config config/miniclaw.yaml fs read README.md
echo "hello" | miniclaw --config config/miniclaw.yaml fs write notes.txt
```

Autonomous task run:

```bash
miniclaw --config config/miniclaw.yaml mode set autonomous
miniclaw --config config/miniclaw.yaml agent run --task "Inspect the project and write a short summary into notes.txt"
```

Logs are written under the Miniclaw storage directory in `logs/`.

## Web UI

Start it directly:

```bash
miniclaw --config config/miniclaw.yaml serve --host 127.0.0.1 --port 8000
```

From the page you can:

- view interface, mode, and control level
- view and change the active Ollama model
- switch behavior mode
- switch control level
- allow or deny external paths
- send chat prompts
- run an autonomous task when autonomous mode is enabled

## Layout

- `miniclaw_app/` - Python package
- `config/` - example config
- `docs/` - design and safety notes
- `scripts/` - helper scripts you run manually
