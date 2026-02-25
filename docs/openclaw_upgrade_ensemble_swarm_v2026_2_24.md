# Woo Upgrade + Ensemble Swarm Runbook (Pinned 2026.2.24)

## Scope
- VPS wave first: `openclaw-ny6z-openclaw-1` canary, then `openclaw-jhfj-openclaw-1` main.
- Runtime contracts and ledgers are provisioned under `/data/.openclaw/workspace-sentinel`.
- Main role remains singular (`woo_main`), secondary node remains general role.

## Prerequisites
1. SSH access to VPS as root.
2. Docker compose labels present on both OpenClaw containers.
3. Runtime artifacts already in this repo.

## Commands

### A) Build local ensemble models on Mac
```bash
cd /Users/0x404/Documents/Woo
./runtime/tools/create_qwen3_ensemble.sh
```

### B) Upgrade VPS OpenClaw image with canary promotion
```bash
cd /Users/0x404/Documents/Woo
./ops/vps/upgrade_openclaw_v2026_2_24.sh
```

### C) Deploy runtime artifacts/policies
```bash
cd /Users/0x404/Documents/Woo
./ops/vps/deploy_woo_v41.sh
```

### D) Verify contracts and control loop output
```bash
cd /Users/0x404/Documents/Woo
./ops/vps/verify_woo_runtime.sh
```

## Contract Files Expected (per container)
- `/data/.openclaw/workspace-sentinel/ensemble-policy.yaml`
- `/data/.openclaw/workspace-sentinel/swarm-policy.yaml`
- `/data/.openclaw/workspace-sentinel/cost-gates.yaml`
- `/data/.openclaw/workspace-sentinel/decision-ledger.ndjson`
- `/data/.openclaw/workspace-sentinel/ensemble-ledger.ndjson`
- `/data/.openclaw/workspace-sentinel/swarm-ledger.ndjson`
- `/data/.openclaw/workspace-sentinel/upgrade-audit.ndjson`

## Test Flow

### Functional
1. Control loop emits `ensemble-ledger` and `swarm-ledger` rows.
2. Main container retains `woo_main` role and scheduler ownership.
3. General container retains `general` role with scheduler disabled.
4. `model-policy.yaml` denylist blocks Gemini 1.5 routes.

### Failure Simulation
1. Stop canary container and ensure main remains healthy.
2. Temporarily break Mac Ollama route and verify route fallback in `route-eval.ndjson`.
3. Force high queue depth and confirm stage changes in `swarm-ledger.ndjson`.

### Security
1. Confirm no real secrets exist in tracked files.
2. Confirm key files are mode `600` inside containers.
3. Confirm Discord remains allowlist-scoped.

### Cost
1. Confirm `budget-usage.ndjson` has non-increasing cap behavior.
2. Confirm `cost-gates.yaml` hard caps are reflected in decision output.

## Rollback
1. Identify rollback timestamp directory under `/root/woo-rollbacks/<timestamp>/`.
2. Identify backup images created by upgrade/deploy scripts.
3. Recreate service from backup image with compose override if required.

## Notes
- OpenClaw config template is in `/Users/0x404/Documents/Woo/runtime/templates/openclaw-config.template.json`.
- No secret tokens are stored in repo templates.
