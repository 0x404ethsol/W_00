from __future__ import annotations

from dataclasses import asdict
from typing import Dict, List

from .anti_smurf import AntiSmurfSignal, requires_calibration_queue, smurf_confidence
from .clutch_economy import EconomyState, activate_overclock, request_emergency_loan
from .doctrine import validate_doctrine_loadout
from .economy import MonetizationItem, inspect_monetization_item, policy_snapshot
from .matchmaking import MatchAssemblyResult, assemble_match
from .models import (
    MatchSeed,
    QueueMode,
    QueueRequest,
    RivalryRecord,
)
from .objectives import objective_set_is_ranked_safe
from .queue_health import QueueHealthState, evaluate_queue_health
from .replay_lessons import ReplayEvent, replay_to_lessons
from .rivalry import RivalryStore, update_rivalry
from .scoring import RawPerformanceMetrics, score_post_match
from .seed import generate_match_seed


class RtsPmfService:
    def __init__(self) -> None:
        self.queue: List[QueueRequest] = []
        self.mmr_by_player: Dict[str, Dict[QueueMode, int]] = {}
        self.rivalries = RivalryStore()

    def enqueue(self, request: QueueRequest) -> Dict[str, object]:
        self.queue.append(request)
        return {
            "queued": True,
            "queue_size": len(self.queue),
            "playerId": request.playerId,
            "mode": request.mode.value,
            "mapSizePreference": request.mapSizePreference.value,
        }

    def evaluate_queue(self, mode: QueueMode, region: str) -> Dict[str, object]:
        mode_queue = [q for q in self.queue if q.mode == mode and q.region == region]
        state = QueueHealthState(
            mode=mode,
            queue_depth=len(mode_queue),
            average_wait_seconds=45.0 + (len(mode_queue) * 2.0),
            region=region,
        )
        decision = asdict(evaluate_queue_health(state))
        decision["estimated_wait_seconds"] = round(state.average_wait_seconds, 2)
        decision["queue_depth"] = state.queue_depth
        decision["region"] = region
        decision["mode"] = mode.value
        return decision

    def try_assemble(self, mode: QueueMode) -> MatchAssemblyResult:
        return assemble_match(
            requests=self.queue,
            mode=mode,
            mmr_by_player=self.mmr_by_player,
        )

    def build_seed(
        self,
        *,
        mode: QueueMode,
        objective_set_id: str,
        weather_profile: str,
        rules_checksum: str,
    ) -> MatchSeed:
        if not objective_set_is_ranked_safe(objective_set_id):
            raise ValueError("objective_set_not_ranked_safe")
        mode_queue = [q for q in self.queue if q.mode == mode]
        return generate_match_seed(
            mode=mode,
            queue_requests=mode_queue,
            objective_set_id=objective_set_id,
            weather_profile=weather_profile,
            rules_checksum=rules_checksum,
        )

    def compute_post_match_score(self, metrics: RawPerformanceMetrics) -> Dict[str, object]:
        performance = score_post_match(metrics)
        return {
            "performance": asdict(performance),
            "styleXp": performance.style_xp,
        }

    def derive_lessons(self, events: List[ReplayEvent]) -> Dict[str, object]:
        lessons = replay_to_lessons(events)
        return {
            "lessons": [asdict(l) for l in lessons],
            "count": len(lessons),
        }

    def update_rivalry_record(
        self,
        *,
        team_id: str,
        opponent_team_id: str,
        won: bool,
    ) -> RivalryRecord:
        record = self.rivalries.get_or_create(team_id, opponent_team_id)
        updated = update_rivalry(record, won=won)
        self.rivalries.records[(team_id, opponent_team_id)] = updated
        return updated

    def validate_monetization(self, item: MonetizationItem) -> Dict[str, object]:
        validation = inspect_monetization_item(item, policy_snapshot())
        return {
            "allowed": validation.allowed,
            "itemId": item.item_id,
            "reasons": validation.reasons,
        }

    def anti_smurf(self, signal: AntiSmurfSignal) -> Dict[str, object]:
        confidence = smurf_confidence(signal)
        return {
            "confidence": confidence,
            "calibrationQueue": requires_calibration_queue(confidence),
        }

    def doctrine_errors(self, doctrine) -> List[str]:
        return validate_doctrine_loadout(doctrine)

    def clutch_loan(self, state: EconomyState, amount: int) -> Dict[str, object]:
        result = request_emergency_loan(state, amount)
        return asdict(result)

    def clutch_overclock(self, state: EconomyState) -> Dict[str, object]:
        result = activate_overclock(state)
        return asdict(result)
