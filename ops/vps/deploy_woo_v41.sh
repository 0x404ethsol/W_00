#!/usr/bin/env bash
set -euo pipefail

HOST="${HOST:-187.77.26.129}"
USER_NAME="${USER_NAME:-root}"
CONTAINER_MAIN="${CONTAINER_MAIN:-openclaw-jhfj-openclaw-1}"
CONTAINER_RESEARCH="${CONTAINER_RESEARCH:-openclaw-ny6z-openclaw-1}"
REMOTE_TMP_DIR="${REMOTE_TMP_DIR:-/tmp/woo-v41-deploy}"
ARCHIVE_LOCAL="${ARCHIVE_LOCAL:-/tmp/woo-v41-deploy.tar.gz}"

ROOT_DIR="/Users/0x404/Documents/Woo"

if ! command -v tar >/dev/null 2>&1; then
  echo "tar is required"
  exit 1
fi

echo "[1/6] Building deployment bundle..."
rm -rf /tmp/woo-v41-deploy-src
mkdir -p /tmp/woo-v41-deploy-src

cp -R "$ROOT_DIR/src" /tmp/woo-v41-deploy-src/
cp -R "$ROOT_DIR/runtime" /tmp/woo-v41-deploy-src/
cp -R "$ROOT_DIR/docs" /tmp/woo-v41-deploy-src/
mkdir -p /tmp/woo-v41-deploy-src/runtime/ensemble
mkdir -p /tmp/woo-v41-deploy-src/runtime/templates
cp -R "$ROOT_DIR/runtime/ensemble/." /tmp/woo-v41-deploy-src/runtime/ensemble/ 2>/dev/null || true
cp -R "$ROOT_DIR/runtime/templates/." /tmp/woo-v41-deploy-src/runtime/templates/ 2>/dev/null || true

# Keep bundle focused and secret-safe.
rm -rf /tmp/woo-v41-deploy-src/runtime/secrets
mkdir -p /tmp/woo-v41-deploy-src/runtime/secrets
cp "$ROOT_DIR/runtime/secrets/README.md" /tmp/woo-v41-deploy-src/runtime/secrets/README.md

cp -R "$ROOT_DIR/ops/opencrabs" /tmp/woo-v41-deploy-src/ops-opencrabs
cp -R "$ROOT_DIR/browser/woo-ai-bridge" /tmp/woo-v41-deploy-src/browser-woo-ai-bridge
rm -rf /tmp/woo-v41-deploy-src/browser-woo-ai-bridge/.secrets
mkdir -p /tmp/woo-v41-deploy-src/browser-woo-ai-bridge/.secrets
cp "$ROOT_DIR/browser/woo-ai-bridge/.secrets/trial-tokens.template.json" /tmp/woo-v41-deploy-src/browser-woo-ai-bridge/.secrets/trial-tokens.template.json

(cd /tmp/woo-v41-deploy-src && tar -czf "$ARCHIVE_LOCAL" .)

echo "[2/6] Uploading bundle to VPS $USER_NAME@$HOST..."
ssh "$USER_NAME@$HOST" "mkdir -p '$REMOTE_TMP_DIR'"
scp "$ARCHIVE_LOCAL" "$USER_NAME@$HOST:$REMOTE_TMP_DIR/woo-v41-deploy.tar.gz"

echo "[3/6] Preflight + rollback snapshots..."
ssh "$USER_NAME@$HOST" "\
  set -euo pipefail; \
  MAIN='$CONTAINER_MAIN'; \
  RESEARCH='$CONTAINER_RESEARCH'; \
  docker ps --format '{{.Names}}' | grep -E \"\$MAIN|\$RESEARCH\" >/dev/null; \
  TS=\$(date +%Y%m%d-%H%M%S); \
  mkdir -p /root/woo-rollbacks/\$TS; \
  MAIN_TAG=\$(printf '%s' \"\${MAIN}-backup-\$TS\" | tr '[:upper:]' '[:lower:]' | tr -c 'a-z0-9_.:-' '-'); \
  RESEARCH_TAG=\$(printf '%s' \"\${RESEARCH}-backup-\$TS\" | tr '[:upper:]' '[:lower:]' | tr -c 'a-z0-9_.:-' '-'); \
  docker commit \"\$MAIN\" \"\$MAIN_TAG\" >/dev/null; \
  docker commit \"\$RESEARCH\" \"\$RESEARCH_TAG\" >/dev/null; \
  docker cp \"\$MAIN\":/data/.openclaw/workspace /root/woo-rollbacks/\$TS/workspace-main || true; \
  docker cp \"\$MAIN\":/data/.openclaw/workspace-sentinel /root/woo-rollbacks/\$TS/sentinel-main || true; \
  docker cp \"\$RESEARCH\":/data/.openclaw/workspace /root/woo-rollbacks/\$TS/workspace-research || true; \
  docker cp \"\$RESEARCH\":/data/.openclaw/workspace-sentinel /root/woo-rollbacks/\$TS/sentinel-research || true; \
  echo rollback_ts=\$TS \
"

