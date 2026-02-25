from __future__ import annotations

from dataclasses import dataclass
from typing import List


@dataclass(frozen=True)
class LoopDefinition:
    loop_name: str
    expected_duration_sec: int
    steps: List[str]


MOMENT_LOOP = LoopDefinition(
    loop_name="moment",
    expected_duration_sec=12,
    steps=["scout", "react", "issue_command", "observe_feedback", "convert_advantage"],
)

MATCH_LOOP = LoopDefinition(
    loop_name="match",
    expected_duration_sec=21 * 60,
    steps=[
        "opening_build",
        "map_contest",
        "power_spike_window",
        "swing_fight",
        "clutch_resolution",
        "post_match_mastery_feedback",
    ],
)

SESSION_LOOP = LoopDefinition(
    loop_name="session",
    expected_duration_sec=90 * 60,
    steps=[
        "queue_streak",
        "mission_progress",
        "rivalry_rematch",
        "rank_recovery_or_push",
        "cosmetic_progress",
    ],
)


def loop_completeness_score(loop: LoopDefinition, completed_steps: List[str]) -> float:
    if not loop.steps:
        return 0.0
    matched = sum(1 for step in loop.steps if step in completed_steps)
    return matched / len(loop.steps)
