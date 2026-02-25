from __future__ import annotations

from dataclasses import replace
from typing import List, Tuple

from .models import SeasonProgress


RANK_THRESHOLDS: List[Tuple[str, int]] = [
    ("Bronze", 0),
    ("Silver", 300),
    ("Gold", 600),
    ("Platinum", 900),
    ("Diamond", 1200),
    ("Master", 1500),
]


def rank_for_points(points: int) -> str:
    current = RANK_THRESHOLDS[0][0]
    for rank, threshold in RANK_THRESHOLDS:
        if points >= threshold:
            current = rank
    return current


def apply_ranked_result(
    progress: SeasonProgress,
    *,
    won: bool,
    performance_score: int,
) -> SeasonProgress:
    delta = 16 + min(8, performance_score // 15) if won else -(12 + min(8, performance_score // 20))

    new_points = max(0, progress.divisionPoints + delta)
    next_rank = rank_for_points(new_points)
    current_rank = rank_for_points(progress.divisionPoints)

    mission = dict(progress.missionProgress)
    shield = mission.get("demotion_shield", 0)

    if not won and next_rank != current_rank and shield > 0:
        new_points = progress.divisionPoints
        next_rank = current_rank
        mission["demotion_shield"] = shield - 1

    if won and next_rank != current_rank:
        mission["demotion_shield"] = mission.get("demotion_shield", 0) + 1

    return replace(
        progress,
        rank=next_rank,
        divisionPoints=new_points,
        missionProgress=mission,
    )
