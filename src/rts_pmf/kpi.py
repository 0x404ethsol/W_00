from __future__ import annotations

from dataclasses import dataclass
from typing import Dict


@dataclass(frozen=True)
class PreAlphaKPI:
    day1_return_rate: float
    onboarding_completion_rate: float
    replay_view_rate: float
    average_matches_per_session: float


@dataclass(frozen=True)
class AlphaKPI:
    day7_retention: float
    ranked_conversion_rate: float
    mode_split: Dict[str, float]
    queue_time_by_region_sec: Dict[str, float]


@dataclass(frozen=True)
class SkillGrowthKPI:
    execution_score_gain_10_matches: float
    low_mmr_churn_reduction: float


@dataclass(frozen=True)
class EconomyKPI:
    cosmetic_attach_rate: float
    non_spender_retention_parity: float
    integrity_violations: int


@dataclass(frozen=True)
class KpiEvaluation:
    passed: bool
    details: Dict[str, bool]


def evaluate_pre_alpha(kpi: PreAlphaKPI) -> KpiEvaluation:
    checks = {
        "day1_return_rate": kpi.day1_return_rate >= 0.35,
        "onboarding_completion_rate": kpi.onboarding_completion_rate >= 0.7,
        "replay_view_rate": kpi.replay_view_rate >= 0.25,
        "average_matches_per_session": kpi.average_matches_per_session >= 2.2,
    }
    return KpiEvaluation(passed=all(checks.values()), details=checks)


def evaluate_alpha(kpi: AlphaKPI) -> KpiEvaluation:
    mode_floor = all(v >= 0.15 for v in kpi.mode_split.values())
    queue_floor = all(v <= 240 for v in kpi.queue_time_by_region_sec.values())
    checks = {
        "day7_retention": kpi.day7_retention >= 0.2,
        "ranked_conversion_rate": kpi.ranked_conversion_rate >= 0.45,
        "mode_split_stability": mode_floor,
        "queue_time_sla": queue_floor,
    }
    return KpiEvaluation(passed=all(checks.values()), details=checks)


def evaluate_economy(kpi: EconomyKPI) -> KpiEvaluation:
    checks = {
        "cosmetic_attach_rate": kpi.cosmetic_attach_rate >= 0.08,
        "non_spender_retention_parity": kpi.non_spender_retention_parity >= 0.9,
        "integrity_violations": kpi.integrity_violations == 0,
    }
    return KpiEvaluation(passed=all(checks.values()), details=checks)
