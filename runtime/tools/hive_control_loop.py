#!/usr/bin/env python3
from __future__ import annotations

import argparse
import datetime as dt
import json
import subprocess
import time
import urllib.error
import urllib.request
from dataclasses import asdict
from pathlib import Path
from typing import Dict, List

from rts_pmf.hive_runtime import (
    NdjsonStore,
    ModelPolicy,
    SelfHealIncidentSignal,
    TokenPolicy,
    budget_decision,
    default_chrome_ai_policy,
    default_cost_gates_policy,
    default_ensemble_policy,
    default_model_policy,
    default_objective_policy,
    default_retrieval_policy,
    default_swarm_policy,
    default_token_policy,
    default_tool_routing_policy,
    default_web_browsing_policy,
    idempotency_key,
    model_for_route,
    run_self_heal_chain,
    skill_debt_queue,
)


DEFAULT_MIN_QUEUE_DEPTH = 12
DEFAULT_TIMEOUT_MS = 1500
DEFAULT_ABSOLUTE_SWARM_CAP = 30
SKILL_DEBT_REQUIRED = [
    "marketing",
    "ai_influencer_building",
    "storyboarding",
    "humanizer",
    "pmf_expert",
    "mobile_app_builder",
]


def _today_utc() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")


def _safe_int(v: object, default: int = 0) -> int:
    try:
        return int(v)
    except (TypeError, ValueError):
        return default


def _safe_float(v: object, default: float = 0.0) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def _load_json_yaml(path: Path) -> Dict[str, object]:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def _deep_merge(base: Dict[str, object], override: Dict[str, object]) -> Dict[str, object]:
    out = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = _deep_merge(dict(out[key]), value)
        else:
            out[key] = value
    return out


def _load_policy(base_path: Path, filename: str, default_payload: Dict[str, object]) -> Dict[str, object]:
    loaded = _load_json_yaml(base_path / filename)
    if not loaded:
        return dict(default_payload)
    return _deep_merge(dict(default_payload), loaded)


def _probe(url: str, timeout_ms: int) -> Dict[str, object]:
    started = time.time()
    try:
        with urllib.request.urlopen(url, timeout=max(0.05, timeout_ms / 1000.0)) as response:
            raw = response.read().decode("utf-8")
            latency_ms = (time.time() - started) * 1000.0
            payload: Dict[str, object] = {}
            if raw:
                try:
                    parsed = json.loads(raw)
                    if isinstance(parsed, dict):
                        payload = parsed
                except json.JSONDecodeError:
                    payload = {}
            return {
                "ok": 200 <= response.status < 300,
                "status_code": response.status,
                "latency_ms": round(latency_ms, 2),
                "payload": payload,
            }
    except (urllib.error.URLError, TimeoutError):
        return {
            "ok": False,
            "status_code": 0,
            "latency_ms": round((time.time() - started) * 1000.0, 2),
            "payload": {},
        }


def _run_command(command: str) -> bool:
    proc = subprocess.run(command, shell=True, check=False, capture_output=True, text=True)
    return proc.returncode == 0


def _pending_task_depth(store: NdjsonStore) -> int:
    depth = 0
    for item in store.read():
        status = str(item.get("status", "pending")).strip().lower()
        if status in {"pending", "queued", "in_progress"}:
            depth += 1
    return depth


def _task_templates() -> Dict[str, List[str]]:
    return {
        "revenue": [
            "Run crypto market regime scan with cited primary sources.",
            "Run Polymarket divergence scan and log confidence deltas.",
            "Build paper-trade setups with risk:R and stop logic.",
            "Validate social prediction signals against allowlisted data sources.",
        ],
        "ops": [
            "Check dependency health and self-heal incident backlog.",
            "Verify ZVec shadow overlap and latency guardrails.",
            "Audit retry/circuit-breaker events and dead-letter queue.",
        ],
        "learning": [
            "Review top mistakes and draft one canary skill patch.",
            "Update source trust map with newly validated evidence.",
            "Write one distilled improvement note for tomorrow's execution.",
        ],
        "family": [
            "Prepare family-priority digest and upcoming commitments summary.",
            "Surface urgent home/life blockers and propose low-risk actions.",
        ],
    }


