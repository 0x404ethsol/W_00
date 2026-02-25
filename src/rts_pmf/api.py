from __future__ import annotations

import json
import mimetypes
import os
import re
from dataclasses import asdict
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict
from urllib.parse import parse_qs, urlparse
from uuid import uuid4

from .anti_smurf import AntiSmurfSignal
from .asset_pipeline import ASSET_PACKAGE_STORE, manifest_from_payload as asset_manifest_from_payload
from .clutch_economy import EconomyState
from .economy import MonetizationItem, policy_snapshot
from .generals_art import (
    general_art_profiles,
    general_powers_catalog,
    general_release_calendar,
    general_units_catalog,
    landing_content,
    lore_countries_catalog,
    lore_general_card,
)
from .kpi import AlphaKPI, EconomyKPI, PreAlphaKPI, evaluate_alpha, evaluate_economy, evaluate_pre_alpha
from .lockstep import LOCKSTEP_STORE, LockstepTurnCommand, MatchRuntimeConfig
from .models import DoctrineLoadout, MapSize, QueueMode, QueueRequest, RoleIntent, SeasonProgress
from .monetization_liveops import LIVEOPS_STORE
from .onboarding import ONBOARDING_STORE
from .parity import PARITY_STORE, ParityScenario
from .replay import replay_from_payload, serialize_replay, state_hash, verify_replay_determinism
from .replay_lessons import ReplayEvent
from .rts_service import RtsPmfService
from .scoring import RawPerformanceMetrics
from .season import apply_ranked_result
from .session import SESSION_STORE
from .skins import SKIN_CATALOG, manifest_from_payload as skin_manifest_from_payload
from .telemetry import TelemetryStore, event_from_payload

SERVICE = RtsPmfService()
REPO_ROOT = Path(__file__).resolve().parents[2]


def _resolve_web_root() -> Path:
    explicit = os.environ.get("RTS_PMF_WEB_ROOT")
    candidates = []
    if explicit:
        candidates.append(Path(explicit))
    candidates.extend(
        [
            Path.cwd() / "web",
            REPO_ROOT / "web",
        ]
    )
    for candidate in candidates:
        if candidate.exists() and candidate.is_dir():
            return candidate
    return candidates[0]


WEB_ROOT = _resolve_web_root()
TELEMETRY_STORE = TelemetryStore(
    Path(os.environ.get("RTS_PMF_TELEMETRY_PATH", str(Path.cwd() / "runtime" / "telemetry" / "events.jsonl")))
)


def _json_response(handler: BaseHTTPRequestHandler, status: int, body: Dict[str, Any]) -> None:
    data = json.dumps(body).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json")
    handler.send_header("Content-Length", str(len(data)))
    handler.end_headers()
    handler.wfile.write(data)


def _read_json(handler: BaseHTTPRequestHandler) -> Dict[str, Any]:
    content_length = int(handler.headers.get("Content-Length", "0"))
    if content_length == 0:
        return {}
    raw = handler.rfile.read(content_length)
    return json.loads(raw.decode("utf-8"))


def _to_queue_request(payload: Dict[str, Any]) -> QueueRequest:
    return QueueRequest(
        playerId=payload["playerId"],
        mode=QueueMode(payload["mode"]),
        partyId=payload.get("partyId"),
        region=payload["region"],
        roleIntent=RoleIntent(payload["roleIntent"]),
        factionPool=list(payload.get("factionPool", [])),
        mapVetoes=list(payload.get("mapVetoes", [])),
        mapSizePreference=MapSize(str(payload.get("mapSizePreference", "any")).lower()),
    )


def _serve_static(handler: BaseHTTPRequestHandler, relative_path: str) -> bool:
    relative = relative_path.lstrip("/")
    if not relative:
        relative = "index.html"

    file_path = (WEB_ROOT / relative).resolve()
    if WEB_ROOT not in file_path.parents and file_path != WEB_ROOT:
        return False
    if not file_path.exists() or not file_path.is_file():
        return False

    mime, _ = mimetypes.guess_type(str(file_path))
    content_type = mime or "application/octet-stream"
    payload = file_path.read_bytes()

    handler.send_response(HTTPStatus.OK)
    handler.send_header("Content-Type", content_type)
    handler.send_header("Content-Length", str(len(payload)))
    handler.end_headers()
    handler.wfile.write(payload)
    return True


