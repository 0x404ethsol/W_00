#!/usr/bin/env bash
set -euo pipefail

CONTAINER="${CONTAINER:-openclaw-clone}"
SCRIPT_PATH="${SCRIPT_PATH:-/home/node/.openclaw/workspace-sentinel/hive-runtime/tools/skill_mastery_tick.py}"
BASE_PATH="${BASE_PATH:-/home/node/.openclaw/workspace-sentinel}"
WORKSPACE_PATH="${WORKSPACE_PATH:-/home/node/.openclaw/workspace}"
VAULT_ROOT="${VAULT_ROOT:-/home/node/vault}"
LOG_PATH="${LOG_PATH:-/Users/0x404/Documents/Woo/output/logs/skill-mastery-clone.log}"

mkdir -p "$(dirname "$LOG_PATH")"

docker exec "$CONTAINER" sh -lc "
  python3 '$SCRIPT_PATH' \
    --general beru \
    --base-path '$BASE_PATH' \
    --workspace-path '$WORKSPACE_PATH' \
    --vault-root '$VAULT_ROOT' \
    --timeout-seconds 120 \
    --skills-per-day 3
" >>"$LOG_PATH" 2>&1
