# Implementation Snapshot

This codebase operationalizes the PMF-first RTS plan as executable backend/domain primitives plus a playable browser battlefield slice.

## Implemented Plan Areas

## Ranked Modes
- `1v1`, `2v2`, `3v3` typed in `QueueMode`.
- Team size and mode-specific matchmaking behavior in `/src/rts_pmf/matchmaking.py`.

## Addictive Systems
- Power spike windows: `/src/rts_pmf/pacing.py`
- Doctrine draft and ranked-safe mutators: `/src/rts_pmf/doctrine.py`
- Map objective layer: `/src/rts_pmf/objectives.py`
- Team synergy ultimates: `/src/rts_pmf/synergy.py`
- Execution score + style XP: `/src/rts_pmf/scoring.py`
- Rivalry system: `/src/rts_pmf/rivalry.py`
- Replay-to-lesson engine: `/src/rts_pmf/replay_lessons.py`
- Queue roles and health manager: `/src/rts_pmf/matchmaking.py`, `/src/rts_pmf/queue_health.py`
- Clutch economy mechanics: `/src/rts_pmf/clutch_economy.py`

## Interface Contracts
Canonical interfaces implemented in `/src/rts_pmf/models.py`:
- `QueueRequest`
- `MatchSeed`
- `DoctrineLoadout`
- `PostMatchPerformance`
- `RivalryRecord`
- `SeasonProgress`
- `EconomyIntegrityPolicy`

## PMF and Integrity
- KPI models and target checks: `/src/rts_pmf/kpi.py`
- Cosmetics-only integrity checks: `/src/rts_pmf/economy.py`
- Anti-smurf confidence model: `/src/rts_pmf/anti_smurf.py`

## API Endpoints
Available via `/src/rts_pmf/api.py`:
- `GET /` (browser command console)
- `GET /game.html` (playable RTS battlefield)
- `POST /v1/queue/enqueue`
- `POST /v1/queue/evaluate`
- `POST /v1/match/assemble`
- `POST /v1/match/seed`
- `POST /v1/doctrine/validate`
- `POST /v1/performance/score`
- `POST /v1/replay/lessons`
- `POST /v1/replay/build`
- `POST /v1/replay/verify-determinism`
- `POST /v1/replay/state-hash`
- `POST /v1/replay/import-reference`
- `POST /v1/replay/parity-report`
- `POST /v1/match/state-hash-stream`
- `POST /v2/replay/import-reference`
- `POST /v2/replay/parity-report`
- `POST /v2/match/state-hash-stream`
- `POST /v1/telemetry/events`
- `GET /v1/telemetry/stats`
- `GET /v2/battlepass/current`
- `POST /v2/battlepass/claim`
- `GET /v2/store/offers`
- `POST /v2/store/purchase`
- `GET /v2/integrity/policy`
- `GET /v2/generals/art-profiles`
- `GET /v2/generals/release-calendar`
- `GET /v2/onboarding/current`
- `POST /v2/onboarding/step-complete`
- `GET /v2/landing/content`
- `POST /v2/assets/submit`
- `GET /v2/assets/catalog`
- `POST /v1/lobby/create`
- `POST /v1/lobby/join`
- `POST /v1/lobby/ready`
- `POST /v1/match/start`
- `POST /v1/match/command`
- `POST /v1/match/frame`
- `POST /v1/match/end`
- `POST /v1/season/apply-result`
- `POST /v1/kpi/pre-alpha`
- `POST /v1/kpi/alpha`
- `POST /v1/kpi/economy`
- `POST /v1/rivalry/update`
- `GET /v1/economy/policy`
- `POST /v1/economy/validate-item`
- `POST /v1/anti-smurf/score`
- `POST /v1/clutch/loan`
- `POST /v1/clutch/overclock`
- `POST /v2/queue/ticket`
- `POST /v2/match/lockstep/create`
- `POST /v2/match/lockstep/command`
- `POST /v2/match/lockstep/seal-turn`
- `POST /v2/match/lockstep/hash-report`
- `POST /v2/match/lockstep/turn-ack`
- `POST /v2/match/lockstep/resync-request`
- `POST /v2/replay/{matchId}/audit`
- `POST /v2/match/{matchId}/result`
- `POST /v2/skins/submit`
- `GET /v2/skins/catalog`

## Notes
- The web runtime under `/web/rts/` now includes map runtime, production, economy, combat, objectives, AI pressure, and deterministic hash capture.
- Map catalog metadata now includes explicit `small` / `medium` / `large` buckets with setup-panel filtering in `/web/game.html` and `/web/game.js`.
- Faction gameplay tuning (`iron_republic`, `dust_raiders`, `midnight_foundry`, `glacial_front`) is wired into production costs/timings and unit stat envelopes in `/web/rts/factions.js` and `/web/rts/sim-core.js`.
- Control groups now support full `0-9` slots in `/web/rts/input.js`.
- `/web/rts/skins.js` defines original unit/building skin themes and keeps silhouettes fixed for competitive readability.
- `src/rts_pmf/lockstep.py` introduces deterministic turn bundles and authoritative hash auditing primitives.
- `src/rts_pmf/realtime_gateway.py` adds lockstep websocket message orchestration for `turn_commands`, `turn_ack`, `hash_report`, and `resync_request`.
- `src/rts_pmf/skins.py` introduces curated skin manifest validation and ranked-safe catalog state.
- Skin submissions support optional HMAC verification via `RTS_PMF_SKIN_SIGNING_SECRET`.
- Ranked skin loading now requires approved + signature-verified submissions (`ranked_allowed`).
- `src/rts_pmf/monetization_liveops.py` provides 8-week battle pass cadence, single-premium-currency shop offers, and integrity event tracking.
- `src/rts_pmf/generals_art.py` provides 12 launch generals (4 factions x 3) plus art profile and release-calendar payloads.
- `src/rts_pmf/onboarding.py` provides Commander Trials state machine for client + skill-path onboarding flow.
- `src/rts_pmf/asset_pipeline.py` provides license/source/originality/ranked-visual-safe validation for art packages.
- `src/rts_pmf/map_originality.py` introduces map topology similarity scoring for originality gating.
- `runtime/tools/map_originality_audit.py` provides a CLI originality check against the current map pool.
- `packages/sim-core-ts/src/*` now includes deterministic fixed-point helpers, seeded RNG, command ordering reducer, and stable hashing primitives.
- `web/landing/*` provides the marketing landing layer intended for Unicorn export integration.
- `web/onboarding.*` provides the RTS-first onboarding client route tied to `/v2/onboarding/*` APIs.
- `web/rts/generals.js` + setup controls in `web/game.html`/`web/game.js` provide Team A/B general selection UI and telemetry payload wiring.
- `web/rts/generals.js` now also defines general-specific production/unit/team tuning overlays applied in `web/rts/sim-core.js` (cost/build-time, stat envelopes, synergy/loan/bounty tuning).
- This remains a clean-room original-IP prototype: source repos are behavior references only.
- Docker runtime is provided in `/Dockerfile` and `/docker-compose.yml`.
