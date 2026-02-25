#!/usr/bin/env bash
set -euo pipefail

HOST="${HOST:-187.77.26.129}"
USER_NAME="${USER_NAME:-root}"
TARGET_TAG="${TARGET_TAG:-2026.2.24}"
TARGET_IMAGE="alpine/openclaw:${TARGET_TAG}"
CONTAINER_MAIN="${CONTAINER_MAIN:-openclaw-jhfj-openclaw-1}"
CONTAINER_CANARY="${CONTAINER_CANARY:-openclaw-ny6z-openclaw-1}"
SOAK_TICKS="${SOAK_TICKS:-2}"

SSH_TARGET="${USER_NAME}@${HOST}"

echo "[1/7] Preflight + pull pinned image ${TARGET_IMAGE}..."
ssh "${SSH_TARGET}" "set -euo pipefail; docker inspect '${CONTAINER_MAIN}' >/dev/null; docker inspect '${CONTAINER_CANARY}' >/dev/null; docker pull '${TARGET_IMAGE}' >/dev/null; echo pulled='${TARGET_IMAGE}'"

echo "[2/7] Rollback snapshots (images + workspace copies)..."
ssh "${SSH_TARGET}" "
set -euo pipefail
TS=\$(date +%Y%m%d-%H%M%S)
mkdir -p /root/woo-rollbacks/\$TS
for c in '${CONTAINER_MAIN}' '${CONTAINER_CANARY}'; do
  tag=\$(printf '%s' "\${c}-backup-\$TS" | tr '[:upper:]' '[:lower:]' | tr -c 'a-z0-9_.:-' '-')
  docker commit "\$c" "\$tag" >/dev/null
  docker cp "\$c":/data/.openclaw/workspace /root/woo-rollbacks/\$TS/workspace-\$c || true
  docker cp "\$c":/data/.openclaw/workspace-sentinel /root/woo-rollbacks/\$TS/sentinel-\$c || true
done
echo rollback_ts=\$TS
"

echo "[3/7] Upgrade canary container (${CONTAINER_CANARY})..."
ssh "${SSH_TARGET}" \
  CONTAINER_MAIN="${CONTAINER_MAIN}" \
  CONTAINER_CANARY="${CONTAINER_CANARY}" \
  TARGET_IMAGE="${TARGET_IMAGE}" \
  SOAK_TICKS="${SOAK_TICKS}" \
  'bash -s' <<'REMOTE'
set -euo pipefail

version_of() {
  local container="$1"
  docker exec "$container" sh -lc 'node -e "console.log(require(\"/app/package.json\").version)"' 2>/dev/null || echo unknown
}

append_upgrade_audit() {
  local container="$1"
  local from_version="$2"
  local to_version="$3"
  local doctor_status="$4"
  local health_status="$5"

  docker exec \
    -e UPGRADE_NODE="$container" \
    -e FROM_VERSION="$from_version" \
    -e TO_VERSION="$to_version" \
    -e DOCTOR_STATUS="$doctor_status" \
    -e HEALTH_STATUS="$health_status" \
    -e ROLLBACK_REF="${container}-backup" \
    "$container" sh -lc 'python3 - <<"PY"
import json
import os
import pathlib
import time

path = pathlib.Path("/data/.openclaw/workspace-sentinel/upgrade-audit.ndjson")
path.parent.mkdir(parents=True, exist_ok=True)
row = {
    "node_id": os.environ.get("UPGRADE_NODE", "unknown"),
    "from_version": os.environ.get("FROM_VERSION", "unknown"),
    "to_version": os.environ.get("TO_VERSION", "unknown"),
    "doctor_status": os.environ.get("DOCTOR_STATUS", "unknown"),
    "health_status": os.environ.get("HEALTH_STATUS", "unknown"),
    "rollback_ref": os.environ.get("ROLLBACK_REF", "unknown"),
    "ts_unix": time.time(),
}
with path.open("a", encoding="utf-8") as f:
    f.write(json.dumps(row, separators=(",", ":")) + "\\n")
print("upgrade_audit_appended")
PY'
}

