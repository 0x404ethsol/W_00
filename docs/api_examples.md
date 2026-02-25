# API Examples

## Enqueue player

```bash
curl -X POST http://127.0.0.1:8080/v1/queue/enqueue \
  -H 'Content-Type: application/json' \
  -d '{
    "playerId": "p1",
    "mode": "2v2",
    "partyId": null,
    "region": "us-east",
    "roleIntent": "macro_anchor",
    "factionPool": ["atlas_legion"],
    "mapVetoes": ["crossfire_valley"]
  }'
```

## Determinism verification

```bash
curl -X POST http://127.0.0.1:8080/v1/replay/verify-determinism \
  -H 'Content-Type: application/json' \
  -d '{
    "header": {
      "simVersion": "0.1.0",
      "mapHash": "classic_plateau_v1",
      "rulesChecksum": "rules-2026-02-16",
      "seed": "seed-42",
      "mode": "2v2"
    },
    "commands": [
      {"tick":1,"playerId":"p1","commandType":"gather","payload":{"amount":140},"localSequence":1},
      {"tick":2,"playerId":"p2","commandType":"gather","payload":{"amount":140},"localSequence":1},
      {"tick":3,"playerId":"p1","commandType":"train_unit","payload":{"cost":90,"count":1},"localSequence":2}
    ],
    "metadata": {"winner":"team_a","duration":21.4},
    "runs": 5
  }'
```

## Assemble match

```bash
curl -X POST http://127.0.0.1:8080/v1/match/assemble \
  -H 'Content-Type: application/json' \
  -d '{"mode":"2v2"}'
```

## Validate doctrine

```bash
curl -X POST http://127.0.0.1:8080/v1/doctrine/validate \
  -H 'Content-Type: application/json' \
  -d '{
    "doctrineId": "precision_strike",
    "perkChoices": ["faster_scan", "target_paint"],
    "cosmeticSetId": "set_01",
    "version": 1
  }'
```

## Score post-match

```bash
curl -X POST http://127.0.0.1:8080/v1/performance/score \
  -H 'Content-Type: application/json' \
  -d '{
    "unspentResourceRatio": 0.18,
    "effectiveApm": 165,
    "scoutingUptime": 0.56,
    "teamPingResponseTimeSec": 2.4,
    "controlGroupUsage": 0.72,
    "missedSupplyBlocks": 1,
    "antiAirReactionFailures": 0
  }'
```

## Ingest telemetry events

```bash
curl -X POST http://127.0.0.1:8080/v1/telemetry/events \
  -H 'Content-Type: application/json' \
  -d '{
    "events": [
      {"eventType":"match.lifecycle","playerId":"p1","mode":"2v2","payload":{"phase":"start"}},
      {"eventType":"combat.exchange","playerId":"p1","mode":"2v2","payload":{"value":34}}
    ]
  }'
```

## Evaluate alpha KPI gate

```bash
curl -X POST http://127.0.0.1:8080/v1/kpi/alpha \
  -H 'Content-Type: application/json' \
  -d '{
    "day7Retention": 0.24,
    "rankedConversionRate": 0.52,
    "modeSplit": {"1v1":0.34,"2v2":0.33,"3v3":0.33},
    "queueTimeByRegionSec": {"us-east": 120, "eu-west": 145}
  }'
```

## Import parity reference replay

```bash
curl -X POST http://127.0.0.1:8080/v1/replay/import-reference \
  -H 'Content-Type: application/json' \
  -d '{
    "scenario": {
      "scenarioId": "midgame-spike-window",
      "expectedWindow": {"duration": 18.5},
      "tolerances": {"duration": 2.0, "command_count": 4},
      "notes": "midgame lane pressure baseline"
    },
    "replay": {
      "header": {
        "simVersion": "0.2.0",
        "mapHash": "frontline_crucible",
        "rulesChecksum": "frontline-proto-rules",
        "seed": "ref-seed-1",
        "mode": "1v1"
      },
      "commands": [
        {"tick":1,"playerId":"p1","commandType":"gather","payload":{"amount":120},"localSequence":1},
        {"tick":2,"playerId":"p1","commandType":"train_unit","payload":{"cost":90,"count":1},"localSequence":2}
      ],
      "metadata": {"duration": 18.5}
    }
  }'
```

## Generate parity report

```bash
curl -X POST http://127.0.0.1:8080/v1/replay/parity-report \
  -H 'Content-Type: application/json' \
  -d '{
    "scenarioId": "midgame-spike-window",
    "replay": {
      "header": {
        "simVersion": "0.2.0",
        "mapHash": "frontline_crucible",
        "rulesChecksum": "frontline-proto-rules",
        "seed": "candidate-seed-1",
        "mode": "1v1"
      },
      "commands": [
        {"tick":1,"playerId":"p1","commandType":"gather","payload":{"amount":120},"localSequence":1},
        {"tick":2,"playerId":"p1","commandType":"train_unit","payload":{"cost":90,"count":1},"localSequence":2}
      ],
      "metadata": {"duration": 19.1}
    }
  }'
```

## Stream state hashes

```bash
curl -X POST http://127.0.0.1:8080/v1/match/state-hash-stream \
  -H 'Content-Type: application/json' \
  -d '{
    "matchId": "local_match_001",
    "hashes": ["a1b2c3d4", "e5f60718"]
  }'
```

## Lobby and match lifecycle

