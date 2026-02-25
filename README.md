# RTS PMF Core Implementation

This repository contains an implementation scaffold for a competitive-first RTS backend/domain layer aligned to:
- `1v1`, `2v2`, `3v3` ranked cores
- cosmetics-only progression integrity
- replay-driven mastery and PMF instrumentation
- queue health and anti-smurf protection
- deterministic replay and state-hash verification
- browser command console and playable battlefield prototype served by the API
- v2 lockstep/replay-audit/skin-catalog API foundations
- expanded alpha map pool (16 maps total)
- explicit map-size buckets (`small`, `medium`, `large`) with in-game filtering
- faction gameplay layer with original unit identities and production/stat tuning
- 4-faction general command catalog (`3` generals per faction) with art profile metadata
- onboarding skill-path APIs and client route (`/onboarding.html`)
- Unicorn-ready marketing landing route (`/landing/`) backed by API content payloads

## Included

- Core interfaces/types:
  - `QueueRequest`
  - `MatchSeed`
  - `DoctrineLoadout`
  - `PostMatchPerformance`
  - `RivalryRecord`
  - `SeasonProgress`
  - `EconomyIntegrityPolicy`
  - `GeneralArtProfile`
  - `AssetPackageManifest`
  - `OnboardingTrackState`
- Mode-aware MMR and role-aware team assembly
- Doctrine validation and ranked-safe mutator checks
- Post-match execution scoring and style XP
- Rivalry tracking and replay-to-lesson extraction
- Clutch economy safety rails
- Queue health manager (search windows + low-concurrency incentives)
- Anti-smurf confidence scoring
- Deterministic replay reducer + state hash utilities
- In-memory parity scenario store and lobby/match session lifecycle APIs
- Deterministic turn-bundle lockstep store with authoritative hash audits
- Realtime lockstep gateway orchestration (`turn_commands`, `turn_ack`, `hash_report`, `resync_request`)
- Curated skin mod manifest validation and ranked-safe catalog primitives
- Optional HMAC skin package signing (`RTS_PMF_SKIN_SIGNING_SECRET`) for ranked integrity hardening
- 8-week cosmetics+lore battle pass model and single-premium-currency store offers
- Integrity policy and purchase auditing endpoints for no-pay-to-win enforcement
- Map originality similarity gate primitives and audit CLI
- Asset governance validation (license/source/originality/ranked-visual-safe gates)
- Minimal JSON API server (stdlib)
- Browser gameplay runtime modules for economy, production, combat, objectives, and AI skirmish
- Control groups expanded to full `0-9`
- Original-IP cosmetic skin system with selectable team themes and damage-state material rendering
- General selection controls in gameplay setup (`Team A/B Faction + General`)
- Unit tests for fairness, integrity, queue reliability, and match-length guardrails
- Docker + Compose runtime and CI workflow
- Woo hive reliability runtime tools (agent registry, self-heal loop, skill utility logs)

## Run tests

```bash
cd /Users/0x404/Documents/Woo
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## Smoke test (local + browser captures)

```bash
cd /Users/0x404/Documents/Woo
./runtime/qa/run_local_smoke.sh
```

This writes screenshots and logs into `/Users/0x404/Documents/Woo/runtime/qa/`.

## Run API server

```bash
cd /Users/0x404/Documents/Woo
PYTHONPATH=src python3 -m rts_pmf.api
```

Server listens on `http://127.0.0.1:8080`.

Open the command console at `http://127.0.0.1:8080`.
Open the playable map/gameplay route at `http://127.0.0.1:8080/game.html`.
Open onboarding skill-path route at `http://127.0.0.1:8080/onboarding.html`.
Open landing route at `http://127.0.0.1:8080/landing/`.

## Run realtime gateway (optional)

```bash
cd /Users/0x404/Documents/Woo
pip install websockets
PYTHONPATH=src python3 services/realtime-gateway/server.py
```

Gateway listens on `ws://127.0.0.1:8090/v2/match/<matchId>/lockstep?playerId=<id>`.

## Woo hive runtime bootstrap/control

```bash
cd /Users/0x404/Documents/Woo
PYTHONPATH=src python3 runtime/tools/bootstrap_hive_runtime.py
PYTHONPATH=src python3 runtime/tools/hive_control_loop.py
PYTHONPATH=src python3 runtime/tools/hive_nightly_compact.py
```

See `/Users/0x404/Documents/Woo/docs/hive_reliability_v3.md` for the contract details.
See `/Users/0x404/Documents/Woo/docs/openclaw_upgrade_ensemble_swarm_v2026_2_24.md` for the pinned OpenClaw upgrade + ensemble/swarm rollout.

## Qwen3 ensemble model build

```bash
cd /Users/0x404/Documents/Woo
./runtime/tools/create_qwen3_ensemble.sh
```

## VPS upgrade + verification

```bash
cd /Users/0x404/Documents/Woo
./ops/vps/upgrade_openclaw_v2026_2_24.sh
./ops/vps/deploy_woo_v41.sh
./ops/vps/verify_woo_runtime.sh
```

## Run with Docker

```bash
cd /Users/0x404/Documents/Woo
/Applications/Docker.app/Contents/Resources/bin/docker compose up --build -d
```

Then open `http://127.0.0.1:8080`.

Stop:

```bash
/Applications/Docker.app/Contents/Resources/bin/docker compose down
```

Docker smoke helper:

```bash
cd /Users/0x404/Documents/Woo
./runtime/qa/run_docker_smoke.sh
```

## Make targets

```bash
make test
make run
make docker-build
make docker-up
make docker-down
```
