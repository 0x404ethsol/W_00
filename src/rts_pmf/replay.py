from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from typing import Any, Dict, List, Tuple


@dataclass(frozen=True)
class ReplayHeader:
    simVersion: str
    mapHash: str
    rulesChecksum: str
    seed: str
    mode: str


@dataclass(frozen=True)
class CommandEnvelope:
    tick: int
    playerId: str
    commandType: str
    payload: Dict[str, Any]
    localSequence: int


@dataclass(frozen=True)
class ReplayFile:
    header: ReplayHeader
    commands: List[CommandEnvelope]
    metadata: Dict[str, Any]


def _normalize_value(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: _normalize_value(value[k]) for k in sorted(value.keys())}
    if isinstance(value, list):
        return [_normalize_value(v) for v in value]
    if isinstance(value, float):
        return round(value, 6)
    return value


def canonical_json(data: Dict[str, Any]) -> str:
    normalized = _normalize_value(data)
    return json.dumps(normalized, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def state_hash(snapshot: Dict[str, Any]) -> str:
    payload = canonical_json(snapshot)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def command_stream_hash(commands: List[CommandEnvelope]) -> str:
    packed = [asdict(c) for c in commands]
    payload = canonical_json({"commands": packed})
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def serialize_replay(replay: ReplayFile) -> Dict[str, Any]:
    out = {
        "header": asdict(replay.header),
        "commands": [asdict(cmd) for cmd in replay.commands],
        "metadata": replay.metadata,
    }
    out["checksum"] = state_hash(out)
    return out


def _default_state(replay: ReplayFile) -> Dict[str, Any]:
    return {
        "tick": 0,
        "resources": {},
        "units": {},
        "objectives": {},
        "seed": replay.header.seed,
    }


def _apply_command(state: Dict[str, Any], command: CommandEnvelope) -> None:
    player = command.playerId
    payload = command.payload
    state["tick"] = max(state["tick"], command.tick)
    state["resources"].setdefault(player, 0)
    state["units"].setdefault(player, 0)

    if command.commandType == "gather":
        state["resources"][player] += int(payload.get("amount", 0))
    elif command.commandType == "spend":
        state["resources"][player] -= int(payload.get("amount", 0))
    elif command.commandType == "train_unit":
        state["resources"][player] -= int(payload.get("cost", 0))
        state["units"][player] += int(payload.get("count", 1))
    elif command.commandType == "unit_loss":
        state["units"][player] = max(0, state["units"][player] - int(payload.get("count", 1)))
    elif command.commandType == "capture_objective":
        objective_id = str(payload.get("objectiveId", "unknown"))
        state["objectives"][objective_id] = player


def run_replay_to_state_hashes(replay: ReplayFile) -> List[str]:
    # Deterministic reducer harness for validation infrastructure.
    ordered = sorted(replay.commands, key=lambda c: (c.tick, c.localSequence, c.playerId, c.commandType))
    state = _default_state(replay)
    hashes: List[str] = []

    for cmd in ordered:
        _apply_command(state, cmd)
        hashes.append(state_hash(state))

    return hashes


def verify_replay_determinism(replay: ReplayFile, runs: int = 3) -> Tuple[bool, str, int]:
    if runs < 2:
        runs = 2

    reference = run_replay_to_state_hashes(replay)
    reference_final = reference[-1] if reference else state_hash(_default_state(replay))

    for _ in range(runs - 1):
        sample = run_replay_to_state_hashes(replay)
        if sample != reference:
            return False, reference_final, len(reference)

    return True, reference_final, len(reference)


def replay_from_payload(payload: Dict[str, Any]) -> ReplayFile:
    header_data = payload["header"]
    command_data = payload.get("commands", [])

    header = ReplayHeader(
        simVersion=str(header_data["simVersion"]),
        mapHash=str(header_data["mapHash"]),
        rulesChecksum=str(header_data["rulesChecksum"]),
        seed=str(header_data["seed"]),
        mode=str(header_data["mode"]),
    )

    commands = [
        CommandEnvelope(
            tick=int(c["tick"]),
            playerId=str(c["playerId"]),
            commandType=str(c["commandType"]),
            payload=dict(c.get("payload", {})),
            localSequence=int(c["localSequence"]),
        )
        for c in command_data
    ]

    metadata = dict(payload.get("metadata", {}))
    return ReplayFile(header=header, commands=commands, metadata=metadata)
