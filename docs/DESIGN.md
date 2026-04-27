# Design notes

## Target hardware

- 8GB RAM machines
- Intel i5 / i7-class CPUs (no GPU required)

## Model sizing

`miniclaw` uses Ollama only. GGUF handling stays inside Ollama.

- Prefer 2B-4B instruct models
- Prefer quantized variants around `q4`
- Keep context modest, usually 2048 on 8 GB systems

## Backends

`miniclaw` currently includes:

- `ollama`

## System access

The codebase includes OS-facing tools with two controls:

- behavior mode: `manual` or `autonomous`
- control level: `safe` or `full-control`
- filesystem boundary: project-only or explicitly widened

## Interface split

- CLI is the default path and can run interactive chat plus tools
- Web UI is a lightweight FastAPI layer over the same runtime config

## Autonomous loop

The autonomous runner is bounded, explicit, and log-first:

- it only runs when `agent.mode` is `autonomous`
- it asks the model for one JSON action at a time
- it executes only through the existing shell and file tools
- it stops on blocked actions or when the step limit is reached
- it writes a JSONL log for each run