def _extract_match(path: str, pattern: str) -> str | None:
    hit = re.fullmatch(pattern, path)
    if not hit:
        return None
    return str(hit.group(1))


def _emit_integrity_event(
    *,
    event_type: str,
    player_id: str,
    item_id: str,
    violation_type: str,
    action_taken: str,
    match_id: str = "integrity",
    extra_payload: Dict[str, object] | None = None,
) -> None:
    payload = {
        "matchId": match_id,
        "itemId": item_id,
        "violationType": violation_type,
        "actionTaken": action_taken,
    }
    if extra_payload:
        payload.update(extra_payload)
    event = event_from_payload(
        {
            "eventType": event_type,
            "playerId": player_id,
            "mode": "integrity",
            "payload": payload,
        }
    )
    TELEMETRY_STORE.ingest([event])


def _general_power_def(general_id: str, ability_id: str | None = None, slot: str | None = None) -> Dict[str, object] | None:
    if not general_id:
        return None
    catalog = general_powers_catalog().get("byGeneral", {})
    powers = list(catalog.get(general_id, []))
    if not powers:
        return None
    if ability_id:
        hit = next((item for item in powers if str(item.get("abilityId")) == ability_id), None)
        if hit is not None:
            return hit
    if slot:
        return next((item for item in powers if str(item.get("slot")) == slot), None)
    return None