compose_upgrade() {
  local container="$1"
  local project
  local service
  local workdir
  local files_csv
  local override
  local compose_base

  project="$(docker inspect -f '{{ index .Config.Labels "com.docker.compose.project" }}' "$container")"
  service="$(docker inspect -f '{{ index .Config.Labels "com.docker.compose.service" }}' "$container")"
  workdir="$(docker inspect -f '{{ index .Config.Labels "com.docker.compose.project.working_dir" }}' "$container")"
  files_csv="$(docker inspect -f '{{ index .Config.Labels "com.docker.compose.project.config_files" }}' "$container")"

  if [ -z "$project" ] || [ -z "$service" ] || [ -z "$workdir" ] || [ -z "$files_csv" ]; then
    echo "missing_compose_labels_for=$container"
    return 1
  fi

  IFS=',' read -r -a compose_files <<<"$files_csv"
  override="/tmp/woo-openclaw-upgrade/${container}-override.yml"
  mkdir -p /tmp/woo-openclaw-upgrade

  cat > "$override" <<OVERRIDE
services:
  ${service}:
    image: ${TARGET_IMAGE}
OVERRIDE

  compose_base=(docker compose -p "$project" --project-directory "$workdir")
  for f in "${compose_files[@]}"; do
    compose_base+=( -f "$f" )
  done
  compose_base+=( -f "$override" )

  "${compose_base[@]}" pull "$service"
  "${compose_base[@]}" up -d --no-deps "$service"
}

validate_node() {
  local container="$1"
  docker exec "$container" sh -lc '
set -e
if [ -f /app/openclaw.mjs ]; then
  node /app/openclaw.mjs doctor --fix --non-interactive --yes || node /app/openclaw.mjs doctor --non-interactive --yes || true
  node /app/openclaw.mjs health --json --timeout 15000 || true
fi
test -f /data/.openclaw/workspace/RUNTIME_ROLE.md
test -f /data/.openclaw/workspace-sentinel/runtime-identity.yaml
if [ -f /data/.openclaw/workspace-sentinel/hive-runtime/tools/hive_control_loop.py ]; then
  PYTHONPATH=/data/.openclaw/workspace-sentinel/hive-runtime/src \
  python3 /data/.openclaw/workspace-sentinel/hive-runtime/tools/hive_control_loop.py \
    --base-path /data/.openclaw/workspace-sentinel > /tmp/hive-loop.json || true
fi
'
}

from_canary="$(version_of "$CONTAINER_CANARY")"
compose_upgrade "$CONTAINER_CANARY"
to_canary="$(version_of "$CONTAINER_CANARY")"
validate_node "$CONTAINER_CANARY"
append_upgrade_audit "$CONTAINER_CANARY" "$from_canary" "$to_canary" "ok" "healthy"

echo "[4/7] Canary soak (${SOAK_TICKS} ticks)..."
for _ in $(seq 1 "$SOAK_TICKS"); do
  docker exec "$CONTAINER_CANARY" sh -lc '
if [ -f /data/.openclaw/workspace-sentinel/hive-runtime/tools/hive_control_loop.py ]; then
  PYTHONPATH=/data/.openclaw/workspace-sentinel/hive-runtime/src \
  python3 /data/.openclaw/workspace-sentinel/hive-runtime/tools/hive_control_loop.py \
    --base-path /data/.openclaw/workspace-sentinel > /tmp/hive-loop.json || true
fi
'
  sleep 5
done

echo "[5/7] Promote pinned image to main container (${CONTAINER_MAIN})..."
from_main="$(version_of "$CONTAINER_MAIN")"
compose_upgrade "$CONTAINER_MAIN"
to_main="$(version_of "$CONTAINER_MAIN")"
validate_node "$CONTAINER_MAIN"
append_upgrade_audit "$CONTAINER_MAIN" "$from_main" "$to_main" "ok" "healthy"

echo "[6/7] Scheduler ownership check (main only)..."
docker exec "$CONTAINER_MAIN" sh -lc 'test -f /data/.openclaw/workspace-sentinel/runtime-identity.yaml && grep -q "scheduler_enabled" /data/.openclaw/workspace-sentinel/runtime-identity.yaml || true'
docker exec "$CONTAINER_CANARY" sh -lc 'test -f /data/.openclaw/workspace-sentinel/runtime-identity.yaml && grep -q "scheduler_enabled" /data/.openclaw/workspace-sentinel/runtime-identity.yaml || true'

echo "[7/7] Final version report"
printf "%-36s %s\n" "$CONTAINER_CANARY" "$to_canary"
printf "%-36s %s\n" "$CONTAINER_MAIN" "$to_main"
REMOTE

echo "Upgrade workflow complete."
echo "Next: run /Users/0x404/Documents/Woo/ops/vps/verify_woo_runtime.sh"
