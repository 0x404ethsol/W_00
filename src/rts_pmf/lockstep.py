from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def _bundle_hash(turn: int, commands: List[Dict[str, Any]]) -> str:
    payload = {"turn": turn, "commands": commands}
    return hashlib.sha256(_canonical(payload).encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class LockstepTurnCommand:
    match_id: str
    turn: int
    player_id: str
    seq: int
    command_type: str
    payload: Dict[str, Any]
    checksum: str = ""


@dataclass(frozen=True)
class TurnBundle:
    turn: int
    accepted_commands: List[Dict[str, Any]]
    dropped_commands: List[Dict[str, Any]]
    authoritative_hash: str


@dataclass(frozen=True)
class MatchRuntimeConfig:
    tick_rate: int = 30
    turn_ms: int = 100
    command_delay_turns: int = 2
    hash_every_ticks: int = 30
    rules_checksum: str = "frontline-proto-rules"
    map_id: str = "frontline_crucible"
    weather_profile: str = "clear"


@dataclass
class DesyncReport:
    match_id: str
    turn: int
    client_hash: str
    server_hash: str
    divergence_class: str
    replay_ref: str


@dataclass
class _LockstepMatch:
    match_id: str
    players: List[str]
    config: MatchRuntimeConfig
    pending_by_turn: Dict[int, Dict[str, List[Dict[str, Any]]]] = field(default_factory=dict)
    bundles_by_turn: Dict[int, TurnBundle] = field(default_factory=dict)
    hash_reports: Dict[int, Dict[str, str]] = field(default_factory=dict)
    turn_acks: Dict[int, Dict[str, bool]] = field(default_factory=dict)
    desync_reports: List[DesyncReport] = field(default_factory=list)
    winner_team: Optional[str] = None


class LockstepStore:
    def __init__(self) -> None:
        self.matches: Dict[str, _LockstepMatch] = {}

    def create_match(self, match_id: str, players: List[str], config: Optional[MatchRuntimeConfig] = None) -> Dict[str, Any]:
        if not players:
            raise ValueError("players_required")
        if match_id in self.matches:
            raise ValueError("match_exists")
        conf = config or MatchRuntimeConfig()
        self.matches[match_id] = _LockstepMatch(
            match_id=match_id,
            players=list(players),
            config=conf,
        )
        return {
            "matchId": match_id,
            "players": list(players),
            "runtimeConfig": {
                "tickRate": conf.tick_rate,
                "turnMs": conf.turn_ms,
                "commandDelayTurns": conf.command_delay_turns,
                "hashEveryTicks": conf.hash_every_ticks,
                "rulesChecksum": conf.rules_checksum,
                "mapId": conf.map_id,
                "weatherProfile": conf.weather_profile,
            },
        }

    def submit_command(self, cmd: LockstepTurnCommand) -> Dict[str, Any]:
        if cmd.match_id not in self.matches:
            raise KeyError("match_not_found")
        match = self.matches[cmd.match_id]
        if cmd.player_id not in match.players:
            raise ValueError("player_not_in_match")
        if cmd.turn < 0:
            raise ValueError("invalid_turn")
        if cmd.seq < 0:
            raise ValueError("invalid_sequence")

        command = {
            "matchId": cmd.match_id,
            "turn": cmd.turn,
            "playerId": cmd.player_id,
            "seq": cmd.seq,
            "commandType": cmd.command_type,
            "payload": dict(cmd.payload),
            "checksum": cmd.checksum,
        }
        turn_bucket = match.pending_by_turn.setdefault(cmd.turn, {})
        player_bucket = turn_bucket.setdefault(cmd.player_id, [])
        player_bucket.append(command)
        player_bucket.sort(key=lambda item: int(item["seq"]))

        return {"accepted": True, "turn": cmd.turn, "pending": len(player_bucket)}

    def seal_turn(self, match_id: str, turn: int) -> TurnBundle:
        if match_id not in self.matches:
            raise KeyError("match_not_found")
        match = self.matches[match_id]

        pending = match.pending_by_turn.pop(turn, {})
        accepted: List[Dict[str, Any]] = []
        dropped: List[Dict[str, Any]] = []

        for player_id in sorted(pending.keys()):
            seen_seq = set()
            for command in pending[player_id]:
                seq = int(command.get("seq", -1))
                if seq in seen_seq:
                    dropped.append(command)
                    continue
                seen_seq.add(seq)
                accepted.append(command)

        accepted.sort(key=lambda item: (int(item.get("seq", 0)), str(item.get("playerId", "")), str(item.get("commandType", ""))))
        auth_hash = _bundle_hash(turn, accepted)
        bundle = TurnBundle(
            turn=turn,
            accepted_commands=accepted,
            dropped_commands=dropped,
            authoritative_hash=auth_hash,
        )
        match.bundles_by_turn[turn] = bundle
        return bundle

    def report_hash(self, match_id: str, turn: int, player_id: str, state_hash: str) -> Dict[str, Any]:
        if match_id not in self.matches:
            raise KeyError("match_not_found")
        match = self.matches[match_id]
        if player_id not in match.players:
            raise ValueError("player_not_in_match")
        bucket = match.hash_reports.setdefault(turn, {})
        bucket[player_id] = state_hash
        server_hash = match.bundles_by_turn.get(turn).authoritative_hash if turn in match.bundles_by_turn else None
        mismatch = bool(server_hash and state_hash != server_hash)
        if mismatch:
            report = DesyncReport(
                match_id=match_id,
                turn=turn,
                client_hash=state_hash,
                server_hash=server_hash or "",
                divergence_class="hash_mismatch",
                replay_ref=f"lockstep:{match_id}:turn:{turn}",
            )
            match.desync_reports.append(report)
        return {
            "matchId": match_id,
            "turn": turn,
            "playerId": player_id,
            "serverHash": server_hash,
            "mismatch": mismatch,
            "reportCount": len(bucket),
        }

    def ack_turn(self, match_id: str, turn: int, player_id: str) -> Dict[str, Any]:
        if match_id not in self.matches:
            raise KeyError("match_not_found")
        match = self.matches[match_id]
        if player_id not in match.players:
            raise ValueError("player_not_in_match")
        bucket = match.turn_acks.setdefault(turn, {})
        bucket[player_id] = True
        return {
            "matchId": match_id,
            "turn": turn,
            "ackedPlayers": sorted(bucket.keys()),
            "ackedCount": len(bucket),
            "requiredCount": len(match.players),
            "allAcked": len(bucket) >= len(match.players),
        }

    def audit_turn(self, match_id: str, turn: int) -> Dict[str, Any]:
        if match_id not in self.matches:
            raise KeyError("match_not_found")
        match = self.matches[match_id]
        bundle = match.bundles_by_turn.get(turn)
        reports = match.hash_reports.get(turn, {})
        if bundle is None:
            return {
                "matchId": match_id,
                "turn": turn,
                "status": "missing_bundle",
                "reports": reports,
            }

        mismatched_players = [player for player, value in reports.items() if value != bundle.authoritative_hash]
        status = "pass" if not mismatched_players else "desync"
        desync_payload = [
            {
                "matchId": item.match_id,
                "turn": item.turn,
                "clientHash": item.client_hash,
                "serverHash": item.server_hash,
                "divergenceClass": item.divergence_class,
                "replayRef": item.replay_ref,
            }
            for item in match.desync_reports
            if item.turn == turn
        ]
        return {
            "matchId": match_id,
            "turn": turn,
            "status": status,
            "authoritativeHash": bundle.authoritative_hash,
            "mismatchedPlayers": mismatched_players,
            "reports": reports,
            "desyncReports": desync_payload,
            "acceptedCommands": len(bundle.accepted_commands),
            "droppedCommands": len(bundle.dropped_commands),
        }

    def resync_window(self, match_id: str, from_turn: int, to_turn: int) -> Dict[str, Any]:
        if match_id not in self.matches:
            raise KeyError("match_not_found")
        match = self.matches[match_id]
        lo = max(0, int(from_turn))
        hi = max(lo, int(to_turn))
        bundles = []
        for turn in range(lo, hi + 1):
            bundle = match.bundles_by_turn.get(turn)
            if bundle is None:
                continue
            bundles.append(
                {
                    "turn": turn,
                    "authoritativeHash": bundle.authoritative_hash,
                    "acceptedCommands": bundle.accepted_commands,
                    "droppedCommands": bundle.dropped_commands,
                }
            )
        return {
            "matchId": match_id,
            "fromTurn": lo,
            "toTurn": hi,
            "bundleCount": len(bundles),
            "bundles": bundles,
        }

    def end_match(self, match_id: str, winner_team: Optional[str]) -> Dict[str, Any]:
        if match_id not in self.matches:
            raise KeyError("match_not_found")
        match = self.matches[match_id]
        match.winner_team = winner_team
        return {
            "matchId": match_id,
            "winnerTeam": winner_team,
            "totalTurns": len(match.bundles_by_turn),
        }


LOCKSTEP_STORE = LockstepStore()