def _lane_token_estimate(lane: str) -> int:
    key = str(lane).strip().lower()
    if key == "revenue":
        return 6000
    if key == "ops":
        return 3500
    if key == "family":
        return 3000
    return 2500


def _default_route_for_lane(lane: str) -> str:
    key = str(lane).strip().lower()
    if key == "family":
        return "critical"
    if key == "learning":
        return "planning"
    if key == "revenue":
        return "mid"
    if key == "ops":
        return "cheap"
    return "cheap"


def _route_from_decision(requested: str, degrade_mode: str, route_ladder: List[str]) -> str:
    req = str(requested).strip().lower() or "cheap"
    if degrade_mode == "cheaper_route":
        return "cheap"
    if degrade_mode == "reduced_context_cache_first":
        return "cheap"
    if req in route_ladder:
        return req
    return route_ladder[0] if route_ladder else "cheap"


def _estimate_usd(route: str, estimated_tokens: int) -> float:
    cost_per_1k = {
        "cheap": 0.0015,
        "mid": 0.0030,
        "premium": 0.0080,
        "planning": 0.0100,
        "critical": 0.0200,
    }
    return round((estimated_tokens / 1000.0) * cost_per_1k.get(route, 0.002), 6)


def _enqueue_task(queue_store: NdjsonStore, payload: Dict[str, object], seen_keys: set[str]) -> bool:
    key = idempotency_key(payload)
    if key in seen_keys:
        return False
    task = dict(payload)
    task["idempotency_key"] = key
    queue_store.append(task)
    seen_keys.add(key)
    return True


def _replenish_queue(
    queue_store: NdjsonStore,
    utility_store: NdjsonStore,
    *,
    min_depth: int,
) -> int:
    current_items = queue_store.read()
    existing_keys = {str(item.get("idempotency_key", "")).strip() for item in current_items if item.get("idempotency_key")}
    pending_depth = _pending_task_depth(queue_store)
    if pending_depth >= min_depth:
        return 0

    needed = min_depth - pending_depth
    templates = _task_templates()
    created = 0
    ts = time.time()

    covered_domains = set()
    for row in utility_store.read():
        for skill in row.get("skills_used", []):
            covered_domains.add(str(skill).strip().lower())
    debt = skill_debt_queue(SKILL_DEBT_REQUIRED, covered_domains)

    lane_cycle: List[str] = ["family"] + (["revenue"] * 6) + (["ops"] * 2) + ["learning"]
    lane_index = 0
    task_index = 0

    while created < needed:
        lane = lane_cycle[lane_index % len(lane_cycle)]
        lane_index += 1
        body = templates[lane][task_index % len(templates[lane])]
        task_index += 1
        payload = {
            "task_id": f"auto_{int(ts)}_{created}",
            "created_at": ts,
            "lane": lane,
            "objective": body,
            "value_score": 0.82 if lane == "family" else (0.72 if lane == "revenue" else 0.58),
            "confidence": 0.70 if lane in {"family", "revenue"} else 0.64,
            "effort_min": 25 if lane == "revenue" else 15,
            "priority_score": 0.86 if lane == "family" else (0.71 if lane == "revenue" else 0.57),
            "status": "pending",
            "beneficiary": "family" if lane == "family" else "work",
            "route_hint": _default_route_for_lane(lane),
            "estimated_tokens": _lane_token_estimate(lane),
        }
        if _enqueue_task(queue_store, payload, existing_keys):
            created += 1

    for domain in debt:
        payload = {
            "task_id": f"skill_debt_{domain}_{int(ts)}",
            "created_at": ts,
            "lane": "learning",
            "objective": f"Close skill debt for domain: {domain}",
            "value_score": 0.64,
            "confidence": 0.61,
            "effort_min": 20,
            "priority_score": 0.63,
            "status": "pending",
            "beneficiary": "work",
            "route_hint": "cheap",
            "estimated_tokens": 2200,
        }
        _enqueue_task(queue_store, payload, existing_keys)

    return created


