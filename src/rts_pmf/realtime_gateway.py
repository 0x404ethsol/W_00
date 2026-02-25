from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List

from .lockstep import LOCKSTEP_STORE, LockstepStore, LockstepTurnCommand, MatchRuntimeConfig


@dataclass(frozen=True)
class GatewayEnvelope:
    type: str
    payload: Dict[str, Any]
    broadcast: bool = False


class RealtimeGateway:
    """Message router for lockstep websocket lanes.

    Network transport (websocket/http) is intentionally separated so this
    orchestration can be tested without external dependencies.
    """

    def __init__(self, store: LockstepStore | None = None) -> None:
        self._store = store or LOCKSTEP_STORE

    def create_match(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        config_data = dict(payload.get("runtimeConfig", {}))
        runtime_config = MatchRuntimeConfig(
            tick_rate=int(config_data.get("tickRate", 30)),
            turn_ms=int(config_data.get("turnMs", 100)),
            command_delay_turns=int(config_data.get("commandDelayTurns", 2)),
            hash_every_ticks=int(config_data.get("hashEveryTicks", 30)),
            rules_checksum=str(config_data.get("rulesChecksum", "frontline-proto-rules")),
            map_id=str(config_data.get("mapId", "frontline_crucible")),
            weather_profile=str(config_data.get("weatherProfile", "clear")),
        )
        return self._store.create_match(
            match_id=str(payload["matchId"]),
            players=list(payload["players"]),
            config=runtime_config,
        )

    def handle(self, match_id: str, player_id: str, message: Dict[str, Any]) -> List[GatewayEnvelope]:
        msg_type = str(message.get("type", "")).strip()
        if not msg_type:
            raise ValueError("type_required")

        if msg_type == "turn_commands":
            return self._handle_turn_commands(match_id, player_id, message)

        if msg_type == "turn_ack":
            turn = int(message["turn"])
            ack = self._store.ack_turn(match_id, turn, player_id)
            return [GatewayEnvelope(type="turn_ack", payload=ack, broadcast=True)]

        if msg_type == "hash_report":
            turn = int(message["turn"])
            state_hash = str(message["stateHash"])
            report = self._store.report_hash(match_id, turn, player_id, state_hash)
            events = [GatewayEnvelope(type="hash_report_ack", payload=report, broadcast=False)]
            if bool(report.get("mismatch", False)):
                audit = self._store.audit_turn(match_id, turn)
                events.append(
                    GatewayEnvelope(
                        type="desync_notice",
                        payload={
                            "matchId": match_id,
                            "turn": turn,
                            "authoritativeHash": audit.get("authoritativeHash"),
                            "mismatchedPlayers": audit.get("mismatchedPlayers", []),
                            "desyncReports": audit.get("desyncReports", []),
                        },
                        broadcast=True,
                    )
                )
            return events

        if msg_type == "resync_request":
            from_turn = int(message.get("fromTurn", 0))
            to_turn = int(message.get("toTurn", from_turn))
            payload = self._store.resync_window(match_id, from_turn, to_turn)
            return [GatewayEnvelope(type="resync_bundle", payload=payload, broadcast=False)]

        if msg_type == "match_end":
            result = self._store.end_match(match_id, winner_team=message.get("winnerTeam"))
            return [GatewayEnvelope(type="match_end", payload=result, broadcast=True)]

        raise ValueError(f"unsupported_type:{msg_type}")

    def _handle_turn_commands(self, match_id: str, player_id: str, message: Dict[str, Any]) -> List[GatewayEnvelope]:
        commands = list(message.get("commands", []))
        if not commands:
            raise ValueError("commands_required")

        by_turn: Dict[int, int] = {}
        for entry in commands:
            turn = int(entry["turn"])
            seq = int(entry["seq"])
            cmd = LockstepTurnCommand(
                match_id=match_id,
                turn=turn,
                player_id=player_id,
                seq=seq,
                command_type=str(entry["commandType"]),
                payload=dict(entry.get("payload", {})),
                checksum=str(entry.get("checksum", "")),
            )
            self._store.submit_command(cmd)
            by_turn[turn] = by_turn.get(turn, 0) + 1

        events: List[GatewayEnvelope] = []
        for turn in sorted(by_turn.keys()):
            events.append(
                GatewayEnvelope(
                    type="turn_ack",
                    payload={
                        "matchId": match_id,
                        "turn": turn,
                        "playerId": player_id,
                        "acceptedCount": by_turn[turn],
                    },
                    broadcast=False,
                )
            )

            if bool(message.get("sealAfterSubmit", False)):
                bundle = self._store.seal_turn(match_id, turn)
                events.append(
                    GatewayEnvelope(
                        type="turn_bundle",
                        payload={
                            "matchId": match_id,
                            "turn": bundle.turn,
                            "acceptedCommands": bundle.accepted_commands,
                            "droppedCommands": bundle.dropped_commands,
                            "authoritativeHash": bundle.authoritative_hash,
                        },
                        broadcast=True,
                    )
                )

        return events

