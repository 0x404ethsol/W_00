# Woo Hive Reliability + Learning Architecture v3

This repository now includes an implementation scaffold for the Woo hive runtime:

- one Main Woo + 9 real generals (`4 hot + 5 on-demand`)
- each general is encoded as `S_RANK_MASTER_ORCHESTRATOR` within domain scope
- domain-locked captain summoning with Main Woo override
- Obsidian-first memory with Letta advisory role
- ZVec in shadow+canary mode with fail-open expectations
- deterministic self-heal chain with rollback/quarantine reflection
- skill-utility tracking and skill-debt queue generation
- explicit Main Woo sovereign profile in policy contracts (`GOD_LEVEL_S_RANK_MASTER_VIRTUOSO`)

## Runtime contracts

Bootstrap creates these files under `/data/.openclaw/workspace-sentinel/`:

- `agent-registry.yaml`
- `mission-policy.yaml`
- `summon-policy.yaml`
- `memory-policy.yaml`
- `zvec-policy.yaml`
- `objective-policy.yaml`
- `token-policy.yaml`
- `model-policy.yaml`
- `chrome-ai-policy.yaml`
- `tool-routing-policy.yaml`
- `source-tier-policy.yaml`
- `retrieval-policy.yaml`
- `ensemble-policy.yaml`
- `swarm-policy.yaml`
- `cost-gates.yaml`
- `autonomy-state.json`
- `skill-utility.ndjson`
- `self-heal-log.ndjson`
- `task-queue.ndjson`
- `claims-log.ndjson`
- `skill-patch-candidates.ndjson`
- `dead-letter.ndjson`
- `letta-sync-queue.ndjson`
- `decision-ledger.ndjson`
- `budget-usage.ndjson`
- `agent-ops-log.ndjson`
- `retrieval-eval.ndjson`
- `route-eval.ndjson`
- `chrome-ai-health.ndjson`
- `ensemble-ledger.ndjson`
- `swarm-ledger.ndjson`
- `upgrade-audit.ndjson`

## Scripts

### 1) Bootstrap policies and logs

```bash
cd /Users/0x404/Documents/Woo
PYTHONPATH=src python3 runtime/tools/bootstrap_hive_runtime.py
```

### 2) Run one hourly control-loop tick

```bash
cd /Users/0x404/Documents/Woo
PYTHONPATH=src python3 runtime/tools/hive_control_loop.py
```

To allow restart/rollback shell actions (only if commands are configured in registry):

```bash
PYTHONPATH=src python3 runtime/tools/hive_control_loop.py --allow-mutations
```

### 3) Run nightly memory compaction

```bash
cd /Users/0x404/Documents/Woo
PYTHONPATH=src python3 runtime/tools/hive_nightly_compact.py
```

## Self-heal behavior

For unhealthy components the control loop follows:

1. retry with timeout/backoff
2. restart component
3. rollback to last-known-good
4. quarantine and reroute to backup general
5. open postmortem patch candidate

If no recovery occurs, incidents are written to `dead-letter.ndjson` and the general is marked quarantined in `autonomy-state.json`.

## Letta advisory sync queue

Nightly compaction writes a summarized sync payload to `letta-sync-queue.ndjson`.
This keeps Letta integration decoupled from OpenClaw runtime availability while
preserving the memory-block workflow (shared mission/reliability + per-general
ephemeral memory).

## Skill utility and debt

The control loop replenishes task queue depth and creates explicit learning tasks for uncovered domains:

- `marketing`
- `ai_influencer_building`
- `storyboarding`
- `humanizer`
- `pmf_expert`
- `mobile_app_builder`

This supports daily alignment between OpenClaw skills, Woo knowledge base, and execution outcomes.
