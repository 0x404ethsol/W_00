from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List


@dataclass(frozen=True)
class MapObjective:
    objective_id: str
    display_name: str
    buff_description: str
    duration_seconds: int
    ranked_safe: bool


OBJECTIVE_SETS: Dict[str, List[MapObjective]] = {
    "default_competitive": [
        MapObjective(
            objective_id="intel_uplink",
            display_name="Intel Uplink",
            buff_description="Reveal enemy movement bursts for 25s",
            duration_seconds=25,
            ranked_safe=True,
        ),
        MapObjective(
            objective_id="supply_depot",
            display_name="Supply Depot",
            buff_description="Temporary logistics throughput +7% for 30s",
            duration_seconds=30,
            ranked_safe=True,
        ),
        MapObjective(
            objective_id="radar_tower",
            display_name="Radar Tower",
            buff_description="Extended radar ring for 35s",
            duration_seconds=35,
            ranked_safe=True,
        ),
    ]
}


def objective_set_is_ranked_safe(objective_set_id: str) -> bool:
    objectives = OBJECTIVE_SETS.get(objective_set_id, [])
    return bool(objectives) and all(obj.ranked_safe for obj in objectives)
