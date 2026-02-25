# Network and Determinism Spec

## Source Taxonomy Inputs
- `GameNetwork/FrameData*`
- `GameNetwork/NetCommand*`
- `GameNetwork/Transport*`

## Web Runtime Contracts
```text
RuntimeCommand
- tick
- playerId
- selectedIds
- commandType
- targetPos
- targetUnitId
- queue

FrameSnapshot
- tick
- stateHash
- resourcesByPlayer
- unitCountsByPlayer
- objectiveOwnership
```

## API Surfaces
- `/v1/replay/import-reference`
- `/v1/replay/parity-report`
- `/v1/match/state-hash-stream`
- `/v2/replay/import-reference`
- `/v2/replay/parity-report`
- `/v2/match/state-hash-stream`
- `/v1/lobby/create`, `/v1/lobby/join`, `/v1/lobby/ready`
- `/v1/match/start`, `/v1/match/command`, `/v1/match/frame`, `/v1/match/end`
- `/v2/match/lockstep/turn-ack`
- `/v2/match/lockstep/resync-request`

## Realtime Socket Surface
- `WS /v2/match/{matchId}/lockstep?playerId={playerId}`
- message types:
  - `turn_commands`
  - `turn_ack`
  - `hash_report`
  - `resync_request`
  - `match_end`

## Determinism Requirements
1. Identical command stream should yield identical final state hash.
2. Snapshot stream ingestion supports parity diagnostics over time.
3. Parity report compares candidate replay against imported reference scenario tolerances.

## Acceptance
- Determinism endpoint reports stable hashes for repeated runs.
- Session endpoints maintain lobby->match lifecycle in memory.
