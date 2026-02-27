#!/usr/bin/env bash
set -euo pipefail

TARGET_FILE="${1:-/data/.openclaw/secrets/brave_api_key}"
TARGET_DIR="$(dirname "$TARGET_FILE")"

mkdir -p "$TARGET_DIR"

read -r -s -p "Brave API key: " BRAVE_API_KEY
printf "\n"

printf "%s\n" "$BRAVE_API_KEY" > "$TARGET_FILE"
chmod 600 "$TARGET_FILE"

# Best-effort owner fix for OpenClaw runtime user.
chown node:node "$TARGET_FILE" 2>/dev/null || true

echo "Saved key to $TARGET_FILE (chmod 600)."