def _health_url_to_ready(url: str) -> str:
    if url.endswith("/health"):
        return url[:-7] + "/ready"
    return url.rstrip("/") + "/ready"


def _window_spend_today(rows: List[Dict[str, object]]) -> Dict[str, float]:
    today = _today_utc()
    tokens = 0
    usd = 0.0
    seen_today = False
    for row in rows:
        date = str(row.get("date", "")).strip()
        if date != today:
            continue
        seen_today = True
        # budget-usage rows store cumulative snapshots; take the latest/highest
        # instead of summing snapshots from every tick.
        tokens = max(tokens, _safe_int(row.get("tokens_used", 0), 0))
        usd = max(usd, _safe_float(row.get("usd_estimate", 0.0), 0.0))
    return {
        "tokens": float(tokens if seen_today else 0),
        "usd": round(usd if seen_today else 0.0, 6),
    }


def _is_critical_task(task: Dict[str, object], lane_priorities: Dict[str, int]) -> bool:
    lane = str(task.get("lane", "learning")).strip().lower()
    beneficiary = str(task.get("beneficiary", "work")).strip().lower()
    if beneficiary == "family":
        return True
    return _safe_int(lane_priorities.get(lane, 0), 0) >= 90


def _normalized_swarm_stages(raw: object) -> List[Dict[str, object]]:
    if not isinstance(raw, list):
        return []
    out: List[Dict[str, object]] = []
    for row in raw:
        if not isinstance(row, dict):
            continue
        name = str(row.get("name", "")).strip().lower()
        if not name:
            continue
        out.append(
            {
                "name": name,
                "max_agents": max(1, _safe_int(row.get("max_agents"), 1)),
                "min_queue_depth": max(0, _safe_int(row.get("min_queue_depth"), 0)),
            }
        )
    return sorted(out, key=lambda item: int(item["min_queue_depth"]))


def _select_swarm_stage(queue_depth: int, stages: List[Dict[str, object]]) -> Dict[str, object]:
    if not stages:
        return {"name": "stage_a", "max_agents": 10, "min_queue_depth": 0}
    chosen = stages[0]
    for stage in stages:
        if queue_depth >= int(stage["min_queue_depth"]):
            chosen = stage
        else:
            break
    return chosen


def _swarm_stage_index(stages: List[Dict[str, object]], stage_name: str) -> int:
    name = str(stage_name).strip().lower()
    for idx, stage in enumerate(stages):
        if str(stage.get("name", "")).strip().lower() == name:
            return idx
    return -1