echo "[4/6] Extracting bundle and copying runtime files..."
ssh "$USER_NAME@$HOST" "\
  set -euo pipefail; \
  rm -rf '$REMOTE_TMP_DIR/unpack'; \
  mkdir -p '$REMOTE_TMP_DIR/unpack'; \
  tar -xzf '$REMOTE_TMP_DIR/woo-v41-deploy.tar.gz' -C '$REMOTE_TMP_DIR/unpack'; \
  docker exec '$CONTAINER_MAIN' mkdir -p /data/.openclaw/workspace-sentinel/hive-runtime/src/rts_pmf /data/.openclaw/workspace-sentinel/hive-runtime/tools /data/.openclaw/workspace-sentinel/hive-runtime/docs /data/.openclaw/workspace-sentinel/hive-runtime/ensemble/modelfiles /data/.openclaw/workspace-sentinel/hive-runtime/templates /data/.openclaw/workspace-sentinel/hive-runtime/docs/role-templates; \
  docker exec '$CONTAINER_RESEARCH' mkdir -p /data/.openclaw/workspace-sentinel/hive-runtime/src/rts_pmf /data/.openclaw/workspace-sentinel/hive-runtime/tools /data/.openclaw/workspace-sentinel/hive-runtime/docs /data/.openclaw/workspace-sentinel/hive-runtime/ensemble/modelfiles /data/.openclaw/workspace-sentinel/hive-runtime/templates /data/.openclaw/workspace-sentinel/hive-runtime/docs/role-templates; \
  docker cp '$REMOTE_TMP_DIR/unpack/src/rts_pmf/.' '$CONTAINER_MAIN':/data/.openclaw/workspace-sentinel/hive-runtime/src/rts_pmf/; \
  docker cp '$REMOTE_TMP_DIR/unpack/src/rts_pmf/.' '$CONTAINER_RESEARCH':/data/.openclaw/workspace-sentinel/hive-runtime/src/rts_pmf/; \
  docker cp '$REMOTE_TMP_DIR/unpack/runtime/tools/.' '$CONTAINER_MAIN':/data/.openclaw/workspace-sentinel/hive-runtime/tools/; \
  docker cp '$REMOTE_TMP_DIR/unpack/runtime/tools/.' '$CONTAINER_RESEARCH':/data/.openclaw/workspace-sentinel/hive-runtime/tools/; \
  docker cp '$REMOTE_TMP_DIR/unpack/runtime/ensemble/.' '$CONTAINER_MAIN':/data/.openclaw/workspace-sentinel/hive-runtime/ensemble/ 2>/dev/null || true; \
  docker cp '$REMOTE_TMP_DIR/unpack/runtime/ensemble/.' '$CONTAINER_RESEARCH':/data/.openclaw/workspace-sentinel/hive-runtime/ensemble/ 2>/dev/null || true; \
  docker cp '$REMOTE_TMP_DIR/unpack/runtime/templates/.' '$CONTAINER_MAIN':/data/.openclaw/workspace-sentinel/hive-runtime/templates/ 2>/dev/null || true; \
  docker cp '$REMOTE_TMP_DIR/unpack/runtime/templates/.' '$CONTAINER_RESEARCH':/data/.openclaw/workspace-sentinel/hive-runtime/templates/ 2>/dev/null || true; \
  docker cp '$REMOTE_TMP_DIR/unpack/docs/hive_reliability_v3.md' '$CONTAINER_MAIN':/data/.openclaw/workspace-sentinel/hive-runtime/docs/hive_reliability_v3.md; \
  docker cp '$REMOTE_TMP_DIR/unpack/docs/hive_reliability_v3.md' '$CONTAINER_RESEARCH':/data/.openclaw/workspace-sentinel/hive-runtime/docs/hive_reliability_v3.md; \
  docker cp '$REMOTE_TMP_DIR/unpack/docs/constitution.md' '$CONTAINER_MAIN':/data/.openclaw/workspace-sentinel/hive-runtime/docs/constitution.md 2>/dev/null || true; \
  docker cp '$REMOTE_TMP_DIR/unpack/docs/constitution.md' '$CONTAINER_RESEARCH':/data/.openclaw/workspace-sentinel/hive-runtime/docs/constitution.md 2>/dev/null || true; \
  docker cp '$REMOTE_TMP_DIR/unpack/docs/core-principles.md' '$CONTAINER_MAIN':/data/.openclaw/workspace-sentinel/hive-runtime/docs/core-principles.md 2>/dev/null || true; \
  docker cp '$REMOTE_TMP_DIR/unpack/docs/core-principles.md' '$CONTAINER_RESEARCH':/data/.openclaw/workspace-sentinel/hive-runtime/docs/core-principles.md 2>/dev/null || true; \
  docker cp '$REMOTE_TMP_DIR/unpack/docs/discord-setup.md' '$CONTAINER_MAIN':/data/.openclaw/workspace-sentinel/hive-runtime/docs/discord-setup.md 2>/dev/null || true; \
  docker cp '$REMOTE_TMP_DIR/unpack/docs/discord-setup.md' '$CONTAINER_RESEARCH':/data/.openclaw/workspace-sentinel/hive-runtime/docs/discord-setup.md 2>/dev/null || true; \
  docker cp '$REMOTE_TMP_DIR/unpack/docs/mulch-skillrl-integration.md' '$CONTAINER_MAIN':/data/.openclaw/workspace-sentinel/hive-runtime/docs/mulch-skillrl-integration.md 2>/dev/null || true; \
  docker cp '$REMOTE_TMP_DIR/unpack/docs/mulch-skillrl-integration.md' '$CONTAINER_RESEARCH':/data/.openclaw/workspace-sentinel/hive-runtime/docs/mulch-skillrl-integration.md 2>/dev/null || true; \
  docker cp '$REMOTE_TMP_DIR/unpack/docs/role-templates/.' '$CONTAINER_MAIN':/data/.openclaw/workspace-sentinel/hive-runtime/docs/role-templates/ 2>/dev/null || true; \
  docker cp '$REMOTE_TMP_DIR/unpack/docs/role-templates/.' '$CONTAINER_RESEARCH':/data/.openclaw/workspace-sentinel/hive-runtime/docs/role-templates/ 2>/dev/null || true \
"