```bash
curl -X POST http://127.0.0.1:8080/v1/lobby/create \
  -H 'Content-Type: application/json' \
  -d '{"mode":"2v2","hostPlayerId":"p1"}'

curl -X POST http://127.0.0.1:8080/v1/lobby/join \
  -H 'Content-Type: application/json' \
  -d '{"lobbyId":"lob_xxxxx","playerId":"p2"}'

curl -X POST http://127.0.0.1:8080/v1/lobby/ready \
  -H 'Content-Type: application/json' \
  -d '{"lobbyId":"lob_xxxxx","playerId":"p1","ready":true}'

curl -X POST http://127.0.0.1:8080/v1/match/start \
  -H 'Content-Type: application/json' \
  -d '{"lobbyId":"lob_xxxxx"}'
```

## V2 queue ticket

```bash
curl -X POST http://127.0.0.1:8080/v2/queue/ticket \
  -H 'Content-Type: application/json' \
  -d '{
    "playerId": "p1",
    "mode": "1v1",
    "partyId": null,
    "region": "us-east",
    "roleIntent": "macro_anchor",
    "mapSizePreference": "medium",
    "factionPool": ["atlas_legion", "nomad_combine"],
    "mapVetoes": []
  }'
```

## V2 lockstep lifecycle

```bash
curl -X POST http://127.0.0.1:8080/v2/match/lockstep/create \
  -H 'Content-Type: application/json' \
  -d '{
    "matchId":"mat_alpha_001",
    "players":["p1","p2"],
    "runtimeConfig":{
      "tickRate":30,
      "turnMs":100,
      "commandDelayTurns":2,
      "hashEveryTicks":30,
      "rulesChecksum":"frontline-proto-rules",
      "mapId":"red_rock_frontier",
      "weatherProfile":"clear"
    }
  }'

curl -X POST http://127.0.0.1:8080/v2/match/lockstep/command \
  -H 'Content-Type: application/json' \
  -d '{
    "matchId":"mat_alpha_001",
    "turn":1,
    "playerId":"p1",
    "seq":1,
    "commandType":"move",
    "payload":{"x":420,"y":300}
  }'

curl -X POST http://127.0.0.1:8080/v2/match/lockstep/seal-turn \
  -H 'Content-Type: application/json' \
  -d '{"matchId":"mat_alpha_001","turn":1}'

curl -X POST http://127.0.0.1:8080/v2/match/lockstep/turn-ack \
  -H 'Content-Type: application/json' \
  -d '{"matchId":"mat_alpha_001","turn":1,"playerId":"p1"}'

curl -X POST http://127.0.0.1:8080/v2/match/lockstep/resync-request \
  -H 'Content-Type: application/json' \
  -d '{"matchId":"mat_alpha_001","fromTurn":0,"toTurn":8}'
```

## V2 skin submission

```bash
curl -X POST http://127.0.0.1:8080/v2/skins/submit \
  -H 'Content-Type: application/json' \
  -d '{
    "manifest": {
      "packageId":"atlas_reactor_skin_pack",
      "version":"1.0.0",
      "factionScope":"atlas_legion",
      "unitOverrides":[{"unitId":"tank","silhouetteDelta":0.05}],
      "materialOverrides":[{"materialId":"tank_body","shader":"pbr_lit"}],
      "signature":"sha256:0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"
    }
  }'
```

## V2 battle pass

```bash
curl "http://127.0.0.1:8080/v2/battlepass/current?playerId=p1"

curl -X POST http://127.0.0.1:8080/v2/battlepass/claim \
  -H 'Content-Type: application/json' \
  -d '{
    "playerId":"p1",
    "tier":2,
    "track":"free",
    "earnedXp":700,
    "skillObjectiveXp":150,
    "premiumOwned":false
  }'
```

## V2 store and integrity policy

```bash
curl http://127.0.0.1:8080/v2/store/offers

curl -X POST http://127.0.0.1:8080/v2/store/purchase \
  -H 'Content-Type: application/json' \
  -d '{
    "playerId":"p1",
    "offerId":"offer_unit_skin_alpha",
    "quantity":1,
    "currency":"premium_credits"
  }'

curl http://127.0.0.1:8080/v2/integrity/policy
```

## V2 generals catalog and release calendar

```bash
curl http://127.0.0.1:8080/v2/generals/art-profiles

curl http://127.0.0.1:8080/v2/generals/release-calendar
```

## V2 onboarding flow

```bash
curl "http://127.0.0.1:8080/v2/onboarding/current?playerId=pilot_alpha"

curl -X POST http://127.0.0.1:8080/v2/onboarding/step-complete \
  -H 'Content-Type: application/json' \
  -d '{
    "playerId":"pilot_alpha",
    "stepId":"account_bootstrap",
    "mode":"onboarding",
    "skillSignals":{"macro":0.72,"scouting":0.64}
  }'
```

## V2 landing content payload

```bash
curl http://127.0.0.1:8080/v2/landing/content
```

## V2 art package submission

```bash
curl -X POST http://127.0.0.1:8080/v2/assets/submit \
  -H 'Content-Type: application/json' \
  -d '{
    "playerId":"artist_01",
    "manifest":{
      "packageId":"pkg_iron_republic_tanks_01",
      "licenseClass":"commercial_marketplace",
      "sourceType":"licensed_base",
      "factionScope":"iron_republic",
      "originalityScore":0.84,
      "rankedVisualSafe":true,
      "proofRef":"invoice://market/12345"
    }
  }'

curl http://127.0.0.1:8080/v2/assets/catalog
```