def run_tick(base_path: Path, *, allow_mutations: bool) -> Dict[str, object]:
    state_path = base_path / "autonomy-state.json"
    registry = _load_json_yaml(base_path / "agent-registry.yaml")
    zvec_policy = _load_json_yaml(base_path / "zvec-policy.yaml")
    timeout_ms = int(zvec_policy.get("timeout_ms", DEFAULT_TIMEOUT_MS))
    state = _load_json_yaml(state_path)
    state.setdefault("quarantined_generals", [])

    objective_policy = _load_policy(
        base_path,
        "objective-policy.yaml",
        asdict(default_objective_policy()),
    )
    token_policy = _load_policy(
        base_path,
        "token-policy.yaml",
        asdict(default_token_policy()),
    )
    model_policy = _load_policy(
        base_path,
        "model-policy.yaml",
        asdict(default_model_policy()),
    )
    chrome_policy = _load_policy(
        base_path,
        "chrome-ai-policy.yaml",
        asdict(default_chrome_ai_policy()),
    )
    tool_routing = _load_policy(
        base_path,
        "tool-routing-policy.yaml",
        asdict(default_tool_routing_policy()),
    )
    retrieval_policy = _load_policy(
        base_path,
        "retrieval-policy.yaml",
        asdict(default_retrieval_policy()),
    )
    ensemble_policy = _load_policy(
        base_path,
        "ensemble-policy.yaml",
        asdict(default_ensemble_policy()),
    )
    swarm_policy = _load_policy(
        base_path,
        "swarm-policy.yaml",
        asdict(default_swarm_policy()),
    )
    cost_gates = _load_policy(
        base_path,
        "cost-gates.yaml",
        asdict(default_cost_gates_policy()),
    )
    web_browsing_policy = _load_policy(
        base_path,
        "web-browsing-policy.yaml",
        asdict(default_web_browsing_policy()),
    )

    queue_store = NdjsonStore(base_path / "task-queue.ndjson")
    heal_store = NdjsonStore(base_path / "self-heal-log.ndjson")
    utility_store = NdjsonStore(base_path / "skill-utility.ndjson")
    dead_letter = NdjsonStore(base_path / "dead-letter.ndjson")
    decision_store = NdjsonStore(base_path / "decision-ledger.ndjson")
    budget_store = NdjsonStore(base_path / "budget-usage.ndjson")
    ops_store = NdjsonStore(base_path / "agent-ops-log.ndjson")
    route_eval_store = NdjsonStore(base_path / "route-eval.ndjson")
    retrieval_eval_store = NdjsonStore(base_path / "retrieval-eval.ndjson")
    chrome_health_store = NdjsonStore(base_path / "chrome-ai-health.ndjson")
    ensemble_store = NdjsonStore(base_path / "ensemble-ledger.ndjson")
    swarm_store = NdjsonStore(base_path / "swarm-ledger.ndjson")

    unhealthy: List[str] = []
    recovered: List[str] = []
    agents_health_checked = 0
    agents_skipped_health = 0
    agents = list(registry.get("agents", []))
    for agent in agents:
        general = str(agent.get("general", "unknown"))
        if not bool(agent.get("health_check_enabled", False)):
            agents_skipped_health += 1
            ops_store.append(
                {
                    "ts_unix": time.time(),
                    "agent_id": str(agent.get("agent_id", f"woo-{general}")),
                    "task_id": f"heartbeat_{general}",
                    "action": "health_check",
                    "result": "skipped_by_policy",
                    "retry_count": 0,
                    "error_class": "none",
                }
            )
            continue

        agents_health_checked += 1
        health_url = str(agent.get("health_endpoint", "")).strip()
        if not health_url:
            unhealthy.append(general)
            ops_store.append(
                {
                    "ts_unix": time.time(),
                    "agent_id": str(agent.get("agent_id", f"woo-{general}")),
                    "task_id": f"heartbeat_{general}",
                    "action": "health_check",
                    "result": "missing_health_endpoint",
                    "retry_count": 0,
                    "error_class": "config_error",
                }
            )
            continue

        health = _probe(health_url, timeout_ms)
        ready = _probe(_health_url_to_ready(health_url), timeout_ms)
        if health.get("ok") and ready.get("ok"):
            ops_store.append(
                {
                    "ts_unix": time.time(),
                    "agent_id": str(agent.get("agent_id", f"woo-{general}")),
                    "task_id": f"heartbeat_{general}",
                    "action": "health_check",
                    "result": "healthy",
                    "retry_count": 0,
                    "error_class": "none",
                }
            )
            continue

        unhealthy.append(general)
        recovered_stage: int | None = None

        time.sleep(0.2)
        retry = _probe(health_url, timeout_ms)
        retry_ready = _probe(_health_url_to_ready(health_url), timeout_ms)
        if retry.get("ok") and retry_ready.get("ok"):
            recovered_stage = 1
        else:
            restart_cmd = str(agent.get("restart_command", "")).strip()
            rollback_cmd = str(agent.get("rollback_command", "")).strip()
            if allow_mutations and restart_cmd:
                if _run_command(restart_cmd):
                    post_restart = _probe(health_url, timeout_ms)
                    post_restart_ready = _probe(_health_url_to_ready(health_url), timeout_ms)
                    if post_restart.get("ok") and post_restart_ready.get("ok"):
                        recovered_stage = 2
            if recovered_stage is None and allow_mutations and rollback_cmd:
                if _run_command(rollback_cmd):
                    post_rollback = _probe(health_url, timeout_ms)
                    post_rollback_ready = _probe(_health_url_to_ready(health_url), timeout_ms)
                    if post_rollback.get("ok") and post_rollback_ready.get("ok"):
                        recovered_stage = 3

        signal = SelfHealIncidentSignal(
            incident_id=f"{general}_{int(time.time())}",
            component=general,
            recovered_stage=recovered_stage,
            rollback_version=str(agent.get("rollback_version", "")).strip() or None,
            reroute_target=str(agent.get("backup_general", "")).strip() or None,
        )
        actions = run_self_heal_chain(signal)
        for action in actions:
            heal_store.append(
                {
                    "incident_id": action.incident_id,
                    "component": action.component,
                    "stage_reached": action.stage_reached,
                    "action_taken": action.action_taken,
                    "result": action.result,
                    "rollback_version": action.rollback_version,
                    "reroute_target": action.reroute_target,
                    "ts_unix": action.ts_unix,
                }
            )

        if recovered_stage is not None:
            recovered.append(general)
            state["quarantined_generals"] = [g for g in state["quarantined_generals"] if g != general]
        else:
            if general not in state["quarantined_generals"]:
                state["quarantined_generals"].append(general)
            dead_letter.append(
                {
                    "task_id": f"heal_{general}_{int(time.time())}",
                    "reason": "component_unhealthy_after_self_heal_chain",
                    "component": general,
                    "ts_unix": time.time(),
                }
            )

    min_depth = int(state.get("min_queue_depth", DEFAULT_MIN_QUEUE_DEPTH))
    created_tasks = _replenish_queue(queue_store, utility_store, min_depth=min_depth)
    queue_depth = _pending_task_depth(queue_store)

    today_window = _window_spend_today(budget_store.read())
    tokens_used_today = int(today_window["tokens"])
    usd_used_today = float(today_window["usd"])
    blocked_tasks = 0
    decisions_written = 0
    degrade_events = 0
    ensemble_records_written = 0

    model_policy_obj = ModelPolicy(**model_policy)
    token_policy_obj = TokenPolicy(**token_policy)
    hard_daily_usd_cap = _safe_float(cost_gates.get("daily_budget_usd"), token_policy_obj.daily_budget_usd)
    hard_per_task_cap = _safe_int(cost_gates.get("per_task_cap"), token_policy_obj.per_task_cap_tokens)
    token_policy_obj = TokenPolicy(
        daily_budget_tokens=token_policy_obj.daily_budget_tokens,
        daily_budget_usd=min(token_policy_obj.daily_budget_usd, max(0.0, hard_daily_usd_cap)),
        per_task_cap_tokens=min(token_policy_obj.per_task_cap_tokens, max(1, hard_per_task_cap)),
        reserve_pct=token_policy_obj.reserve_pct,
        degrade_modes=dict(token_policy_obj.degrade_modes),
    )
    lane_priorities = objective_policy.get("lane_priorities", {})
    route_ladder = [
        str(item).strip().lower()
        for item in model_policy.get("route_ladder", ["cheap", "mid", "premium", "planning", "critical"])
        if str(item).strip()
    ]

    existing_decision_keys = {
        str(row.get("decision_key", "")).strip()
        for row in decision_store.read()
        if str(row.get("date", "")).strip() == _today_utc() and str(row.get("decision_key", "")).strip()
    }

    pending_tasks = [
        row for row in queue_store.read() if str(row.get("status", "pending")).strip().lower() in {"pending", "queued", "in_progress"}
    ]
    for task in pending_tasks[:20]:
        task_id = str(task.get("task_id", "unknown"))
        decision_key = idempotency_key({"task_id": task_id, "date": _today_utc()})
        if decision_key in existing_decision_keys:
            continue

        lane = str(task.get("lane", "learning")).strip().lower()
        estimated_tokens = _safe_int(task.get("estimated_tokens"), _lane_token_estimate(lane))
        requested_route = str(task.get("route_hint", _default_route_for_lane(lane))).strip().lower()
        critical = _is_critical_task(task, lane_priorities if isinstance(lane_priorities, dict) else {})
        if critical:
            requested_route = "critical"
        elif lane == "learning":
            requested_route = "planning"
        elif lane == "ops":
            requested_route = "cheap"

        decision = budget_decision(
            tokens_used_today=tokens_used_today,
            usd_used_today=usd_used_today,
            estimated_tokens=estimated_tokens,
            token_policy=token_policy_obj,
            is_critical=critical,
        )
        if decision.degrade_mode != "normal":
            degrade_events += 1

        route = _route_from_decision(requested_route, decision.degrade_mode, route_ladder)
        disagreement = abs(_safe_float(task.get("value_score"), 0.0) - _safe_float(task.get("confidence"), 0.0))
        merge_reason = "critic_consensus"
        if disagreement >= _safe_float(ensemble_policy.get("disagreement_threshold"), 0.35):
            escalation_route = str(ensemble_policy.get("escalation_route", "premium")).strip().lower()
            if escalation_route in route_ladder:
                route = escalation_route
                merge_reason = "critic_disagreement_escalated"
            else:
                merge_reason = "critic_disagreement_route_unavailable"
        selected_model = model_for_route(route, model_policy_obj)
        if selected_model == "none":
            blocked_tasks += 1
            route = "cheap"
            selected_model = "none"

        est_usd = _estimate_usd(route, estimated_tokens)
        if decision.allowed and selected_model != "none":
            tokens_used_today += estimated_tokens
            usd_used_today = round(usd_used_today + est_usd, 6)
        else:
            blocked_tasks += 1

        decision_store.append(
            {
                "ts_unix": time.time(),
                "date": _today_utc(),
                "decision_key": decision_key,
                "decision_id": idempotency_key({"task_id": task_id, "route": route, "model": selected_model}),
                "task_id": task_id,
                "route": route,
                "model": selected_model,
                "expected_value": _safe_float(task.get("value_score"), 0.0),
                "token_estimate": estimated_tokens,
                "actual_tokens": estimated_tokens if decision.allowed else 0,
                "latency_ms": 0.0,
                "outcome_score": None,
                "status": "planned" if decision.allowed else "budget_blocked",
                "degrade_mode": decision.degrade_mode,
                "reason": decision.reason,
                "lane": lane,
            }
        )
        ensemble_store.append(
            {
                "ts_unix": time.time(),
                "date": _today_utc(),
                "task_id": task_id,
                "planner_outputs": [
                    str(task.get("objective", ""))[:200],
                    requested_route,
                    route,
                ],
                "critic_scores": [
                    round(_safe_float(task.get("confidence"), 0.0), 4),
                    round(_safe_float(task.get("value_score"), 0.0), 4),
                    round(1.0 - min(1.0, disagreement), 4),
                ],
                "winner": route,
                "merge_reason": merge_reason,
                "latency_ms": 0.0,
                "planner_model": str(ensemble_policy.get("planner_model", "qwen3-planner")),
                "critic_model": str(ensemble_policy.get("critic_model", "qwen3-critic")),
                "synth_model": str(ensemble_policy.get("synth_model", "qwen3-synthesizer")),
            }
        )
        ensemble_records_written += 1
        route_eval_store.append(
            {
                "ts_unix": time.time(),
                "date": _today_utc(),
                "task_id": task_id,
                "lane": lane,
                "requested_route": requested_route,
                "selected_route": route,
                "model": selected_model,
                "allowed": decision.allowed and selected_model != "none",
                "reason": decision.reason,
            }
        )
        decisions_written += 1
        existing_decision_keys.add(decision_key)

    stage_rows = _normalized_swarm_stages(swarm_policy.get("ramp_stages"))
    selected_stage = _select_swarm_stage(queue_depth, stage_rows)
    previous_stage = str(state.get("swarm_stage", "")).strip().lower()
    previous_idx = _swarm_stage_index(stage_rows, previous_stage)
    selected_idx = _swarm_stage_index(stage_rows, str(selected_stage.get("name", "stage_a")))
    decisions_total = max(1, decisions_written)
    if decisions_written == 0:
        success_rate = 1.0 if blocked_tasks == 0 else 0.0
    else:
        success_rate = max(0.0, min(1.0, float(decisions_written - blocked_tasks) / float(decisions_total)))
    error_rate = max(0.0, 1.0 - success_rate)
    spawn_gates = swarm_policy.get("spawn_gates", {})
    rollback_gates = swarm_policy.get("rollback_gates", {})
    min_success_rate_for_scale = _safe_float(
        spawn_gates.get("min_success_rate") if isinstance(spawn_gates, dict) else 0.97,
        0.97,
    )
    max_error_rate_for_scale = _safe_float(
        rollback_gates.get("max_error_rate") if isinstance(rollback_gates, dict) else 0.05,
        0.05,
    )
    min_soak_ticks = max(
        1,
        _safe_int(
            spawn_gates.get("min_soak_ticks") if isinstance(spawn_gates, dict) else 6,
            6,
        ),
    )

    stable_now = len(unhealthy) == 0 and blocked_tasks == 0 and success_rate >= min_success_rate_for_scale
    stable_now = stable_now and error_rate <= max_error_rate_for_scale
    stable_ticks = _safe_int(state.get("swarm_stable_ticks"), 0)
    stable_ticks = stable_ticks + 1 if stable_now else 0

    effective_stage = selected_stage
    stage_escalation_allowed = selected_idx > previous_idx >= 0 and stable_ticks >= min_soak_ticks
    if previous_idx >= 0:
        if selected_idx > previous_idx:
            if stage_escalation_allowed:
                next_idx = min(previous_idx + 1, selected_idx)
                effective_stage = stage_rows[next_idx]
            else:
                effective_stage = stage_rows[previous_idx]
        elif selected_idx < previous_idx:
            effective_stage = selected_stage

    effective_idx = _swarm_stage_index(stage_rows, str(effective_stage.get("name", "stage_a")))
    stage_escalated = effective_idx > previous_idx >= 0

    configured_cap = max(1, _safe_int(swarm_policy.get("max_agents"), DEFAULT_ABSOLUTE_SWARM_CAP))
    hard_cap = min(configured_cap, DEFAULT_ABSOLUTE_SWARM_CAP)
    spawn_count = min(
        max(1, int(effective_stage.get("max_agents", 10))),
        max(1, queue_depth),
        hard_cap,
    )
    swarm_store.append(
        {
            "ts_unix": time.time(),
            "date": _today_utc(),
            "task_id": f"swarm_tick_{int(time.time())}",
            "spawn_count": spawn_count,
            "stage": str(effective_stage.get("name", "stage_a")),
            "success_rate": round(success_rate, 4),
            "error_rate": round(error_rate, 4),
            "token_spend": tokens_used_today,
            "escalated": stage_escalated,
            "escalation_allowed": stage_escalation_allowed,
            "stable_ticks": stable_ticks,
            "queue_depth": queue_depth,
        }
    )

    budget_store.append(
        {
            "ts_unix": time.time(),
            "date": _today_utc(),
            "window": "daily",
            "tokens_used": tokens_used_today,
            "usd_estimate": round(usd_used_today, 6),
            "blocked_tasks": blocked_tasks,
            "degrade_mode": "active" if degrade_events > 0 else "normal",
            "hard_daily_usd_cap": round(token_policy_obj.daily_budget_usd, 6),
            "hard_per_task_cap_tokens": token_policy_obj.per_task_cap_tokens,
        }
    )

    retrieval_eval_store.append(
        {
            "ts_unix": time.time(),
            "date": _today_utc(),
            "mode": "hourly_heartbeat",
            "primary": retrieval_policy.get("primary", "sqlite"),
            "shadow": retrieval_policy.get("shadow", "zvec"),
            "reasoning_lane": retrieval_policy.get("reasoning_lane", "pageindex"),
            "overlap": None,
            "citation_score": None,
        }
    )

    chrome_health_store.append(
        {
            "ts_unix": time.time(),
            "date": _today_utc(),
            "status": "policy_loaded",
            "prompt_enabled": bool(chrome_policy.get("use_prompt_api", True)),
            "writer_enabled": bool(chrome_policy.get("use_writer_api", True)),
            "rewriter_enabled": bool(chrome_policy.get("use_rewriter_api", True)),
            "proofreader_enabled": bool(chrome_policy.get("use_proofreader_api", True)),
            "summarizer_enabled": bool(chrome_policy.get("use_summarizer_api", True)),
            "webnn_preferred": bool(chrome_policy.get("use_webnn_if_available", True)),
            "fallback_model": str(chrome_policy.get("fallback_model", "qwen3:8b")),
            "tool_route_desk": str(tool_routing.get("desk_tool", "opencrabs")),
            "tool_route_background": str(tool_routing.get("background_tool", "openclaw")),
            "web_browsing_primary": str((web_browsing_policy.get("provider_priority", ["google_tier1"])[0])),
            "web_browsing_webmcp_enabled": bool(web_browsing_policy.get("webmcp_enabled", True)),
            "web_browsing_brave_enabled": bool(web_browsing_policy.get("brave_enabled", True)),
            "ensemble_enabled": True,
            "swarm_stage": str(effective_stage.get("name", "stage_a")),
            "google_tier1_key_file_present": Path(
                str(web_browsing_policy.get("google_tier1_key_file", "/data/.openclaw/secrets/google_tier1_api_key"))
            ).exists(),
            "brave_key_file_present": Path(
                str(web_browsing_policy.get("brave_key_file", "/data/.openclaw/secrets/brave_api_key"))
            ).exists(),
        }
    )

    state["queue_depth"] = queue_depth
    state["last_runs"] = state.get("last_runs", {})
    state["last_runs"]["hourly_control_loop"] = time.time()
    state["tokens_spend_today"] = tokens_used_today
    state["budget_spend_today_usd"] = round(usd_used_today, 6)
    state["swarm_stage"] = str(effective_stage.get("name", "stage_a"))
    state["swarm_stable_ticks"] = stable_ticks
    state_path.write_text(json.dumps(state, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    summary = {
        "ok": len(unhealthy) == 0,
        "agents_total": len(agents),
        "agents_health_checked": agents_health_checked,
        "agents_skipped_health": agents_skipped_health,
        "agents_unhealthy": sorted(unhealthy),
        "agents_recovered": sorted(recovered),
        "queue_depth": queue_depth,
        "created_tasks": created_tasks,
        "blocked_tasks": blocked_tasks,
        "decisions_written": decisions_written,
        "ensemble_records_written": ensemble_records_written,
        "swarm_stage": str(effective_stage.get("name", "stage_a")),
        "swarm_spawn_cap": spawn_count,
        "swarm_hard_cap": hard_cap,
        "swarm_stable_ticks": stable_ticks,
        "swarm_escalation_allowed": stage_escalation_allowed,
        "tokens_spend_today": tokens_used_today,
        "budget_spend_today_usd": round(usd_used_today, 6),
        "quarantined_generals": sorted(set(state.get("quarantined_generals", []))),
        "allow_mutations": allow_mutations,
    }
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Run one Woo hive hourly control-loop tick.")
    parser.add_argument(
        "--base-path",
        default="/data/.openclaw/workspace-sentinel",
        help="Path to workspace-sentinel runtime files.",
    )
    parser.add_argument(
        "--allow-mutations",
        action="store_true",
        help="Allow restart/rollback command execution when configured.",
    )
    args = parser.parse_args()
    summary = run_tick(Path(args.base_path), allow_mutations=bool(args.allow_mutations))
    print(json.dumps(summary, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
