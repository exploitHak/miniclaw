# Troubleshooting

## Ollama is not reachable

Symptoms:

- Web UI shows it cannot reach Ollama
- `miniclaw models list` fails
- chat requests fail immediately

Checks:

```bash
ollama --version
ollama list
curl http://127.0.0.1:11434/api/tags
```

Fixes:

- Start Ollama on the Linux machine
- Confirm `ollama_host` in `config/miniclaw.yaml`
- Make sure your firewall is not blocking local access

## No models appear in Miniclaw

Checks:

```bash
ollama list
```

Fixes:

```bash
ollama pull qwen2.5:3b-instruct-q4_K_M
```

Use the exact model name shown by `ollama list`.

## Miniclaw starts but chat fails

Likely causes:

- selected model is not installed
- Ollama is down
- Python dependencies are missing

Checks:

```bash
source .venv/bin/activate
pip install -e .
miniclaw --config config/miniclaw.yaml models list
```

## Web UI does not load

Checks:

```bash
source .venv/bin/activate
miniclaw --config config/miniclaw.yaml serve --host 127.0.0.1 --port 8000
```

Then open:

```text
http://127.0.0.1:8000
```

If port `8000` is busy, try another one:

```bash
miniclaw --config config/miniclaw.yaml serve --host 127.0.0.1 --port 8010
```

## Autonomous mode does not complete tasks

Notes:

- this is more likely with smaller models
- autonomous mode depends on the model producing valid JSON steps
- manual mode should be your first test path

Fixes:

- reduce task complexity
- use a stronger small instruct model
- increase `agent.max_steps` carefully

## File or shell actions are blocked

Expected causes:

- mode is `manual`
- control level is `safe`
- project-folder boundary blocked the target path

Checks:

```bash
miniclaw --config config/miniclaw.yaml mode show
miniclaw --config config/miniclaw.yaml control show
```

If you really need wider access, allow it explicitly:

```bash
miniclaw --config config/miniclaw.yaml --allow-external-paths fs read /etc/os-release
```
