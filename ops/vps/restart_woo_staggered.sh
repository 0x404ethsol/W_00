#!/usr/bin/env bash
set -euo pipefail

HOST="${HOST:-187.77.26.129}"
USER_NAME="${USER_NAME:-root}"
CONTAINER_MAIN="${CONTAINER_MAIN:-openclaw-jhfj-openclaw-1}"
CONTAINER_GENERAL="${CONTAINER_GENERAL:-openclaw-ny6z-openclaw-1}"
HEALTH_RETRIES="${HEALTH_RETRIES:-30}"
SLEEP_SECONDS="${SLEEP_SECONDS:-12}"

SSH_TARGET="${USER_NAME}@${HOST}"

ssh "${SSH_TARGET}" \
  CONTAINER_MAIN="${CONTAINER_MAIN}" \
  CONTAINER_GENERAL="${CONTAINER_GENERAL}" \
  HEALTH_RETRIES="${HEALTH_RETRIES}" \
  SLEEP_SECONDS="${SLEEP_SECONDS}" \
  'bash -s' <<'REMOTE'
set -euo pipefail

wait_healthy() {
  local container="$1"
  local retries="$2"
  local running health

  running="false"
  health="none"
  for _ in $(seq 1 "$retries"); do
    running="$(docker inspect -f '{{.State.Running}}' "$container" 2>/dev/null || echo false)"
    health="$(docker inspect -f '{{if .State.Health}}{{.State.Health.Status}}{{else}}none{{end}}' "$container" 2>/dev/null || echo none)"
    if [ "$running" = "true" ] && { [ "$health" = "healthy" ] || [ "$health" = "none" ]; }; then
      echo "healthy=$container health=$health"
      return 0
    fi
    sleep 2
  done

  echo "failed=$container running=$running health=$health"
  return 1
}

for c in "$CONTAINER_MAIN" "$CONTAINER_GENERAL"; do
  echo "restarting=$c"
  docker restart "$c" >/dev/null
  wait_healthy "$c" "$HEALTH_RETRIES"
  sleep "$SLEEP_SECONDS"
done

echo "staggered_restart_ok"
REMOTE
