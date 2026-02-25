#!/usr/bin/env python3
from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path
from typing import Dict, List

from rts_pmf.hive_runtime import NdjsonStore, can_promote_critical_claim


def _today_utc() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")


def _group_by_component(rows: List[Dict[str, object]]) -> Dict[str, int]:
    grouped: Dict[str, int] = {}
    for row in rows:
        key = str(row.get("component", "unknown"))
        grouped[key] = grouped.get(key, 0) + 1
    return grouped


def _safe_float(v: object) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return 0.0


def run_compaction(base_path: Path, obsidian_path: Path) -> Path:
    claims_store = NdjsonStore(base_path / "claims-log.ndjson")
    heal_store = NdjsonStore(base_path / "self-heal-log.ndjson")
    skill_store = NdjsonStore(base_path / "skill-utility.ndjson")
    decision_store = NdjsonStore(base_path / "decision-ledger.ndjson")
    budget_store = NdjsonStore(base_path / "budget-usage.ndjson")
    route_eval_store = NdjsonStore(base_path / "route-eval.ndjson")
    ensemble_store = NdjsonStore(base_path / "ensemble-ledger.ndjson")
    swarm_store = NdjsonStore(base_path / "swarm-ledger.ndjson")
    letta_sync_queue = NdjsonStore(base_path / "letta-sync-queue.ndjson")

    claims = claims_store.read()
    heals = heal_store.read()
    skills = skill_store.read()
    decisions = decision_store.read()
    budgets = budget_store.read()
    route_evals = route_eval_store.read()
    ensemble_rows = ensemble_store.read()
    swarm_rows = swarm_store.read()

    day = _today_utc()
    today_decisions = [row for row in decisions if str(row.get("date", "")).strip() == day]
    today_budget = [row for row in budgets if str(row.get("date", "")).strip() == day]
    today_routes = [row for row in route_evals if str(row.get("date", "")).strip() == day]
    today_ensemble = [row for row in ensemble_rows if str(row.get("date", "")).strip() == day]
    today_swarm = [row for row in swarm_rows if str(row.get("date", "")).strip() == day]

    critical_promoted = 0
    critical_blocked = 0
    for claim in claims:
        critical = bool(claim.get("criticality", False))
        citations = claim.get("citation_ids", []) or []
        if not critical:
            continue
        if can_promote_critical_claim([str(c) for c in citations]):
            critical_promoted += 1
        else:
            critical_blocked += 1

    avg_outcome = 0.0
    if skills:
        avg_outcome = sum(_safe_float(item.get("outcome_score")) for item in skills) / float(len(skills))

    by_component = _group_by_component(heals)
    top_component = max(by_component.items(), key=lambda item: item[1])[0] if by_component else "none"

    budget_tokens = 0
    budget_usd = 0.0
    blocked_tasks = 0
    if today_budget:
        latest_budget = today_budget[-1]
        budget_tokens = int(latest_budget.get("tokens_used", 0) or 0)
        budget_usd = _safe_float(latest_budget.get("usd_estimate", 0.0))
        blocked_tasks = int(latest_budget.get("blocked_tasks", 0) or 0)

    route_success = 0
    for row in today_routes:
        if bool(row.get("allowed", False)):
            route_success += 1
    route_success_rate = (route_success / float(len(today_routes))) if today_routes else 0.0
    last_swarm_stage = str(today_swarm[-1].get("stage", "stage_a")) if today_swarm else "stage_a"
    avg_spawn = 0.0
    if today_swarm:
        avg_spawn = sum(_safe_float(row.get("spawn_count", 0)) for row in today_swarm) / float(len(today_swarm))

    daily_dir = obsidian_path / "memory" / "daily"
    curated_dir = obsidian_path / "memory" / "curated"
    daily_dir.mkdir(parents=True, exist_ok=True)
    curated_dir.mkdir(parents=True, exist_ok=True)

    daily_file = daily_dir / f"{day}.md"
    curated_ledger = curated_dir / "decision-ledger.md"
    curated_trust_map = curated_dir / "source-trust-map.md"

    daily_body = (
        f"# Woo Nightly Compact - {day}\n\n"
        f"## Reliability\n"
        f"- Self-heal events: {len(heals)}\n"
        f"- Most impacted component: {top_component}\n\n"
        f"## Evidence Promotion\n"
        f"- Critical claims promoted: {critical_promoted}\n"
        f"- Critical claims blocked (missing citations): {critical_blocked}\n\n"
        f"## Skill Utility\n"
        f"- Skill records: {len(skills)}\n"
        f"- Average outcome score: {avg_outcome:.3f}\n\n"
        f"## Cost and Routing\n"
        f"- Decision records today: {len(today_decisions)}\n"
        f"- Tokens used today (estimate): {budget_tokens}\n"
        f"- USD spend today (estimate): {budget_usd:.4f}\n"
        f"- Budget-blocked tasks: {blocked_tasks}\n"
        f"- Route success rate: {route_success_rate:.3f}\n"
        f"- Ensemble merges logged: {len(today_ensemble)}\n"
        f"- Swarm stage: {last_swarm_stage}\n"
        f"- Average swarm spawn count: {avg_spawn:.2f}\n"
    )
    daily_file.write_text(daily_body, encoding="utf-8")

    with curated_ledger.open("a", encoding="utf-8") as f:
        f.write(f"\n## {day}\n")
        f.write(f"- Critical promoted: {critical_promoted}\n")
        f.write(f"- Critical blocked: {critical_blocked}\n")
        f.write(f"- Avg skill outcome: {avg_outcome:.3f}\n")
        f.write(f"- Tokens used (est): {budget_tokens}\n")
        f.write(f"- Spend USD (est): {budget_usd:.4f}\n")
        f.write(f"- Route success rate: {route_success_rate:.3f}\n")
        f.write(f"- Ensemble merges logged: {len(today_ensemble)}\n")
        f.write(f"- Swarm stage: {last_swarm_stage}\n")
        f.write(f"- Avg swarm spawn count: {avg_spawn:.2f}\n")

    with curated_trust_map.open("a", encoding="utf-8") as f:
        f.write(f"\n## {day}\n")
        f.write(f"- Citation gate blocked: {critical_blocked}\n")
        f.write("- Reminder: critical claims require citation_ids before promotion.\n")

    letta_sync_queue.append(
        {
            "event_type": "nightly_memory_compaction",
            "day": day,
            "summary": {
                "critical_promoted": critical_promoted,
                "critical_blocked": critical_blocked,
                "self_heal_events": len(heals),
                "avg_skill_outcome": round(avg_outcome, 4),
                "tokens_used_est": budget_tokens,
                "usd_spend_est": round(budget_usd, 6),
                "route_success_rate": round(route_success_rate, 4),
                "ensemble_merges": len(today_ensemble),
                "swarm_stage": last_swarm_stage,
                "avg_swarm_spawn": round(avg_spawn, 4),
            },
            "obsidian_paths": {
                "daily_note": str(daily_file),
                "curated_ledger": str(curated_ledger),
                "curated_trust_map": str(curated_trust_map),
            },
            "target_memory_blocks": ["shared_mission", "shared_reliability", "general_ephemeral"],
            "ts_unix": dt.datetime.now(dt.timezone.utc).timestamp(),
        }
    )

    return daily_file


def main() -> None:
    parser = argparse.ArgumentParser(description="Nightly compaction for Woo Obsidian memory.")
    parser.add_argument(
        "--base-path",
        default="/data/.openclaw/workspace-sentinel",
        help="Path to workspace-sentinel ndjson files.",
    )
    parser.add_argument(
        "--obsidian-path",
        default="/data/vault/brain",
        help="Path to Obsidian brain root.",
    )
    args = parser.parse_args()
    path = run_compaction(Path(args.base_path), Path(args.obsidian_path))
    print(json.dumps({"ok": True, "daily_note": str(path)}, indent=2))


if __name__ == "__main__":
    main()
