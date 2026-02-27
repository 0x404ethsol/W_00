# VPS Deploy (Woo v4.2)

## 1) Upgrade OpenClaw on Hostinger channel (canary -> main)

```bash
/Users/0x404/Documents/Woo/ops/vps/upgrade_openclaw_hostinger_latest.sh
```

This script will:
- pull `ghcr.io/hostinger/hvps-openclaw:latest`
- create rollback image + workspace snapshots
- upgrade canary (`openclaw-ny6z-openclaw-1`) first
- run health + control-loop validation
- soak canary for configured ticks
- promote to main (`openclaw-jhfj-openclaw-1`)
- keep restart order staggered (canary, then main)

## 2) Deploy Woo runtime artifacts from Mac

```bash
/Users/0x404/Documents/Woo/ops/vps/deploy_woo_v41.sh
```

This script will:
- bundle runtime/policy code
- upload to VPS
- create docker rollback images
- copy runtime into both OpenClaw containers
- bootstrap policy/log files with explicit role identity:
  - `openclaw-jhfj-openclaw-1` => `woo_main` (scheduler owner)
  - `openclaw-ny6z-openclaw-1` => `general=greed` (no scheduler)
- restart containers one-at-a-time with health gate

## 3) Verify runtime health + contracts

```bash
/Users/0x404/Documents/Woo/ops/vps/verify_woo_runtime.sh
```

## 4) Staggered restart only (no sync restarts)

```bash
/Users/0x404/Documents/Woo/ops/vps/restart_woo_staggered.sh
```

## 5) Repair budget ledger snapshot drift (if needed)

```bash
docker exec openclaw-jhfj-openclaw-1 sh -lc 'PYTHONPATH=/data/.openclaw/workspace-sentinel/hive-runtime/src python3 /data/.openclaw/workspace-sentinel/hive-runtime/tools/repair_budget_usage.py --base-path /data/.openclaw/workspace-sentinel'
docker exec openclaw-ny6z-openclaw-1 sh -lc 'PYTHONPATH=/data/.openclaw/workspace-sentinel/hive-runtime/src python3 /data/.openclaw/workspace-sentinel/hive-runtime/tools/repair_budget_usage.py --base-path /data/.openclaw/workspace-sentinel'
```

## Manual actions still required

1. Install Google Tier1 key on VPS (not in git, not in scripts).
2. Install Chrome trial tokens via local prompt script and rebuild extension dist.
3. Load unpacked extension in Chrome UI.

## Security

- Never place real tokens/keys in repo-tracked files.
- Keep secrets in local files with `chmod 600`.
