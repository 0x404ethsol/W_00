#!/usr/bin/env bash
set -euo pipefail

TARGET_FILE="${1:-/data/.openclaw/secrets/google_tier1_api_key}"
TARGET_DIR="$(dirname "$TARGET_FILE")"

mkdir -p "$TARGET_DIR"

read -r -s -p "Google Tier 1 API key: " GOOGLE_TIER1_KEY
printf "\n"

printf "%s\n" "$GOOGLE_TIER1_KEY" > "$TARGET_FILE"
chmod 600 "$TARGET_FILE"

echo "Saved key to $TARGET_FILE (chmod 600)."
