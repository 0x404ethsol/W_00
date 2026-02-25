#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="${ROOT_DIR:-/Users/0x404/Documents/Woo}"
MODELS_DIR="$ROOT_DIR/runtime/ensemble/modelfiles"

if ! command -v ollama >/dev/null 2>&1; then
  echo "ollama is required"
  exit 1
fi

ollama pull qwen3:8b
ollama create qwen3-planner -f "$MODELS_DIR/planner.Modelfile"
ollama create qwen3-critic -f "$MODELS_DIR/critic.Modelfile"
ollama create qwen3-synthesizer -f "$MODELS_DIR/synthesizer.Modelfile"

echo "Created models: qwen3-planner, qwen3-critic, qwen3-synthesizer"
ollama list | rg 'qwen3-(planner|critic|synthesizer)' || true
