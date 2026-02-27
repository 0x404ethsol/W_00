#!/usr/bin/env bash
set -euo pipefail

CONTAINER="${CONTAINER:-openclaw-ny6z-openclaw-1}"
BASE_PATH="${BASE_PATH:-/data/.openclaw/workspace-sentinel}"
WORKSPACE_PATH="${WORKSPACE_PATH:-/data/.openclaw/workspace}"
VAULT_ROOT="${VAULT_ROOT:-/data/vault}"
SCRIPT_PATH="${SCRIPT_PATH:-/data/.openclaw/workspace-sentinel/hive-runtime/tools/skill_mastery_tick.py}"
LOG_PATH="${LOG_PATH:-/data/.openclaw/workspace-sentinel/logs/skill-mastery-greed.log}"

mkdir -p "$(dirname "$LOG_PATH")"

docker exec "$CONTAINER" sh -lc "
  PYTHONPATH=/data/.openclaw/workspace-sentinel/hive-runtime/src \
  python3 '$SCRIPT_PATH' \
    --general greed \
    --base-path '$BASE_PATH' \
    --workspace-path '$WORKSPACE_PATH' \
    --vault-root '$VAULT_ROOT' \
    --timeout-seconds 120 \
    --skills-per-day 3
" >>"$LOG_PATH" 2>&1
