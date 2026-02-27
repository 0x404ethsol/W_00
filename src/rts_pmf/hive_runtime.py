from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from enum import IntEnum
from pathlib import Path
from time import time
from typing import Dict, Iterable, List, Sequence


GENERAL_CAPTAIN_POOL: Dict[str, List[str]] = {
    "igris": ["koda", "veritas", "sura", "lex"],
    "beru": ["zol", "vex", "malak", "nura"],
    "tusk": ["aura", "mora", "rhye", "plex"],
    "bellion": ["dax", "frey", "cadis", "aris"],
    "reia": ["echo", "viral", "siren", "vogue"],
    "iron": ["lunk", "borg", "gor", "zod"],
    "tank": ["vann", "draco", "cyrus", "kyro"],
    "greed": ["loot", "finn", "skip", "midas"],
    "kaisel": ["swift", "jet", "aero", "bolt"],
}

GENERAL_DOMAIN: Dict[str, str] = {
    "igris": "code_architecture",
    "beru": "source_validation_research",
    "tusk": "workflow_automation",
    "bellion": "pmf_strategy",
    "reia": "marketing_ai_influencer_storyboarding_humanizer",
    "iron": "qa_reliability",
    "tank": "infra_security_health",
    "greed": "crypto_social_prediction_analytics",
    "kaisel": "mobile_app_builder",
}

GENERAL_BACKUP: Dict[str, str] = {
    "igris": "iron",
    "beru": "bellion",
    "tusk": "tank",
    "bellion": "beru",
    "reia": "kaisel",
    "iron": "igris",
    "tank": "iron",
    "greed": "beru",
    "kaisel": "igris",
}

HOT_GENERALS = {"igris", "beru", "tank", "greed"}

MAIN_WOO_PROFILE: Dict[str, str] = {
    "name": "Woo",
    "rank": "GOD_LEVEL_S_RANK_MASTER_VIRTUOSO",
    "title": "agent_orchestrator_of_all_agent_orchestrators",
    "authority": "sovereign",
    "control_model": "main_woo_global_override",
}


@dataclass(frozen=True)
class AgentRecord:
    agent_id: str
    general: str
    mode: str
    domain: str
    backup_general: str
    health_endpoint: str
    execution_mode: str
    health_check_enabled: bool
    health_check_scope: str
    captain_pool: List[str]
    rank: str
    title: str
    orchestration_scope: str


@dataclass(frozen=True)
class SummonPolicy:
    domain_lock: bool
    max_depth: int
    max_parallel: int
    override_authority: str
    quarantine_rules: Dict[str, object]


@dataclass(frozen=True)
class MemoryPolicy:
    obsidian_authoritative: bool
    letta_role: str
    promotion_gate: str
    citation_required: bool
    retention_windows: Dict[str, int]


@dataclass(frozen=True)
class ZVecPolicy:
    traffic_mode: str
    shadow_ratio: float
    canary_ratio: float
    timeout_ms: int
    fail_open: bool
    overlap_threshold: float
    max_primary_p95_regression_pct: float


@dataclass(frozen=True)
class ObjectivePolicy:
    weights: Dict[str, float]
    lane_priorities: Dict[str, int]
    risk_penalty: float
    min_confidence: float


@dataclass(frozen=True)
class TokenPolicy:
    daily_budget_tokens: int
    daily_budget_usd: float
    per_task_cap_tokens: int
    reserve_pct: float
    degrade_modes: Dict[str, str]


@dataclass(frozen=True)
class ModelPolicy:
    allowlist: List[str]
    denylist: List[str]
    route_ladder: List[str]
    critical_routes: List[str]
    gemini_15_block: bool
    route_models: Dict[str, str]


@dataclass(frozen=True)
class ChromeAiPolicy:
    use_prompt_api: bool
    use_writer_api: bool
    use_rewriter_api: bool
    use_proofreader_api: bool
    use_summarizer_api: bool
    use_webnn_if_available: bool
    fallback_model: str


@dataclass(frozen=True)
class ToolRoutingPolicy:
    desk_tool: str
    background_tool: str
    failover_order: List[str]
    timeout_ms: int