echo "[5/6] Bootstrapping runtime policy files in both containers..."
ssh "$USER_NAME@$HOST" "\
  set -euo pipefail; \
  RESEARCH_PORT=\$(docker inspect -f '{{range \$p, \$_ := .Config.ExposedPorts}}{{println \$p}}{{end}}' '$CONTAINER_RESEARCH' | head -n1 | cut -d/ -f1); \
  docker exec '$CONTAINER_MAIN' sh -lc 'PYTHONPATH=/data/.openclaw/workspace-sentinel/hive-runtime/src python3 /data/.openclaw/workspace-sentinel/hive-runtime/tools/bootstrap_hive_runtime.py --base-path /data/.openclaw/workspace-sentinel --workspace-path /data/.openclaw/workspace --obsidian-path /data/vault/brain --node-id woo-main-jhfj --node-role woo_main --scheduler-enabled'; \
  docker exec '$CONTAINER_RESEARCH' sh -lc \"PYTHONPATH=/data/.openclaw/workspace-sentinel/hive-runtime/src python3 /data/.openclaw/workspace-sentinel/hive-runtime/tools/bootstrap_hive_runtime.py --base-path /data/.openclaw/workspace-sentinel --workspace-path /data/.openclaw/workspace --obsidian-path /data/vault/brain --node-id greed-ny6z --node-role general --general-name greed --self-health-url http://127.0.0.1:\${RESEARCH_PORT}/health\"; \
  docker exec '$CONTAINER_MAIN' chown -R node:node /data/.openclaw/workspace-sentinel/hive-runtime /data/.openclaw/workspace-sentinel /data/.openclaw/workspace/RUNTIME_ROLE.md || true; \
  docker exec '$CONTAINER_RESEARCH' chown -R node:node /data/.openclaw/workspace-sentinel/hive-runtime /data/.openclaw/workspace-sentinel /data/.openclaw/workspace/RUNTIME_ROLE.md || true \
"

echo "[6/6] Restarting containers with staggered rollout..."
ssh "$USER_NAME@$HOST" "\
  set -euo pipefail; \
  for c in '$CONTAINER_MAIN' '$CONTAINER_RESEARCH'; do \
    echo restarting=\$c; \
    docker restart \"\$c\" >/dev/null; \
    attempts=0; \
    until [ \"\$attempts\" -ge 30 ]; do \
      attempts=\$((attempts+1)); \
      running=\$(docker inspect -f '{{.State.Running}}' \"\$c\" 2>/dev/null || echo false); \
      health=\$(docker inspect -f '{{if .State.Health}}{{.State.Health.Status}}{{else}}none{{end}}' \"\$c\" 2>/dev/null || echo none); \
      if [ \"\$running\" = \"true\" ] && { [ \"\$health\" = \"healthy\" ] || [ \"\$health\" = \"none\" ]; }; then \
        echo healthy=\$c; \
        break; \
      fi; \
      sleep 2; \
    done; \
    [ \"\$running\" = \"true\" ] || { echo failed_restart=\$c; exit 1; }; \
    sleep 12; \
  done; \
  echo restart_ok \
"

echo "Done."
echo "Next manual step on VPS: install Google Tier1 key securely:"
echo "  docker exec -it $CONTAINER_MAIN sh -lc 'mkdir -p /data/.openclaw/secrets && cat > /data/.openclaw/secrets/google_tier1_api_key && chmod 600 /data/.openclaw/secrets/google_tier1_api_key && chown node:node /data/.openclaw/secrets/google_tier1_api_key'"
