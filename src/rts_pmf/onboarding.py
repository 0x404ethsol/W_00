from __future__ import annotations

from dataclasses import asdict
from typing import Dict, List

from .models import OnboardingTrackState


ONBOARDING_TRACK_ID = "commander_trials_v1"

ONBOARDING_STEPS: List[Dict[str, object]] = [
    {"stepId": "account_bootstrap", "label": "Account Bootstrap", "phase": "entry"},
    {"stepId": "faction_preview", "label": "Faction Preview", "phase": "entry"},
    {"stepId": "general_selection_primer", "label": "General Selection Primer", "phase": "entry"},
    {"stepId": "core_control_tutorial", "label": "Core Control Tutorial", "phase": "entry"},
    {"stepId": "general_power_q_tutorial", "label": "General Power Q Tutorial", "phase": "entry"},
    {"stepId": "general_power_e_tutorial", "label": "General Power E Tutorial", "phase": "entry"},
    {"stepId": "first_skirmish", "label": "First Skirmish", "phase": "entry"},
    {"stepId": "economy_fundamentals", "label": "Economy Fundamentals", "phase": "skill_path"},
    {"stepId": "production_cadence", "label": "Production Cadence", "phase": "skill_path"},
    {"stepId": "power_counterplay_drill", "label": "Power Counterplay Drill", "phase": "skill_path"},
    {"stepId": "scouting_and_counters", "label": "Scouting + Counters", "phase": "skill_path"},
    {"stepId": "team_coordination", "label": "Team Coordination", "phase": "skill_path"},
    {"stepId": "power_replay_lessons", "label": "Power Replay Lessons", "phase": "skill_path"},
    {"stepId": "replay_coaching_unlock", "label": "Replay Coaching Unlock", "phase": "skill_path"},
]


def _step_index(step_id: str) -> int:
    for idx, item in enumerate(ONBOARDING_STEPS):
        if item["stepId"] == step_id:
            return idx
    raise ValueError("unknown_step")


class OnboardingStore:
    def __init__(self) -> None:
        self._states: Dict[str, OnboardingTrackState] = {}

    def _default_state(self, player_id: str) -> OnboardingTrackState:
        return OnboardingTrackState(
            playerId=player_id,
            trackId=ONBOARDING_TRACK_ID,
            stepId=str(ONBOARDING_STEPS[0]["stepId"]),
            completion=0.0,
            skillSignals={},
            completedSteps=[],
        )

    def _state_for(self, player_id: str) -> OnboardingTrackState:
        state = self._states.get(player_id)
        if state is None:
            state = self._default_state(player_id)
            self._states[player_id] = state
        return state

    def current(self, player_id: str) -> Dict[str, object]:
        state = self._state_for(player_id)
        return {
            "trackId": ONBOARDING_TRACK_ID,
            "state": asdict(state),
            "steps": ONBOARDING_STEPS,
            "retentionHooks": [
                "progress_map_commander_trials",
                "daily_weekly_mastery_goals",
                "rivalry_nudges",
            ],
            "targets": {
                "firstMeaningfulCombatMinute": 4,
            },
        }

    def complete_step(
        self,
        *,
        player_id: str,
        step_id: str,
        skill_signals: Dict[str, float] | None = None,
    ) -> Dict[str, object]:
        state = self._state_for(player_id)
        idx = _step_index(step_id)

        completed = list(state.completedSteps)
        if step_id not in completed:
            completed.append(step_id)

        next_idx = idx + 1
        if next_idx < len(ONBOARDING_STEPS):
            next_step = str(ONBOARDING_STEPS[next_idx]["stepId"])
        else:
            next_step = "completed"

        merged_signals = dict(state.skillSignals)
        for key, value in (skill_signals or {}).items():
            n = float(value)
            merged_signals[str(key)] = round(max(0.0, min(1.0, n)), 4)

        completion = round(min(1.0, len(completed) / len(ONBOARDING_STEPS)), 4)
        next_state = OnboardingTrackState(
            playerId=player_id,
            trackId=ONBOARDING_TRACK_ID,
            stepId=next_step,
            completion=completion,
            skillSignals=merged_signals,
            completedSteps=completed,
        )
        self._states[player_id] = next_state
        return {
            "updated": True,
            "state": asdict(next_state),
            "completedStep": step_id,
            "nextStep": next_step,
        }


ONBOARDING_STORE = OnboardingStore()