@dataclass(frozen=True)
class SourceTierPolicy:
    tiers: Dict[str, int]
    max_age_days: Dict[str, int]
    citation_required_for_critical: bool
    promotion_rules: Dict[str, object]


@dataclass(frozen=True)
class RetrievalPolicy:
    primary: str
    shadow: str
    reasoning_lane: str
    promotion_thresholds: Dict[str, float]


@dataclass(frozen=True)
class EnsemblePolicy:
    planner_model: str
    critic_model: str
    synth_model: str
    quorum_rules: Dict[str, object]
    disagreement_threshold: float
    escalation_route: str


@dataclass(frozen=True)
class SwarmPolicy:
    ramp_stages: List[Dict[str, object]]
    max_agents: int
    spawn_gates: Dict[str, float]
    rollback_gates: Dict[str, float]


@dataclass(frozen=True)
class CostGatesPolicy:
    daily_budget_usd: float
    per_task_cap: int
    critical_override_rules: Dict[str, object]


@dataclass(frozen=True)
class WebBrowsingPolicy:
    google_tier1_enabled: bool
    google_tier1_key_file: str
    brave_enabled: bool
    brave_key_file: str
    webmcp_enabled: bool
    provider_priority: List[str]
    fallback_providers: List[str]
    allowed_domains: List[str]


@dataclass(frozen=True)
class BudgetDecision:
    allowed: bool
    degrade_mode: str
    reason: str
    estimated_tokens: int


@dataclass(frozen=True)
class SkillUtilityRecord:
    task_id: str
    general: str
    skills_used: List[str]
    outcome_score: float
    latency_ms: float
    error_flag: bool
    patch_candidate: bool
    ts_unix: float


@dataclass(frozen=True)
class ZVecShadowSample:
    overlap_ratio: float
    latency_delta_ms: float
    citation_quality_delta: float
    p95_regression_pct: float


class RepairStage(IntEnum):
    RETRY = 1
    RESTART = 2
    ROLLBACK = 3
    QUARANTINE_REROUTE = 4
    REFLECT_PATCH = 5


@dataclass(frozen=True)
class SelfHealAction:
    incident_id: str
    component: str
    stage_reached: int
    action_taken: str
    result: str
    rollback_version: str | None
    reroute_target: str | None
    ts_unix: float


def default_agent_registry() -> List[AgentRecord]:
    records: List[AgentRecord] = []
    for general in sorted(GENERAL_CAPTAIN_POOL.keys()):
        records.append(
            AgentRecord(
                agent_id=f"woo-{general}",
                general=general,
                mode="hot" if general in HOT_GENERALS else "cold",
                domain=GENERAL_DOMAIN[general],
                backup_general=GENERAL_BACKUP[general],
                health_endpoint="",
                execution_mode="virtual",
                health_check_enabled=False,
                health_check_scope="none",
                captain_pool=list(GENERAL_CAPTAIN_POOL[general]),
                rank="S_RANK_MASTER_ORCHESTRATOR",
                title=f"{general}_general_orchestrator",
                orchestration_scope="domain_scoped_with_domain_lock",
            )
        )
    return records


def default_summon_policy() -> SummonPolicy:
    return SummonPolicy(
        domain_lock=True,
        max_depth=2,
        max_parallel=3,
        override_authority="woo",
        quarantine_rules={
            "error_rate_threshold": 0.15,
            "consecutive_failures": 3,
            "cooldown_minutes": 30,
        },
    )


def default_memory_policy() -> MemoryPolicy:
    return MemoryPolicy(
        obsidian_authoritative=True,
        letta_role="advisory_coprocessor",
        promotion_gate="main_woo_validation",
        citation_required=True,
        retention_windows={
            "per_general_ephemeral_hours": 48,
            "shared_reliability_days": 30,
            "decision_ledger_days": 3650,
        },
    )


def default_zvec_policy() -> ZVecPolicy:
    return ZVecPolicy(
        traffic_mode="shadow_canary",
        shadow_ratio=1.0,
        canary_ratio=0.1,
        timeout_ms=1500,
        fail_open=True,
        overlap_threshold=0.85,
        max_primary_p95_regression_pct=10.0,
    )


