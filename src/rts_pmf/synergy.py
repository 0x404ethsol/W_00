from __future__ import annotations

from dataclasses import dataclass
from typing import Dict

from .models import QueueMode


@dataclass
class TeamSynergyState:
    coordinated_actions: int
    shared_objectives_captured: int
    last_ultimate_minute: float = -999.0


ULTIMATE_THRESHOLDS: Dict[QueueMode, int] = {
    QueueMode.ONE_V_ONE: 999,  # disabled in 1v1 for strict integrity
    QueueMode.TWO_V_TWO: 10,
    QueueMode.THREE_V_THREE: 14,
}


def can_trigger_synergy_ultimate(
    *,
    mode: QueueMode,
    state: TeamSynergyState,
    current_minute: float,
) -> bool:
    if mode == QueueMode.ONE_V_ONE:
        return False
    cooldown_ok = (current_minute - state.last_ultimate_minute) >= 4.0
    score = state.coordinated_actions + (state.shared_objectives_captured * 2)
    return cooldown_ok and score >= ULTIMATE_THRESHOLDS[mode]


def register_ultimate_trigger(state: TeamSynergyState, current_minute: float) -> TeamSynergyState:
    return TeamSynergyState(
        coordinated_actions=0,
        shared_objectives_captured=0,
        last_ultimate_minute=current_minute,
    )
