#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path
from socket import gethostname
from time import time

from rts_pmf.hive_runtime import default_policy_documents


NDJSON_FILES = (
    "skill-utility.ndjson",
    "self-heal-log.ndjson",
    "task-queue.ndjson",
    "claims-log.ndjson",
    "skill-patch-candidates.ndjson",
    "dead-letter.ndjson",
    "letta-sync-queue.ndjson",
    "decision-ledger.ndjson",
    "budget-usage.ndjson",
    "agent-ops-log.ndjson",
    "retrieval-eval.ndjson",
    "route-eval.ndjson",
    "chrome-ai-health.ndjson",
    "ensemble-ledger.ndjson",
    "swarm-ledger.ndjson",
    "upgrade-audit.ndjson",
)


def _write_json_yaml(path: Path, payload: dict) -> None:
    # JSON is valid YAML; this keeps bootstrap dependency-free.
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _role_markdown(node_role: str, general_name: str, scheduler_enabled: bool, node_id: str) -> str:
    role_label = "WOO_MAIN" if node_role == "woo_main" else "GENERAL"
    general_line = f"- `general_name`: `{general_name}`\n" if general_name else ""
    return (
        "# Runtime Role\n\n"
        f"- `node_id`: `{node_id}`\n"
        f"- `node_role`: `{role_label}`\n"
        f"{general_line}"
        f"- `scheduler_enabled`: `{str(scheduler_enabled).lower()}`\n"
    )


def _apply_runtime_identity(
    *,
    base_path: Path,
    workspace_path: Path,
    node_role: str,
    general_name: str,
    node_id: str,
    scheduler_enabled: bool,
    self_health_url: str,
) -> None:
    identity_payload = {
        "version": "v4.1",
        "node_id": node_id,
        "node_role": node_role,
        "general_name": general_name,
        "scheduler_enabled": scheduler_enabled,
        "updated_ts_unix": time(),
    }
    _write_json_yaml(base_path / "runtime-identity.yaml", identity_payload)

    role_doc = _role_markdown(node_role=node_role, general_name=general_name, scheduler_enabled=scheduler_enabled, node_id=node_id)
    (base_path / "RUNTIME_ROLE.md").write_text(role_doc, encoding="utf-8")
    workspace_path.mkdir(parents=True, exist_ok=True)
    (workspace_path / "RUNTIME_ROLE.md").write_text(role_doc, encoding="utf-8")

    registry_path = base_path / "agent-registry.yaml"
    if not registry_path.exists():
        return
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    registry["runtime_identity"] = identity_payload
    registry["scheduler_enabled"] = scheduler_enabled
    registry["scheduler_owner"] = node_id if scheduler_enabled else registry.get("scheduler_owner", "")

    agents = list(registry.get("agents", []))
    for row in agents:
        general = str(row.get("general", "")).strip().lower()
        row["execution_mode"] = "virtual"
        row["health_check_enabled"] = False
        row["health_check_scope"] = "none"
        row["health_endpoint"] = ""
        if node_role == "general" and general_name and general == general_name:
            row["execution_mode"] = "physical_local"
            if self_health_url:
                row["health_check_enabled"] = True
                row["health_check_scope"] = "local_self"
                row["health_endpoint"] = self_health_url
    registry["agents"] = agents
    _write_json_yaml(registry_path, registry)