def default_objective_policy() -> ObjectivePolicy:
    return ObjectivePolicy(
        weights={
            "quality_weight": 0.30,
            "family_weight": 0.30,
            "profit_weight": 0.20,
            "cost_weight": 0.10,
            "risk_weight": 0.10,
        },
        lane_priorities={
            "family": 100,
            "revenue": 80,
            "ops": 70,
            "learning": 60,
        },
        risk_penalty=0.25,
        min_confidence=0.60,
    )


def default_token_policy() -> TokenPolicy:
    return TokenPolicy(
        daily_budget_tokens=1_500_000,
        daily_budget_usd=100.0,
        per_task_cap_tokens=30_000,
        reserve_pct=0.15,
        degrade_modes={
            "A": "cheaper_route",
            "B": "reduced_context_cache_first",
            "C": "queue_non_critical",
            "D": "critical_accuracy_override",
        },
    )


def default_model_policy() -> ModelPolicy:
    return ModelPolicy(
        allowlist=[
            "owen3",
            "qwen3:8b",
            "qwen3-planner",
            "qwen3-critic",
            "qwen3-synthesizer",
            "gemini-2.5-flash",
            "gemini 2.5 flash",
            "codex-5.3",
            "codex 5.3",
            "claude-sonnet-4.6",
            "sonnet 4.6",
            "claude-opus-4.6",
            "opus 4.6",
        ],
        denylist=[
            "gemini-1.5-pro",
            "gemini 1.5 pro",
            "gemini-1.5",
        ],
        route_ladder=["cheap", "mid", "premium", "planning", "critical"],
        critical_routes=["critical"],
        gemini_15_block=True,
        route_models={
            "cheap": "owen3",
            "mid": "gemini-2.5-flash",
            "premium": "codex-5.3",
            "planning": "claude-sonnet-4.6",
            "critical": "claude-opus-4.6",
        },
    )


def default_chrome_ai_policy() -> ChromeAiPolicy:
    return ChromeAiPolicy(
        use_prompt_api=True,
        use_writer_api=True,
        use_rewriter_api=True,
        use_proofreader_api=True,
        use_summarizer_api=True,
        use_webnn_if_available=True,
        fallback_model="qwen3:8b",
    )


def default_tool_routing_policy() -> ToolRoutingPolicy:
    return ToolRoutingPolicy(
        desk_tool="opencrabs",
        background_tool="openclaw",
        failover_order=["openclaw", "opencrabs"],
        timeout_ms=1500,
    )


def default_source_tier_policy() -> SourceTierPolicy:
    return SourceTierPolicy(
        tiers={"tier_0_official": 100, "tier_1_primary": 90, "tier_2_secondary": 60, "tier_3_untrusted": 10},
        max_age_days={"tier_0_official": 365, "tier_1_primary": 180, "tier_2_secondary": 60, "tier_3_untrusted": 7},
        citation_required_for_critical=True,
        promotion_rules={
            "min_source_tier_for_critical": "tier_1_primary",
            "require_two_sources_for_market_claims": True,
            "web_browsing_provider_priority": ["google_tier1", "webmcp", "exa", "brave"],
        },
    )


def default_retrieval_policy() -> RetrievalPolicy:
    return RetrievalPolicy(
        primary="sqlite",
        shadow="zvec",
        reasoning_lane="pageindex",
        promotion_thresholds={
            "overlap_top_k_10": 0.85,
            "citation_quality_delta_min": 0.0,
            "max_p95_regression_pct": 10.0,
        },
    )


def default_ensemble_policy() -> EnsemblePolicy:
    return EnsemblePolicy(
        planner_model="qwen3-planner",
        critic_model="qwen3-critic",
        synth_model="qwen3-synthesizer",
        quorum_rules={
            "mode": "2_of_3",
            "require_critic_gate": True,
            "allow_tie_breaker": True,
        },
        disagreement_threshold=0.35,
        escalation_route="premium",
    )


def default_swarm_policy() -> SwarmPolicy:
    return SwarmPolicy(
        ramp_stages=[
            {"name": "stage_a", "max_agents": 10, "min_queue_depth": 0},
            {"name": "stage_b", "max_agents": 20, "min_queue_depth": 24},
            {"name": "stage_c", "max_agents": 30, "min_queue_depth": 48},
        ],
        max_agents=30,
        spawn_gates={
            "min_success_rate": 0.98,
            "max_p95_latency_ms": 3000.0,
            "max_cost_per_success_usd": 0.07,
            "min_soak_ticks": 12.0,
        },
        rollback_gates={
            "min_success_rate": 0.92,
            "max_error_rate": 0.05,
            "max_p95_latency_ms": 4500.0,
        },
    )


