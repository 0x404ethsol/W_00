#!/usr/bin/env bash
set -euo pipefail

HOST="${HOST:-187.77.26.129}"
USER_NAME="${USER_NAME:-root}"
CONTAINER_MAIN="${CONTAINER_MAIN:-openclaw-jhfj-openclaw-1}"
CONTAINER_RESEARCH="${CONTAINER_RESEARCH:-openclaw-ny6z-openclaw-1}"
SSH_TARGET="${USER_NAME}@${HOST}"

echo "=== Container status ==="
ssh "${SSH_TARGET}" "docker ps --format '{{.Names}} | {{.Status}}' | grep -E '${CONTAINER_MAIN}|${CONTAINER_RESEARCH}|zvec-bridge' || true"

echo "=== Runtime role + policy contracts ==="
ssh "${SSH_TARGET}" "for c in '${CONTAINER_MAIN}' '${CONTAINER_RESEARCH}'; do \
  echo '---' \"\$c\"; \
  docker exec \"\$c\" sh -lc 'ls -1 /data/.openclaw/workspace/RUNTIME_ROLE.md /data/.openclaw/workspace-sentinel/RUNTIME_ROLE.md /data/.openclaw/workspace-sentinel/ensemble-policy.yaml /data/.openclaw/workspace-sentinel/swarm-policy.yaml /data/.openclaw/workspace-sentinel/cost-gates.yaml /data/.openclaw/workspace-sentinel/upgrade-audit.ndjson 2>/dev/null || true'; \
 done"

echo "=== Control-loop dry run ==="
ssh "${SSH_TARGET}" "for c in '${CONTAINER_MAIN}' '${CONTAINER_RESEARCH}'; do \
  echo '---' \"\$c\"; \
  docker exec \"\$c\" sh -lc 'PYTHONPATH=/data/.openclaw/workspace-sentinel/hive-runtime/src python3 /data/.openclaw/workspace-sentinel/hive-runtime/tools/hive_control_loop.py --base-path /data/.openclaw/workspace-sentinel > /tmp/hive-loop.json && cat /tmp/hive-loop.json'; \
 done"

echo "=== Latest health ledgers ==="
ssh "${SSH_TARGET}" "for c in '${CONTAINER_MAIN}' '${CONTAINER_RESEARCH}'; do \
  echo '---' \"\$c\"; \
  docker exec \"\$c\" sh -lc 'tail -n 1 /data/.openclaw/workspace-sentinel/chrome-ai-health.ndjson 2>/dev/null || echo chrome-ai-health-missing'; \
  docker exec \"\$c\" sh -lc 'tail -n 1 /data/.openclaw/workspace-sentinel/ensemble-ledger.ndjson 2>/dev/null || echo ensemble-ledger-missing'; \
  docker exec \"\$c\" sh -lc 'tail -n 1 /data/.openclaw/workspace-sentinel/swarm-ledger.ndjson 2>/dev/null || echo swarm-ledger-missing'; \
 done"

echo "Verification complete."
