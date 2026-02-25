from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List

from .replay import ReplayFile, run_replay_to_state_hashes, verify_replay_determinism


@dataclass(frozen=True)
class ParityScenario:
    scenario_id: str
    expected_window: Dict[str, float]
    tolerances: Dict[str, float]
    notes: str = ""


@dataclass(frozen=True)
class ParityReport:
    scenario_id: str
    pass_fail: bool
    drift_metrics: Dict[str, float]
    hash_matches: bool
    notes: str


class ParityStore:
    def __init__(self) -> None:
        self.references: Dict[str, Dict[str, Any]] = {}
        self.state_hash_streams: Dict[str, List[str]] = {}

    def import_reference(self, scenario: ParityScenario, replay: ReplayFile) -> Dict[str, Any]:
        deterministic, final_hash, frame_count = verify_replay_determinism(replay, runs=3)
        duration = float(replay.metadata.get("duration", 0.0))
        command_count = float(len(replay.commands))

        self.references[scenario.scenario_id] = {
            "scenario": scenario,
            "duration": duration,
            "command_count": command_count,
            "frame_count": float(frame_count),
            "final_hash": final_hash,
            "deterministic": deterministic,
        }

        return {
            "scenarioId": scenario.scenario_id,
            "deterministic": deterministic,
            "finalHash": final_hash,
            "commandCount": int(command_count),
            "frameCount": frame_count,
        }

    def add_state_hash_stream(self, match_id: str, hashes: List[str]) -> Dict[str, Any]:
        if match_id not in self.state_hash_streams:
            self.state_hash_streams[match_id] = []
        self.state_hash_streams[match_id].extend(hashes)
        return {
            "matchId": match_id,
            "totalHashes": len(self.state_hash_streams[match_id]),
        }

    def parity_report(self, scenario_id: str, replay: ReplayFile) -> ParityReport:
        ref = self.references.get(scenario_id)
        if ref is None:
            return ParityReport(
                scenario_id=scenario_id,
                pass_fail=False,
                drift_metrics={"missing_reference": 1.0},
                hash_matches=False,
                notes="reference scenario not found",
            )

        scenario: ParityScenario = ref["scenario"]
        deterministic, final_hash, frame_count = verify_replay_determinism(replay, runs=3)

        candidate_duration = float(replay.metadata.get("duration", 0.0))
        candidate_commands = float(len(replay.commands))

        reference_duration = float(ref["duration"])
        reference_commands = float(ref["command_count"])
        duration_drift = abs(candidate_duration - reference_duration)
        command_drift = abs(candidate_commands - reference_commands)

        duration_tol = float(scenario.tolerances.get("duration", 0.0))
        command_tol = float(scenario.tolerances.get("command_count", 0.0))

        hash_matches = bool(final_hash == ref["final_hash"])
        pass_fail = (
            deterministic
            and hash_matches
            and duration_drift <= duration_tol
            and command_drift <= command_tol
        )

        drift_metrics = {
            "duration": duration_drift,
            "command_count": command_drift,
            "frame_count": abs(float(frame_count) - float(ref["frame_count"])),
        }

        notes = "within tolerance" if pass_fail else "drift exceeded tolerance or hash mismatch"
        return ParityReport(
            scenario_id=scenario_id,
            pass_fail=pass_fail,
            drift_metrics=drift_metrics,
            hash_matches=hash_matches,
            notes=notes,
        )


PARITY_STORE = ParityStore()