def bootstrap(
    base_path: Path,
    obsidian_path: Path,
    workspace_path: Path,
    *,
    node_role: str,
    general_name: str,
    node_id: str,
    scheduler_enabled: bool,
    self_health_url: str,
) -> None:
    base_path.mkdir(parents=True, exist_ok=True)
    (base_path / "scorecards").mkdir(parents=True, exist_ok=True)
    (base_path / "logs").mkdir(parents=True, exist_ok=True)

    for filename, payload in default_policy_documents().items():
        _write_json_yaml(base_path / filename, payload)

    state = {
        "version": "v4.1",
        "mission_priority": "family_first",
        "node_id": node_id,
        "node_role": node_role,
        "general_name": general_name,
        "scheduler_enabled": scheduler_enabled,
        "last_runs": {},
        "queue_depth": 0,
        "budget_spend_mtd_usd": 0.0,
        "budget_spend_today_usd": 0.0,
        "tokens_spend_today": 0,
        "quarantined_generals": [],
        "created_ts_unix": time(),
    }
    (base_path / "autonomy-state.json").write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")

    router_state = {
        "version": "v4.1",
        "updated_ts_unix": time(),
        "route_stats": {
            "cheap": {"attempts": 0, "success": 0, "avg_outcome": 0.0},
            "mid": {"attempts": 0, "success": 0, "avg_outcome": 0.0},
            "premium": {"attempts": 0, "success": 0, "avg_outcome": 0.0},
            "planning": {"attempts": 0, "success": 0, "avg_outcome": 0.0},
            "critical": {"attempts": 0, "success": 0, "avg_outcome": 0.0},
        },
    }
    (base_path / "router-state.json").write_text(json.dumps(router_state, indent=2) + "\n", encoding="utf-8")

    source_reputation = {
        "version": "v4.1",
        "updated_ts_unix": time(),
        "sources": {},
    }
    (base_path / "source-reputation.json").write_text(
        json.dumps(source_reputation, indent=2) + "\n",
        encoding="utf-8",
    )

    _apply_runtime_identity(
        base_path=base_path,
        workspace_path=workspace_path,
        node_role=node_role,
        general_name=general_name,
        node_id=node_id,
        scheduler_enabled=scheduler_enabled,
        self_health_url=self_health_url,
    )

    for filename in NDJSON_FILES:
        path = base_path / filename
        if not path.exists():
            path.write_text("", encoding="utf-8")

    memory_paths = (
        obsidian_path / "memory" / "daily",
        obsidian_path / "memory" / "curated",
    )
    for path in memory_paths:
        path.mkdir(parents=True, exist_ok=True)

    print(f"bootstrapped hive runtime at {base_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Bootstrap Woo hive reliability runtime files.")
    parser.add_argument(
        "--base-path",
        default="/data/.openclaw/workspace-sentinel",
        help="Path for workspace-sentinel policy and log files.",
    )
    parser.add_argument(
        "--obsidian-path",
        default="/data/vault/brain",
        help="Path to Obsidian brain root.",
    )
    parser.add_argument(
        "--workspace-path",
        default="/data/.openclaw/workspace",
        help="Path to workspace root where runtime role file should be written.",
    )
    parser.add_argument(
        "--node-id",
        default=gethostname(),
        help="Stable node identifier for runtime identity contracts.",
    )
    parser.add_argument(
        "--node-role",
        choices=("woo_main", "general"),
        default="woo_main",
        help="Runtime role for this container.",
    )
    parser.add_argument(
        "--general-name",
        default="",
        help="General name when node-role=general (e.g. greed, beru, igris).",
    )
    parser.add_argument(
        "--scheduler-enabled",
        action="store_true",
        help="Enable scheduler ownership on this node.",
    )
    parser.add_argument(
        "--self-health-url",
        default="",
        help="Health URL for physical local general (example: http://127.0.0.1:41203/health).",
    )
    args = parser.parse_args()
    effective_scheduler = bool(args.scheduler_enabled) or args.node_role == "woo_main"
    bootstrap(
        Path(args.base_path),
        Path(args.obsidian_path),
        Path(args.workspace_path),
        node_role=str(args.node_role),
        general_name=str(args.general_name).strip().lower(),
        node_id=str(args.node_id).strip() or gethostname(),
        scheduler_enabled=effective_scheduler,
        self_health_url=str(args.self_health_url).strip(),
    )


if __name__ == "__main__":
    main()