def default_cost_gates_policy() -> CostGatesPolicy:
    return CostGatesPolicy(
        daily_budget_usd=100.0,
        per_task_cap=30000,
        critical_override_rules={
            "allow_family_lane": True,
            "allow_critical_route_override": True,
            "require_reason_code": True,
        },
    )


def default_web_browsing_policy() -> WebBrowsingPolicy:
    return WebBrowsingPolicy(
        google_tier1_enabled=True,
        google_tier1_key_file="/data/.openclaw/secrets/google_tier1_api_key",
        brave_enabled=True,
        brave_key_file="/data/.openclaw/secrets/brave_api_key",
        webmcp_enabled=True,
        provider_priority=["google_tier1", "webmcp", "exa", "brave"],
        fallback_providers=["webmcp", "exa", "brave"],
        allowed_domains=[
            "developer.chrome.com",
            "docs.openclaw.ai",
            "github.com",
            "docs.letta.com",
            "zvec.org",
            "readthedocs.io",
        ],
    )


def validate_agent_registry(records: Sequence[AgentRecord]) -> List[str]:
    issues: List[str] = []
    by_general = {r.general: r for r in records}

    if len(by_general) != 9:
        issues.append("registry_must_define_exactly_9_generals")

    for general in GENERAL_CAPTAIN_POOL:
        if general not in by_general:
            issues.append(f"missing_general:{general}")
            continue
        row = by_general[general]
        if row.backup_general == general:
            issues.append(f"backup_cannot_self_reference:{general}")
        if row.mode not in {"hot", "cold"}:
            issues.append(f"invalid_mode:{general}:{row.mode}")
        if sorted(row.captain_pool) != sorted(GENERAL_CAPTAIN_POOL[general]):
            issues.append(f"captain_pool_mismatch:{general}")

    return issues


def can_summon_captain(
    general: str,
    captain: str,
    policy: SummonPolicy,
    *,
    override_authority: str | None = None,
    depth: int = 1,
) -> bool:
    if depth > policy.max_depth:
        return False

    if not policy.domain_lock:
        return captain in {c for pool in GENERAL_CAPTAIN_POOL.values() for c in pool}

    aligned = captain in GENERAL_CAPTAIN_POOL.get(general, [])
    if aligned:
        return True

    return override_authority == policy.override_authority


def can_promote_critical_claim(citation_ids: Sequence[str]) -> bool:
    return len([item for item in citation_ids if str(item).strip()]) > 0


def should_expand_zvec_canary(sample: ZVecShadowSample, policy: ZVecPolicy) -> bool:
    if sample.overlap_ratio < policy.overlap_threshold:
        return False
    if sample.p95_regression_pct > policy.max_primary_p95_regression_pct:
        return False
    if sample.citation_quality_delta < 0.0:
        return False
    return True


def should_promote_skill_patch(
    canary_pass_rate: float,
    sample_size: int,
    threshold: float = 0.90,
    min_samples: int = 10,
) -> bool:
    return sample_size >= min_samples and canary_pass_rate >= threshold


def is_model_allowed(model_name: str, policy: ModelPolicy) -> bool:
    normalized = str(model_name).strip().lower()
    if not normalized:
        return False
    if policy.gemini_15_block and ("gemini-1.5" in normalized or "gemini 1.5" in normalized):
        return False
    for blocked in policy.denylist:
        entry = str(blocked).strip().lower()
        if entry and entry in normalized:
            return False
    if not policy.allowlist:
        return True
    allowlist = {str(item).strip().lower() for item in policy.allowlist if str(item).strip()}
    return normalized in allowlist


def model_for_route(route: str, policy: ModelPolicy) -> str:
    route_key = str(route).strip().lower()
    model = str(policy.route_models.get(route_key, "")).strip()
    if model and is_model_allowed(model, policy):
        return model
    for ladder_route in policy.route_ladder:
        candidate = str(policy.route_models.get(ladder_route, "")).strip()
        if candidate and is_model_allowed(candidate, policy):
            return candidate
    return "none"


