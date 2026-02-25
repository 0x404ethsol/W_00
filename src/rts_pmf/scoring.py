from __future__ import annotations

from dataclasses import dataclass
from typing import List

from .models import PostMatchPerformance


@dataclass
class RawPerformanceMetrics:
    unspent_resource_ratio: float
    effective_apm: float
    scouting_uptime: float
    team_ping_response_time_sec: float
    control_group_usage: float
    missed_supply_blocks: int
    anti_air_reaction_failures: int


def _clamp(score: float) -> int:
    return max(0, min(25, round(score)))


def score_post_match(metrics: RawPerformanceMetrics) -> PostMatchPerformance:
    macro = _clamp((1.0 - metrics.unspent_resource_ratio) * 25 - metrics.missed_supply_blocks * 1.2)
    micro = _clamp((metrics.effective_apm / 220.0) * 25 - metrics.anti_air_reaction_failures * 1.4)
    scouting = _clamp(metrics.scouting_uptime * 25)
    teamplay = _clamp(25 - (metrics.team_ping_response_time_sec * 2.0) + (metrics.control_group_usage * 4.0))

    mistakes: List[str] = []
    if metrics.unspent_resource_ratio > 0.3:
        mistakes.append("resource_float_high")
    if metrics.anti_air_reaction_failures > 0:
        mistakes.append("anti_air_reaction_missed")
    if metrics.scouting_uptime < 0.4:
        mistakes.append("low_scouting_uptime")
    if metrics.missed_supply_blocks >= 2:
        mistakes.append("supply_block_chain")

    return PostMatchPerformance(
        macroScore=macro,
        microScore=micro,
        scoutingScore=scouting,
        teamplayScore=teamplay,
        mistakeMarkers=mistakes,
    )