class Handler(BaseHTTPRequestHandler):
    server_version = "RtsPmfApi/0.2"

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)

        if path in ("/landing", "/landing/"):
            if _serve_static(self, "landing/index.html"):
                return

        if path == "/":
            if _serve_static(self, "index.html"):
                return
        elif _serve_static(self, path):
            return

        if path == "/v1/health":
            return _json_response(self, HTTPStatus.OK, {"ok": True})

        if path == "/v1/ready":
            return _json_response(
                self,
                HTTPStatus.OK,
                {
                    "ready": True,
                    "dependencies": {
                        "telemetry_store": True,
                        "session_store": True,
                        "lockstep_store": True,
                    },
                },
            )

        if path == "/v1/economy/policy":
            return _json_response(self, HTTPStatus.OK, asdict(policy_snapshot()))

        if path == "/v1/telemetry/stats":
            return _json_response(self, HTTPStatus.OK, TELEMETRY_STORE.stats())

        if path == "/v2/skins/catalog":
            return _json_response(self, HTTPStatus.OK, SKIN_CATALOG.catalog())

        if path == "/v2/battlepass/current":
            player_id = (query.get("playerId", [None]) or [None])[0]
            player_id = str(player_id) if player_id else None
            return _json_response(self, HTTPStatus.OK, LIVEOPS_STORE.current_battle_pass(player_id))

        if path == "/v2/store/offers":
            return _json_response(self, HTTPStatus.OK, LIVEOPS_STORE.store_offers())

        if path == "/v2/integrity/policy":
            return _json_response(self, HTTPStatus.OK, LIVEOPS_STORE.integrity_policy())

        if path == "/v2/generals/art-profiles":
            return _json_response(self, HTTPStatus.OK, general_art_profiles())

        if path == "/v2/generals/powers":
            return _json_response(self, HTTPStatus.OK, general_powers_catalog())

        if path == "/v2/generals/units":
            return _json_response(self, HTTPStatus.OK, general_units_catalog())

        if path == "/v2/generals/release-calendar":
            return _json_response(self, HTTPStatus.OK, general_release_calendar())

        if path == "/v2/lore/countries":
            return _json_response(self, HTTPStatus.OK, lore_countries_catalog())

        lore_general_id = _extract_match(path, r"/v2/lore/generals/([^/]+)")
        if lore_general_id is not None:
            try:
                return _json_response(self, HTTPStatus.OK, lore_general_card(lore_general_id))
            except ValueError:
                return _json_response(self, HTTPStatus.NOT_FOUND, {"error": "unknown_general"})

        if path == "/v2/onboarding/current":
            player_id = str((query.get("playerId", ["guest"]) or ["guest"])[0])
            return _json_response(self, HTTPStatus.OK, ONBOARDING_STORE.current(player_id))

        if path == "/v2/landing/content":
            return _json_response(self, HTTPStatus.OK, landing_content())

        if path == "/v2/assets/catalog":
            return _json_response(self, HTTPStatus.OK, ASSET_PACKAGE_STORE.catalog())

        return _json_response(self, HTTPStatus.NOT_FOUND, {"error": "not_found"})

    def do_POST(self) -> None:  # noqa: N802
        try:
            payload = _read_json(self)
            path = urlparse(self.path).path

            if path == "/v1/queue/enqueue":
                req = _to_queue_request(payload)
                return _json_response(self, HTTPStatus.OK, SERVICE.enqueue(req))

            if path == "/v2/queue/ticket":
                req = _to_queue_request(payload)
                enqueue_result = SERVICE.enqueue(req)
                queue_health = SERVICE.evaluate_queue(req.mode, req.region)
                return _json_response(
                    self,
                    HTTPStatus.OK,
                    {
                        "ticketId": f"ticket_{uuid4().hex[:12]}",
                        "playerId": req.playerId,
                        "mode": req.mode.value,
                        "region": req.region,
                        "roleIntent": req.roleIntent.value,
                        "mapSizePreference": req.mapSizePreference.value,
                        "mapVetoes": req.mapVetoes,
                        "queued": enqueue_result["queued"],
                        "queueSize": enqueue_result["queue_size"],
                        "estimatedWaitSeconds": queue_health.get("estimated_wait_seconds", 60.0),
                        "searchWindowSeconds": queue_health.get("search_window_seconds", 45),
                        "mapWeightBias": queue_health.get("map_weight_bias", {}),
                        "incentives": queue_health.get("incentives", []),
                    },
                )

            if path == "/v1/queue/evaluate":
                mode = QueueMode(payload["mode"])
                region = payload["region"]
                return _json_response(self, HTTPStatus.OK, SERVICE.evaluate_queue(mode, region))

            if path == "/v1/match/assemble":
                mode = QueueMode(payload["mode"])
                assembly = SERVICE.try_assemble(mode)
                return _json_response(self, HTTPStatus.OK, asdict(assembly))

            if path == "/v1/match/seed":
                mode = QueueMode(payload["mode"])
                seed = SERVICE.build_seed(
                    mode=mode,
                    objective_set_id=payload["objectiveSetId"],
                    weather_profile=payload["weatherProfile"],
                    rules_checksum=payload["rulesChecksum"],
                )
                return _json_response(self, HTTPStatus.OK, asdict(seed))

            if path == "/v1/doctrine/validate":
                doctrine = DoctrineLoadout(
                    doctrineId=payload["doctrineId"],
                    perkChoices=list(payload.get("perkChoices", [])),
                    cosmeticSetId=payload.get("cosmeticSetId", "default"),
                    version=int(payload.get("version", 1)),
                )
                errors = SERVICE.doctrine_errors(doctrine)
                return _json_response(
                    self,
                    HTTPStatus.OK,
                    {"valid": not errors, "errors": errors},
                )

            if path == "/v1/performance/score":
                metrics = RawPerformanceMetrics(
                    unspent_resource_ratio=float(payload["unspentResourceRatio"]),
                    effective_apm=float(payload["effectiveApm"]),
                    scouting_uptime=float(payload["scoutingUptime"]),
                    team_ping_response_time_sec=float(payload["teamPingResponseTimeSec"]),
                    control_group_usage=float(payload["controlGroupUsage"]),
                    missed_supply_blocks=int(payload["missedSupplyBlocks"]),
                    anti_air_reaction_failures=int(payload["antiAirReactionFailures"]),
                )
                return _json_response(self, HTTPStatus.OK, SERVICE.compute_post_match_score(metrics))

            if path == "/v1/replay/lessons":
                events = [
                    ReplayEvent(
                        minute=float(e["minute"]),
                        event_type=str(e["eventType"]),
                        value=float(e["value"]),
                    )
                    for e in payload.get("events", [])
                ]
                return _json_response(self, HTTPStatus.OK, SERVICE.derive_lessons(events))

            if path == "/v1/replay/build":
                replay = replay_from_payload(payload)
                return _json_response(self, HTTPStatus.OK, serialize_replay(replay))

            if path == "/v1/replay/verify-determinism":
                replay = replay_from_payload(payload)
                runs = int(payload.get("runs", 3))
                deterministic, final_hash, frames = verify_replay_determinism(replay, runs=runs)
                return _json_response(
                    self,
                    HTTPStatus.OK,
                    {
                        "deterministic": deterministic,
                        "finalStateHash": final_hash,
                        "frames": frames,
                        "runs": runs,
                    },
                )

            if path == "/v1/replay/state-hash":
                snapshot = dict(payload.get("snapshot", {}))
                return _json_response(self, HTTPStatus.OK, {"stateHash": state_hash(snapshot)})

            if path in ("/v1/replay/import-reference", "/v2/replay/import-reference"):
                scenario_data = payload["scenario"]
                replay = replay_from_payload(payload["replay"])
                scenario = ParityScenario(
                    scenario_id=str(scenario_data["scenarioId"]),
                    expected_window=dict(scenario_data.get("expectedWindow", {})),
                    tolerances=dict(scenario_data.get("tolerances", {})),
                    notes=str(scenario_data.get("notes", "")),
                )
                result = PARITY_STORE.import_reference(scenario, replay)
                return _json_response(self, HTTPStatus.OK, result)

            if path in ("/v1/replay/parity-report", "/v2/replay/parity-report"):
                scenario_id = str(payload["scenarioId"])
                replay = replay_from_payload(payload["replay"])
                report = PARITY_STORE.parity_report(scenario_id, replay)
                return _json_response(self, HTTPStatus.OK, asdict(report))

            if path in ("/v1/match/state-hash-stream", "/v2/match/state-hash-stream"):
                match_id = str(payload["matchId"])
                hashes = [str(h) for h in payload.get("hashes", [])]
                result = PARITY_STORE.add_state_hash_stream(match_id, hashes)
                return _json_response(self, HTTPStatus.OK, result)

            if path == "/v1/telemetry/events":
                events = [event_from_payload(e) for e in payload.get("events", [])]
                ingested = TELEMETRY_STORE.ingest(events)
                stats = TELEMETRY_STORE.stats()
                return _json_response(
                    self,
                    HTTPStatus.OK,
                    {
                        "ingested": ingested,
                        "total": stats["total"],
                        "byEventType": stats["byEventType"],
                    },
                )

            if path == "/v1/lobby/create":
                lobby = SESSION_STORE.create_lobby(
                    mode=str(payload["mode"]),
                    host_player_id=str(payload["hostPlayerId"]),
                )
                return _json_response(self, HTTPStatus.OK, asdict(lobby))

            if path == "/v1/lobby/join":
                lobby = SESSION_STORE.join_lobby(
                    lobby_id=str(payload["lobbyId"]),
                    player_id=str(payload["playerId"]),
                )
                return _json_response(self, HTTPStatus.OK, asdict(lobby))

            if path == "/v1/lobby/ready":
                lobby = SESSION_STORE.ready_lobby(
                    lobby_id=str(payload["lobbyId"]),
                    player_id=str(payload["playerId"]),
                    ready=bool(payload["ready"]),
                )
                return _json_response(self, HTTPStatus.OK, asdict(lobby))

            if path == "/v1/match/start":
                match = SESSION_STORE.start_match(str(payload["lobbyId"]))
                return _json_response(self, HTTPStatus.OK, asdict(match))

            if path == "/v1/match/command":
                match = SESSION_STORE.push_command(
                    match_id=str(payload["matchId"]),
                    command=dict(payload["command"]),
                )
                return _json_response(self, HTTPStatus.OK, asdict(match))

            if path == "/v1/match/frame":
                frame = SESSION_STORE.pull_frame(
                    match_id=str(payload["matchId"]),
                    since_tick=int(payload.get("sinceTick", -1)),
                )
                return _json_response(self, HTTPStatus.OK, frame)

            if path == "/v1/match/end":
                match = SESSION_STORE.end_match(
                    match_id=str(payload["matchId"]),
                    winner_team=str(payload.get("winnerTeam")) if payload.get("winnerTeam") is not None else None,
                )
                return _json_response(self, HTTPStatus.OK, asdict(match))

            if path == "/v2/match/lockstep/create":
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
                result = LOCKSTEP_STORE.create_match(
                    match_id=str(payload["matchId"]),
                    players=list(payload["players"]),
                    config=runtime_config,
                )
                return _json_response(self, HTTPStatus.OK, result)

            if path == "/v2/match/lockstep/command":
                cmd = LockstepTurnCommand(
                    match_id=str(payload["matchId"]),
                    turn=int(payload["turn"]),
                    player_id=str(payload["playerId"]),
                    seq=int(payload["seq"]),
                    command_type=str(payload["commandType"]),
                    payload=dict(payload.get("payload", {})),
                    checksum=str(payload.get("checksum", "")),
                )
                result = LOCKSTEP_STORE.submit_command(cmd)
                return _json_response(self, HTTPStatus.OK, result)

            if path == "/v2/match/power-cast":
                general_id = str(payload["generalId"])
                ability_id = str(payload.get("abilityId", "")) or None
                slot = str(payload.get("slot", "")) or None
                power = _general_power_def(general_id, ability_id=ability_id, slot=slot)
                if power is None:
                    return _json_response(
                        self,
                        HTTPStatus.BAD_REQUEST,
                        {"accepted": False, "reason": "unknown_power"},
                    )

                slot = str(power.get("slot", slot or ""))
                if slot == "passive":
                    return _json_response(
                        self,
                        HTTPStatus.BAD_REQUEST,
                        {"accepted": False, "reason": "passive_not_castable"},
                    )

                target_mode = str(power.get("targetMode", "point"))
                target_pos = payload.get("targetPos")
                target_unit_id = payload.get("targetUnitId")
                if target_mode in ("point", "area"):
                    if not isinstance(target_pos, dict):
                        return _json_response(
                            self,
                            HTTPStatus.BAD_REQUEST,
                            {"accepted": False, "reason": "target_pos_required"},
                        )
                    tx = float(target_pos.get("x", 0.0))
                    ty = float(target_pos.get("y", 0.0))
                    target_pos = {"x": tx, "y": ty}
                elif target_mode == "unit":
                    if not target_unit_id:
                        return _json_response(
                            self,
                            HTTPStatus.BAD_REQUEST,
                            {"accepted": False, "reason": "target_unit_required"},
                        )
                else:
                    target_pos = None
                    target_unit_id = None

                command_payload = {
                    "generalId": general_id,
                    "abilityId": str(power.get("abilityId")),
                    "slot": slot,
                    "targetMode": target_mode,
                    "targetPos": target_pos,
                    "targetUnitId": str(target_unit_id) if target_unit_id else None,
                    "clientTick": int(payload.get("clientTick", 0)),
                }

                match_id = str(payload.get("matchId", "")).strip()
                if match_id and "turn" in payload and "seq" in payload and "playerId" in payload:
                    cmd = LockstepTurnCommand(
                        match_id=match_id,
                        turn=int(payload["turn"]),
                        player_id=str(payload["playerId"]),
                        seq=int(payload["seq"]),
                        command_type="power_cast",
                        payload=command_payload,
                        checksum=str(payload.get("checksum", "")),
                    )
                    accepted = LOCKSTEP_STORE.submit_command(cmd)
                else:
                    accepted = {
                        "accepted": True,
                        "turn": int(payload.get("turn", 0)),
                        "pending": 1,
                    }

                event = event_from_payload(
                    {
                        "eventType": "power.cast",
                        "playerId": str(payload.get("playerId", "local_player")),
                        "mode": str(payload.get("mode", "skirmish")),
                        "payload": {
                            "matchId": match_id or "local_match",
                            "generalId": general_id,
                            "abilityId": str(power.get("abilityId")),
                            "slot": slot,
                            "targetMode": target_mode,
                        },
                    }
                )
                TELEMETRY_STORE.ingest([event])
                return _json_response(
                    self,
                    HTTPStatus.OK,
                    {
                        "accepted": bool(accepted.get("accepted", False)),
                        "lockstep": accepted,
                        "commandType": "power_cast",
                        "command": command_payload,
                    },
                )

            if path == "/v2/match/lockstep/seal-turn":
                bundle = LOCKSTEP_STORE.seal_turn(
                    match_id=str(payload["matchId"]),
                    turn=int(payload["turn"]),
                )
                return _json_response(
                    self,
                    HTTPStatus.OK,
                    {
                        "turn": bundle.turn,
                        "acceptedCommands": bundle.accepted_commands,
                        "droppedCommands": bundle.dropped_commands,
                        "authoritativeHash": bundle.authoritative_hash,
                    },
                )

            if path == "/v2/match/lockstep/hash-report":
                result = LOCKSTEP_STORE.report_hash(
                    match_id=str(payload["matchId"]),
                    turn=int(payload["turn"]),
                    player_id=str(payload["playerId"]),
                    state_hash=str(payload["stateHash"]),
                )
                return _json_response(self, HTTPStatus.OK, result)

            if path == "/v2/match/lockstep/turn-ack":
                result = LOCKSTEP_STORE.ack_turn(
                    match_id=str(payload["matchId"]),
                    turn=int(payload["turn"]),
                    player_id=str(payload["playerId"]),
                )
                return _json_response(self, HTTPStatus.OK, result)

            if path == "/v2/match/lockstep/resync-request":
                result = LOCKSTEP_STORE.resync_window(
                    match_id=str(payload["matchId"]),
                    from_turn=int(payload.get("fromTurn", 0)),
                    to_turn=int(payload.get("toTurn", payload.get("fromTurn", 0))),
                )
                return _json_response(self, HTTPStatus.OK, result)

            if path == "/v2/skins/submit":
                manifest = skin_manifest_from_payload(dict(payload.get("manifest", {})))
                submission = SKIN_CATALOG.submit(manifest)
                if submission.status != "accepted":
                    _emit_integrity_event(
                        event_type="integrity.skin_submission_blocked",
                        player_id=str(payload.get("playerId", "creator_unknown")),
                        item_id=manifest.package_id,
                        violation_type="skin_submission_rejected",
                        action_taken="blocked_globally",
                        extra_payload={"reasons": submission.reasons},
                    )
                return _json_response(self, HTTPStatus.OK, asdict(submission))

            if path == "/v2/onboarding/step-complete":
                result = ONBOARDING_STORE.complete_step(
                    player_id=str(payload["playerId"]),
                    step_id=str(payload["stepId"]),
                    skill_signals=dict(payload.get("skillSignals", {})),
                )
                fire_mode = str(payload.get("mode", "onboarding"))
                event = event_from_payload(
                    {
                        "eventType": "onboarding.step_complete",
                        "playerId": str(payload["playerId"]),
                        "mode": fire_mode,
                        "payload": {
                            "trackId": result["state"]["trackId"],
                            "completedStep": result["completedStep"],
                            "nextStep": result["nextStep"],
                            "completion": result["state"]["completion"],
                        },
                    }
                )
                TELEMETRY_STORE.ingest([event])
                return _json_response(self, HTTPStatus.OK, result)

            if path == "/v2/assets/submit":
                manifest = asset_manifest_from_payload(dict(payload.get("manifest", {})))
                result = ASSET_PACKAGE_STORE.submit(manifest)
                event_type = "art_pipeline.accepted" if result.get("accepted", False) else "art_pipeline.rejected"
                event = event_from_payload(
                    {
                        "eventType": event_type,
                        "playerId": str(payload.get("playerId", "artist_unknown")),
                        "mode": "art_pipeline",
                        "payload": {
                            "packageId": manifest.packageId,
                            "factionScope": manifest.factionScope,
                            "sourceType": manifest.sourceType,
                            "licenseClass": manifest.licenseClass,
                            "valid": bool(result.get("validation", {}).get("valid", False)),
                        },
                    }
                )
                TELEMETRY_STORE.ingest([event])
                return _json_response(self, HTTPStatus.OK, result)

            if path == "/v2/battlepass/claim":
                claim = LIVEOPS_STORE.claim_battle_pass(
                    player_id=str(payload["playerId"]),
                    tier=int(payload["tier"]),
                    track=str(payload["track"]),
                    earned_xp=int(payload.get("earnedXp", 0)),
                    skill_objective_xp=int(payload.get("skillObjectiveXp", 0)),
                    premium_owned=bool(payload.get("premiumOwned", False)),
                )
                return _json_response(self, HTTPStatus.OK, claim)

            if path == "/v2/store/purchase":
                purchase = LIVEOPS_STORE.purchase_offer(
                    player_id=str(payload["playerId"]),
                    offer_id=str(payload["offerId"]),
                    quantity=int(payload.get("quantity", 1)),
                    currency=str(payload.get("currency", "premium_credits")),
                )
                if not purchase.get("purchased", False) and purchase.get("integrityEvent"):
                    integrity_event = dict(purchase["integrityEvent"])
                    _emit_integrity_event(
                        event_type="integrity.store_purchase_blocked",
                        player_id=str(payload.get("playerId", "unknown")),
                        item_id=str(payload.get("offerId", "unknown")),
                        violation_type=str(integrity_event.get("violationType", "unknown")),
                        action_taken=str(integrity_event.get("actionTaken", "blocked_globally")),
                        match_id=str(integrity_event.get("matchId", "store")),
                    )
                return _json_response(self, HTTPStatus.OK, purchase)

            if path == "/v1/season/apply-result":
                progress_data = payload["seasonProgress"]
                progress = SeasonProgress(
                    seasonId=str(progress_data["seasonId"]),
                    rank=str(progress_data["rank"]),
                    divisionPoints=int(progress_data["divisionPoints"]),
                    passTier=int(progress_data["passTier"]),
                    missionProgress=dict(progress_data.get("missionProgress", {})),
                )
                updated = apply_ranked_result(
                    progress,
                    won=bool(payload["won"]),
                    performance_score=int(payload.get("performanceScore", 50)),
                )
                return _json_response(self, HTTPStatus.OK, asdict(updated))

            if path == "/v1/kpi/pre-alpha":
                kpi = PreAlphaKPI(
                    day1_return_rate=float(payload["day1ReturnRate"]),
                    onboarding_completion_rate=float(payload["onboardingCompletionRate"]),
                    replay_view_rate=float(payload["replayViewRate"]),
                    average_matches_per_session=float(payload["averageMatchesPerSession"]),
                )
                return _json_response(self, HTTPStatus.OK, asdict(evaluate_pre_alpha(kpi)))

            if path == "/v1/kpi/alpha":
                kpi = AlphaKPI(
                    day7_retention=float(payload["day7Retention"]),
                    ranked_conversion_rate=float(payload["rankedConversionRate"]),
                    mode_split=dict(payload["modeSplit"]),
                    queue_time_by_region_sec=dict(payload["queueTimeByRegionSec"]),
                )
                return _json_response(self, HTTPStatus.OK, asdict(evaluate_alpha(kpi)))

            if path == "/v1/kpi/economy":
                kpi = EconomyKPI(
                    cosmetic_attach_rate=float(payload["cosmeticAttachRate"]),
                    non_spender_retention_parity=float(payload["nonSpenderRetentionParity"]),
                    integrity_violations=int(payload["integrityViolations"]),
                )
                return _json_response(self, HTTPStatus.OK, asdict(evaluate_economy(kpi)))

            if path == "/v1/rivalry/update":
                updated = SERVICE.update_rivalry_record(
                    team_id=payload["teamId"],
                    opponent_team_id=payload["opponentTeamId"],
                    won=bool(payload["won"]),
                )
                return _json_response(self, HTTPStatus.OK, asdict(updated))

            if path == "/v1/economy/validate-item":
                item = MonetizationItem(
                    item_id=payload["itemId"],
                    item_type=payload["itemType"],
                    modifies_stats=bool(payload.get("modifiesStats", False)),
                    modifies_timing=bool(payload.get("modifiesTiming", False)),
                    modifies_visibility=bool(payload.get("modifiesVisibility", False)),
                    modifies_economy=bool(payload.get("modifiesEconomy", False)),
                    modifies_matchmaking=bool(payload.get("modifiesMatchmaking", False)),
                    modifies_pathing=bool(payload.get("modifiesPathing", False)),
                )
                validation = SERVICE.validate_monetization(item)
                if not bool(validation.get("allowed", False)):
                    _emit_integrity_event(
                        event_type="integrity.monetization_blocked",
                        player_id=str(payload.get("playerId", "system")),
                        item_id=str(payload["itemId"]),
                        violation_type="economy_policy_violation",
                        action_taken="blocked_globally",
                        extra_payload={"reasons": validation.get("reasons", [])},
                    )
                return _json_response(self, HTTPStatus.OK, validation)

            if path == "/v1/anti-smurf/score":
                signal = AntiSmurfSignal(
                    account_age_days=int(payload["accountAgeDays"]),
                    win_rate_last_20=float(payload["winRateLast20"]),
                    mechanics_percentile=float(payload["mechanicsPercentile"]),
                    surrender_rate=float(payload["surrenderRate"]),
                )
                return _json_response(self, HTTPStatus.OK, SERVICE.anti_smurf(signal))

            if path == "/v1/clutch/loan":
                state = EconomyState(
                    resources=int(payload["resources"]),
                    income_per_minute=int(payload["incomePerMinute"]),
                    debt=int(payload.get("debt", 0)),
                    overclock_active=bool(payload.get("overclockActive", False)),
                )
                amount = int(payload["requestedAmount"])
                return _json_response(self, HTTPStatus.OK, SERVICE.clutch_loan(state, amount))

            if path == "/v1/clutch/overclock":
                state = EconomyState(
                    resources=int(payload["resources"]),
                    income_per_minute=int(payload["incomePerMinute"]),
                    debt=int(payload.get("debt", 0)),
                    overclock_active=bool(payload.get("overclockActive", False)),
                )
                return _json_response(self, HTTPStatus.OK, SERVICE.clutch_overclock(state))

            replay_match_id = _extract_match(path, r"/v2/replay/([^/]+)/audit")
            if replay_match_id is not None:
                turn = int(payload.get("turn", 0))
                report = LOCKSTEP_STORE.audit_turn(replay_match_id, turn)
                return _json_response(self, HTTPStatus.OK, report)

            result_match_id = _extract_match(path, r"/v2/match/([^/]+)/result")
            if result_match_id is not None:
                result = LOCKSTEP_STORE.end_match(
                    match_id=result_match_id,
                    winner_team=str(payload.get("winnerTeam")) if payload.get("winnerTeam") is not None else None,
                )
                return _json_response(self, HTTPStatus.OK, result)

            return _json_response(self, HTTPStatus.NOT_FOUND, {"error": "not_found"})

        except (KeyError, ValueError, TypeError, json.JSONDecodeError) as exc:
            return _json_response(
                self,
                HTTPStatus.BAD_REQUEST,
                {"error": "bad_request", "details": str(exc)},
            )

    def log_message(self, format: str, *args: object) -> None:
        # Silence default noisy server logs in local runs.
        return


def main() -> None:
    host = os.environ.get("RTS_PMF_HOST", "127.0.0.1")
    port = int(os.environ.get("RTS_PMF_PORT", "8080"))
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"RTS PMF API listening on http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
