from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class AntiSmurfSignal:
    account_age_days: int
    win_rate_last_20: float
    mechanics_percentile: float
    surrender_rate: float


def smurf_confidence(signal: AntiSmurfSignal) -> float:
    score = 0.0

    if signal.account_age_days < 14:
        score += 0.30
    if signal.win_rate_last_20 > 0.75:
        score += 0.35
    if signal.mechanics_percentile > 0.9:
        score += 0.30
    if signal.surrender_rate < 0.05:
        score += 0.10

    return max(0.0, min(1.0, score))


def requires_calibration_queue(confidence: float) -> bool:
    return confidence >= 0.65
