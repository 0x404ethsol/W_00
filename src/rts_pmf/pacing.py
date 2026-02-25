from __future__ import annotations

from dataclasses import dataclass
from typing import List


POWER_SPIKE_WINDOWS_MINUTES = [4, 8, 12, 16]
RANKED_TARGET_MATCH_MINUTES = (18, 24)


@dataclass(frozen=True)
class PowerSpikeWindow:
    minute_mark: int
    focus: str


SPIKE_BLUEPRINT: List[PowerSpikeWindow] = [
    PowerSpikeWindow(4, "first map objective contest"),
    PowerSpikeWindow(8, "tier-2 unit power break"),
    PowerSpikeWindow(12, "teamfight economy conversion"),
    PowerSpikeWindow(16, "hero timing and terminal objective pressure"),
]


def current_spike_window(match_minute: float) -> PowerSpikeWindow | None:
    nearest = None
    for window in SPIKE_BLUEPRINT:
        if match_minute >= window.minute_mark:
            nearest = window
    return nearest


def match_length_within_guardrail(duration_minutes: float) -> bool:
    low, high = RANKED_TARGET_MATCH_MINUTES
    return low <= duration_minutes <= high
