#!/usr/bin/env bash
set -euo pipefail

echo "This script prepares a local miniclaw install in a venv."
echo "It does NOT run automatically; you must execute it manually."
echo "Ollama is a separate prerequisite and is not installed by this script."
echo

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

python3 -m venv .venv
source .venv/bin/activate

pip install -U pip
pip install -e .

echo
echo "Installed. Try:"
echo "  source .venv/bin/activate"
echo "  cp config/miniclaw.example.yaml config/miniclaw.yaml"
echo "  miniclaw --config config/miniclaw.yaml"