def budget_decision(
    *,
    tokens_used_today: int,
    usd_used_today: float,
    estimated_tokens: int,
    token_policy: TokenPolicy,
    is_critical: bool,
) -> BudgetDecision:
    capped_estimate = max(0, int(estimated_tokens))
    if capped_estimate > token_policy.per_task_cap_tokens and not is_critical:
        return BudgetDecision(
            allowed=False,
            degrade_mode=token_policy.degrade_modes.get("C", "queue_non_critical"),
            reason="per_task_token_cap_exceeded",
            estimated_tokens=capped_estimate,
        )

    effective_token_budget = int(token_policy.daily_budget_tokens * max(0.0, 1.0 - token_policy.reserve_pct))
    effective_usd_budget = float(token_policy.daily_budget_usd) * max(0.0, 1.0 - token_policy.reserve_pct)
    projected_tokens = int(tokens_used_today) + capped_estimate
    projected_usd = float(usd_used_today)

    if projected_tokens > effective_token_budget or projected_usd > effective_usd_budget:
        if is_critical:
            return BudgetDecision(
                allowed=True,
                degrade_mode=token_policy.degrade_modes.get("D", "critical_accuracy_override"),
                reason="critical_task_budget_override",
                estimated_tokens=capped_estimate,
            )
        return BudgetDecision(
            allowed=False,
            degrade_mode=token_policy.degrade_modes.get("C", "queue_non_critical"),
            reason="daily_budget_guard",
            estimated_tokens=capped_estimate,
        )

    return BudgetDecision(
        allowed=True,
        degrade_mode="normal",
        reason="within_budget",
        estimated_tokens=capped_estimate,
    )


class SkillUtilityGraph:
    def __init__(self) -> None:
        self._records: List[SkillUtilityRecord] = []

    def add(self, record: SkillUtilityRecord) -> None:
        self._records.append(record)

    def records(self) -> List[SkillUtilityRecord]:
        return list(self._records)

    def summary_by_skill(self) -> Dict[str, Dict[str, float]]:
        stats: Dict[str, Dict[str, float]] = {}
        for rec in self._records:
            for skill in rec.skills_used:
                row = stats.setdefault(
                    skill,
                    {
                        "count": 0.0,
                        "outcome_total": 0.0,
                        "latency_total": 0.0,
                        "error_count": 0.0,
                        "patch_candidate_count": 0.0,
                    },
                )
                row["count"] += 1
                row["outcome_total"] += rec.outcome_score
                row["latency_total"] += rec.latency_ms
                if rec.error_flag:
                    row["error_count"] += 1
                if rec.patch_candidate:
                    row["patch_candidate_count"] += 1

        for row in stats.values():
            count = max(1.0, row["count"])
            row["avg_outcome"] = row["outcome_total"] / count
            row["avg_latency_ms"] = row["latency_total"] / count
            row["error_rate"] = row["error_count"] / count
            row["patch_candidate_rate"] = row["patch_candidate_count"] / count
        return stats

    def underperforming_skills(
        self,
        *,
        min_samples: int = 3,
        min_avg_outcome: float = 0.60,
        max_error_rate: float = 0.35,
    ) -> List[str]:
        summary = self.summary_by_skill()
        underperforming: List[str] = []
        for skill, row in summary.items():
            if row["count"] < min_samples:
                continue
            if row["avg_outcome"] < min_avg_outcome or row["error_rate"] > max_error_rate:
                underperforming.append(skill)
        return sorted(underperforming)


def skill_debt_queue(required_domains: Iterable[str], covered_domains: Iterable[str]) -> List[str]:
    required = {str(item).strip() for item in required_domains if str(item).strip()}
    covered = {str(item).strip() for item in covered_domains if str(item).strip()}
    return sorted(required - covered)


@dataclass(frozen=True)
class SelfHealIncidentSignal:
    incident_id: str
    component: str
    recovered_stage: int | None = None
    rollback_version: str | None = None
    reroute_target: str | None = None


