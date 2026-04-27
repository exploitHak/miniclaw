#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

echo "[1/6] Checking Python..."
python3 --version

echo "[2/6] Checking Ollama..."
ollama --version

echo "[3/6] Listing local Ollama models..."
ollama list

echo "[4/6] Creating virtual environment if needed..."
if [[ ! -d ".venv" ]]; then
  python3 -m venv .venv
fi
source .venv/bin/activate

echo "[5/6] Installing Miniclaw..."
pip install -U pip
pip install -e .

echo "[6/6] Running Miniclaw checks..."
if [[ ! -f "config/miniclaw.yaml" ]]; then
  cp config/miniclaw.example.yaml config/miniclaw.yaml
fi
miniclaw --config config/miniclaw.yaml models list
miniclaw --config config/miniclaw.yaml mode show
miniclaw --config config/miniclaw.yaml control show

echo
echo "Smoke test finished."
echo "Next:"
echo "  miniclaw --config config/miniclaw.yaml"
