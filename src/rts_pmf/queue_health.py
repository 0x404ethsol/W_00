from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List

from .models import QueueMode


@dataclass
class QueueHealthState:
    mode: QueueMode
    queue_depth: int
    average_wait_seconds: float
    region: str


@dataclass
class QueueHealthDecision:
    mode: QueueMode
    search_window_seconds: int
    map_weight_bias: Dict[str, float]
    incentives: List[str]


_BASE_WINDOWS = {
    QueueMode.ONE_V_ONE: 25,
    QueueMode.TWO_V_TWO: 35,
    QueueMode.THREE_V_THREE: 45,
}


def compute_search_window(mode: QueueMode, average_wait_seconds: float, queue_depth: int) -> int:
    base = _BASE_WINDOWS[mode]
    if queue_depth < mode.team_size * 4:
        base += 10
    if average_wait_seconds > 90:
        base += 15
    if average_wait_seconds > 180:
        base += 20
    return min(base, 90)


def compute_map_weight_bias(queue_depth: int) -> Dict[str, float]:
    # Under low concurrency, favor broadly liked maps to avoid dodge loops.
    if queue_depth < 12:
        return {
            "classic_plateau": 1.25,
            "river_choke": 1.15,
            "sandstorm_spine": 0.85,
        }
    return {
        "classic_plateau": 1.0,
        "river_choke": 1.0,
        "sandstorm_spine": 1.0,
    }


def low_concurrency_incentives(state: QueueHealthState) -> List[str]:
    incentives: List[str] = []
    if state.queue_depth < state.mode.team_size * 4:
        incentives.append("+15%_style_xp")
        incentives.append("priority_matchmaking_token")
    if state.average_wait_seconds > 120:
        incentives.append("map_veto_refund")
    return incentives


def evaluate_queue_health(state: QueueHealthState) -> QueueHealthDecision:
    return QueueHealthDecision(
        mode=state.mode,
        search_window_seconds=compute_search_window(
            state.mode, state.average_wait_seconds, state.queue_depth
        ),
        map_weight_bias=compute_map_weight_bias(state.queue_depth),
        incentives=low_concurrency_incentives(state),
    )
