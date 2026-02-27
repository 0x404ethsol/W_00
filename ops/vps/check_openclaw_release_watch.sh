#!/usr/bin/env bash
set -euo pipefail

OUT="${OUT:-/data/.openclaw/workspace-sentinel/logs/openclaw-release-watch.ndjson}"
mkdir -p "$(dirname "$OUT")"

latest_json=$(curl -fsSL https://api.github.com/repos/openclaw/openclaw/releases/latest)
latest_tag=$(printf '%s' "$latest_json" | python3 -c 'import json,sys; d=json.load(sys.stdin); print(d.get("tag_name",""))')
latest_published=$(printf '%s' "$latest_json" | python3 -c 'import json,sys; d=json.load(sys.stdin); print(d.get("published_at",""))')

vps_image=$(docker inspect -f '{{.Config.Image}}' openclaw-jhfj-openclaw-1 2>/dev/null || echo "unknown")
vps_version=$(docker exec openclaw-jhfj-openclaw-1 sh -lc 'openclaw --version 2>/dev/null || echo unknown' 2>/dev/null || echo unknown)

python3 - <<PY >>"$OUT"
import json, time
print(json.dumps({
  "ts_unix": time.time(),
  "latest_official_tag": "${latest_tag}",
  "latest_official_published": "${latest_published}",
  "vps_runtime_image": "${vps_image}",
  "vps_runtime_version": "${vps_version}",
  "upgrade_channel": "hostinger_latest_only",
  "compatibility_gate_required": True,
}, separators=(",", ":")))
PY
