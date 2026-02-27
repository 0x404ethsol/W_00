#!/usr/bin/env bash
set -euo pipefail

HOST="${HOST:-187.77.26.129}"
USER_NAME="${USER_NAME:-root}"
TARGET_IMAGE="${TARGET_IMAGE:-ghcr.io/hostinger/hvps-openclaw:latest}"
CONTAINER_MAIN="${CONTAINER_MAIN:-openclaw-jhfj-openclaw-1}"
CONTAINER_CANARY="${CONTAINER_CANARY:-openclaw-ny6z-openclaw-1}"
SOAK_SECONDS="${SOAK_SECONDS:-10}"

SSH_TARGET="${USER_NAME}@${HOST}"

echo "[1/6] Preflight + pull Hostinger latest image ${TARGET_IMAGE}..."
ssh "${SSH_TARGET}" "set -euo pipefail; \
  docker inspect '${CONTAINER_MAIN}' >/dev/null; \
  docker inspect '${CONTAINER_CANARY}' >/dev/null; \
  for c in '${CONTAINER_MAIN}' '${CONTAINER_CANARY}'; do \
    img=\$(docker inspect -f '{{.Config.Image}}' \"\$c\"); \
    case \"\$img\" in \
      ghcr.io/hostinger/hvps-openclaw:*|openclaw-*backup-*:latest) ;; \
      *) echo unsupported_current_image=\"\$img\" for=\"\$c\"; exit 2;; \
    esac; \
  done; \
  docker pull '${TARGET_IMAGE}' >/dev/null; \
  echo pulled='${TARGET_IMAGE}'"

echo "[2/6] Rollback snapshots (images + workspace copies)..."
ssh "${SSH_TARGET}" "
set -euo pipefail
TS=\$(date +%Y%m%d-%H%M%S)
mkdir -p /root/woo-rollbacks/\$TS
for c in '${CONTAINER_MAIN}' '${CONTAINER_CANARY}'; do
  tag=\$(printf '%s' \"\${c}-backup-\$TS\" | tr '[:upper:]' '[:lower:]' | tr -c 'a-z0-9_.:-' '-')
  docker commit \"\$c\" \"\$tag\" >/dev/null
  docker cp \"\$c\":/data/.openclaw/workspace /root/woo-rollbacks/\$TS/workspace-\$c || true
  docker cp \"\$c\":/data/.openclaw/workspace-sentinel /root/woo-rollbacks/\$TS/sentinel-\$c || true
done
echo rollback_ts=\$TS
"

ssh "${SSH_TARGET}" \
  CONTAINER_MAIN="${CONTAINER_MAIN}" \
  CONTAINER_CANARY="${CONTAINER_CANARY}" \
  TARGET_IMAGE="${TARGET_IMAGE}" \
  SOAK_SECONDS="${SOAK_SECONDS}" \
  'bash -s' <<'REMOTE'
set -euo pipefail

compose_upgrade() {
  local container="$1"
  local project service workdir files_csv override

  project="$(docker inspect -f '{{ index .Config.Labels "com.docker.compose.project" }}' "$container")"
  service="$(docker inspect -f '{{ index .Config.Labels "com.docker.compose.service" }}' "$container")"
  workdir="$(docker inspect -f '{{ index .Config.Labels "com.docker.compose.project.working_dir" }}' "$container")"
  files_csv="$(docker inspect -f '{{ index .Config.Labels "com.docker.compose.project.config_files" }}' "$container")"

  IFS=',' read -r -a compose_files <<<"$files_csv"
  override="/tmp/woo-openclaw-upgrade/${container}-override.yml"
  mkdir -p /tmp/woo-openclaw-upgrade

  cat > "$override" <<OVR
services:
  ${service}:
    image: ${TARGET_IMAGE}
OVR

  cmd=(docker compose -p "$project" --project-directory "$workdir")
  for f in "${compose_files[@]}"; do cmd+=(-f "$f"); done
  cmd+=(-f "$override")

  "${cmd[@]}" pull "$service"
  "${cmd[@]}" up -d --no-deps "$service"
}

container_version() {
  local container="$1"
  docker exec "$container" sh -lc 'openclaw --version 2>/dev/null || echo unknown'
}

echo "[3/6] Upgrade canary: ${CONTAINER_CANARY}"
compose_upgrade "$CONTAINER_CANARY"
sleep 4
canary_ver="$(container_version "$CONTAINER_CANARY")"
echo "canary_version=${canary_ver}"

echo "[4/6] Canary soak (${SOAK_SECONDS}s)"
sleep "$SOAK_SECONDS"

echo "[5/6] Promote main: ${CONTAINER_MAIN}"
compose_upgrade "$CONTAINER_MAIN"
sleep 4
main_ver="$(container_version "$CONTAINER_MAIN")"
echo "main_version=${main_ver}"

echo "[6/6] Final status"
docker ps --format "{{.Names}} | {{.Image}} | {{.Status}}" | grep -E "${CONTAINER_MAIN}|${CONTAINER_CANARY}"
REMOTE

echo "Hostinger latest upgrade workflow complete."
