# EPIC Max-Scope Execution Layer

This document captures the implementation-first parts of the max-scope plan now wired into this repository and local skill environment.

## Skill Ingestion Status

Installed namespaced skill sets:

- `agx__*` from `sickn33/antigravity-awesome-skills`
- `omx__*` from `omer-metin/skills-for-antigravity`
- local meta-skills:
  - `ralph-rts-planner`
  - `ralph-rts-orchestrator`

Operational note: restart Codex to load newly installed skills.

## Lane Model

- Lane A Gameplay Systems
- Lane B Multiplayer / Determinism
- Lane C Rendering / VFX / Performance
- Lane D Maps / Balance
- Lane E UI / HUD / UX
- Lane F Economy / Live-ops / Retention
- Lane G QA / Parity / Telemetry

## Governance Rules

1. Source-of-truth precedence:
   - `docs/parity/*`
   - `docs/roadmap.md`
   - implementation contracts in `src/rts_pmf/*`
2. Reject any design that violates clean-room originality.
3. Reject any ranked-impacting monetization (stats/timing/vision).
4. If visual ambition conflicts with deterministic correctness, correctness wins.

## New Foundation Surfaces

- `src/rts_pmf/lockstep.py`
  - deterministic turn bundle sealing
  - authoritative hash stream and audit primitives
- `src/rts_pmf/realtime_gateway.py`
  - websocket message orchestration for lockstep lanes
  - envelope routing for `turn_commands`, `turn_ack`, `hash_report`, and `resync_request`
- `src/rts_pmf/skins.py`
  - curated skin manifest validation
  - ranked-safe catalog projection
- `src/rts_pmf/map_originality.py`
  - topology similarity and originality gate reports
- API additions in `src/rts_pmf/api.py` under `/v2/*`.

## Map Program Progress

- Map pool expanded to 16 entries in `web/maps/manifest.json`.
- Generation script: `runtime/tools/generate_alpha_map_pack.py`.
- Originality audit script: `runtime/tools/map_originality_audit.py`.
- Map metadata now includes explicit size classes (`small`, `medium`, `large`) and gameplay setup filtering.

## Gameplay Feel Progress

- Faction tuning layer implemented in `web/rts/factions.js` and integrated into sim runtime.
- Full `0-9` control groups implemented for command throughput parity targets.

## Art + Onboarding Addendum Progress

- Added launch general command catalog metadata (4 factions x 3 generals) in `src/rts_pmf/generals_art.py`.
- Added onboarding skill-path runtime in `src/rts_pmf/onboarding.py` and frontend route `web/onboarding.html`.
- Added marketing landing route for Unicorn export integration under `web/landing/*`.
- Added art package governance checks in `src/rts_pmf/asset_pipeline.py` with API endpoints for submission and catalog.
- Added art direction artifacts under `docs/art/*` (art bible, identity sheets, HUD design system, governance).
