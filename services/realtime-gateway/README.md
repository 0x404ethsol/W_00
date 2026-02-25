# realtime-gateway

Deterministic lockstep websocket service for online matches.

## Responsibilities

1. Accept turn commands over WebSocket.
2. Validate sequence ordering and player membership.
3. Seal authoritative turn bundles and hashes.
4. Broadcast turn acknowledgements and desync notices.
5. Persist replay/audit references.

## Compatibility

This service aligns with Python API `/v2/*` control plane and lockstep primitives in `src/rts_pmf/lockstep.py`.

## Run

```bash
pip install websockets
PYTHONPATH=src python services/realtime-gateway/server.py
```

Endpoint:
- `ws://127.0.0.1:8090/v2/match/{matchId}/lockstep?playerId={playerId}`

## Protocol Surface

- `turn_commands`
  - payload: `{ commands: [{ turn, seq, commandType, payload, checksum? }], sealAfterSubmit? }`
  - response: `turn_ack`, optional broadcast `turn_bundle`
- `turn_ack`
  - payload: `{ turn }`
  - broadcast response: `turn_ack`
- `hash_report`
  - payload: `{ turn, stateHash }`
  - response: `hash_report_ack`; mismatch broadcasts `desync_notice`
- `resync_request`
  - payload: `{ fromTurn, toTurn }`
  - response: `resync_bundle`
- `match_end`
  - payload: `{ winnerTeam }`
  - broadcast response: `match_end`