def run_self_heal_chain(signal: SelfHealIncidentSignal) -> List[SelfHealAction]:
    stages: List[SelfHealAction] = []
    stage_actions = {
        RepairStage.RETRY: "retry_timeout_backoff",
        RepairStage.RESTART: "restart_component",
        RepairStage.ROLLBACK: "rollback_last_known_good",
        RepairStage.QUARANTINE_REROUTE: "quarantine_and_reroute",
        RepairStage.REFLECT_PATCH: "generate_postmortem_patch_candidate",
    }

    for stage in RepairStage:
        if signal.recovered_stage is not None and stage > signal.recovered_stage:
            break

        if signal.recovered_stage is None:
            result = "applied" if stage != RepairStage.REFLECT_PATCH else "learning_candidate_opened"
        else:
            result = "recovered" if stage == signal.recovered_stage else "applied"

        stages.append(
            SelfHealAction(
                incident_id=signal.incident_id,
                component=signal.component,
                stage_reached=int(stage),
                action_taken=stage_actions[stage],
                result=result,
                rollback_version=signal.rollback_version if stage >= RepairStage.ROLLBACK else None,
                reroute_target=signal.reroute_target if stage >= RepairStage.QUARANTINE_REROUTE else None,
                ts_unix=time(),
            )
        )
    return stages


def idempotency_key(payload: Dict[str, object]) -> str:
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


class NdjsonStore:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def append(self, item: Dict[str, object]) -> None:
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(item, separators=(",", ":")) + "\n")

    def read(self) -> List[Dict[str, object]]:
        if not self.path.exists():
            return []
        out: List[Dict[str, object]] = []
        with self.path.open("r", encoding="utf-8") as f:
            for line in f:
                raw = line.strip()
                if not raw:
                    continue
                try:
                    out.append(json.loads(raw))
                except json.JSONDecodeError:
                    continue
        return out


def default_policy_documents() -> Dict[str, Dict[str, object]]:
    registry = [asdict(item) for item in default_agent_registry()]
    return {
        "agent-registry.yaml": {
            "version": "v4.1",
            "main_agent": "woo",
            "main_agent_profile": dict(MAIN_WOO_PROFILE),
            "hot_generals": sorted(HOT_GENERALS),
            "agents": registry,
        },
        "mission-policy.yaml": {
            "version": "v4.1",
            "mission_priority": "family_first",
            "main_woo_profile": dict(MAIN_WOO_PROFILE),
            "principles": [
                "truth_over_comfort",
                "source_validation_first",
                "obsidian_authoritative_memory",
                "safe_continuity_over_aggression",
            ],
            "fleet_scale_policy": {
                "mode": "reliability_first",
                "max_active_agents": 30,
                "max_scale_step": 10,
                "require_zero_unhealthy_generals": True,
                "required_stable_windows_before_scale": 2,
            },
            "general_promotion_gates": {
                "stability_window_days": 7,
                "max_sev2_incidents": 0,
                "max_rollbacks": 0,
                "min_skill_outcome_score": 0.70,
                "max_skill_error_rate": 0.10,
                "min_runs_per_general": 14,
            },
            "skill_mastery_policy": {
                "enabled": True,
                "focus_generals": ["greed", "beru"],
                "skills_per_day": 3,
                "allow_weekly_patch_candidates": True,
            },
        },
        "summon-policy.yaml": asdict(default_summon_policy()),
        "memory-policy.yaml": asdict(default_memory_policy()),
        "zvec-policy.yaml": asdict(default_zvec_policy()),
        "objective-policy.yaml": asdict(default_objective_policy()),
        "token-policy.yaml": asdict(default_token_policy()),
        "model-policy.yaml": asdict(default_model_policy()),
        "chrome-ai-policy.yaml": asdict(default_chrome_ai_policy()),
        "tool-routing-policy.yaml": asdict(default_tool_routing_policy()),
        "source-tier-policy.yaml": asdict(default_source_tier_policy()),
        "retrieval-policy.yaml": asdict(default_retrieval_policy()),
        "ensemble-policy.yaml": asdict(default_ensemble_policy()),
        "swarm-policy.yaml": asdict(default_swarm_policy()),
        "cost-gates.yaml": asdict(default_cost_gates_policy()),
        "web-browsing-policy.yaml": asdict(default_web_browsing_policy()),
    }
