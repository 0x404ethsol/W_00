#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="/Users/0x404/Documents/Woo/browser/woo-ai-bridge"
SECRETS_DIR="$ROOT_DIR/.secrets"
OUT_FILE="$SECRETS_DIR/trial-tokens.json"

mkdir -p "$SECRETS_DIR"

read -r -s -p "Prompt API trial token: " PROMPT_TOKEN
printf "\n"
read -r -s -p "Writer API trial token: " WRITER_TOKEN
printf "\n"
read -r -s -p "Rewriter API trial token: " REWRITER_TOKEN
printf "\n"
read -r -s -p "Proofreader API trial token: " PROOFREADER_TOKEN
printf "\n"
read -r -s -p "WebNN trial token: " WEBNN_TOKEN
printf "\n"
read -r -s -p "WebApp Installation token (optional): " WEBAPP_INSTALL_TOKEN
printf "\n"

cat > "$OUT_FILE" <<JSON
{
  "trial_tokens": [
    "$PROMPT_TOKEN",
    "$WRITER_TOKEN",
    "$REWRITER_TOKEN",
    "$PROOFREADER_TOKEN",
    "$WEBNN_TOKEN",
    "$WEBAPP_INSTALL_TOKEN"
  ]
}
JSON

python3 - <<'PY' "$OUT_FILE"
import json
import sys
from pathlib import Path
p = Path(sys.argv[1])
data = json.loads(p.read_text(encoding="utf-8"))
clean = [t for t in data.get("trial_tokens", []) if isinstance(t, str) and t.strip()]
p.write_text(json.dumps({"trial_tokens": clean}, indent=2) + "\n", encoding="utf-8")
PY

chmod 600 "$OUT_FILE"

echo "Saved tokens to $OUT_FILE (chmod 600)."
echo "Build with: CHROME_TRIAL_TOKENS_FILE=./.secrets/trial-tokens.json node ./build-manifest.mjs"
