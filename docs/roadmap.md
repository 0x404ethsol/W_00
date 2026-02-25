# PMF RTS Delivery Roadmap (Implemented Baseline + Next Build)

## M1 (Weeks 1-4) - Competitive Design Lock
Status: implemented as domain modules and contracts.
- Ranked modes (`1v1`, `2v2`, `3v3`) and queue model.
- Doctrine validation and ranked-safe mutator checks.
- Objective set guardrails and match seed generation.
- Queue health manager with low-concurrency incentives.
- Max-scope skill ingestion layer with namespaced external game skills and local Ralph meta-skills.
- v2 lockstep protocol foundation and curated skin mod validation endpoints.

## M2 (Weeks 5-8) - Core Loops Playable
Status: playable browser slice implemented (`/web/game.html` + `/web/rts/*`).
- Match assembly with role-aware teams and party constraints.
- Post-match execution scoring and style XP pipeline.
- Replay lesson extraction service.
- Rivalry records and clutch economy logic.
- Map runtime, worker economy, production, combat, objectives, and victory conditions are playable.
- Faction gameplay tuning layer implemented with unique unit labels + stat/production profiles.
- Control groups expanded to full `0-9` slots.
- Map program expanded to a 16-map alpha candidate pool with an originality audit utility.

## M3 (Weeks 9-12) - PMF Alpha
Status: partially implemented foundations.
- Seasonal progress update logic.
- Anti-smurf confidence model and calibration gate.
- Cosmetics integrity policy and monetization validator.
- KPI models for pre-alpha/alpha/economy validation.
- Realtime lockstep gateway orchestration added in `src/rts_pmf/realtime_gateway.py` with websocket runner scaffold under `services/realtime-gateway/`.

## M4 (Weeks 13-16) - Retention Optimization
Status: ready for integration.
- Use API data to run onboarding and queue health experiments.
- Wire telemetry dashboards from KPI module outputs.
- Add A/B harness around missions, progression messaging, and session reward pacing.

## M5 (Art + Onboarding Addendum) - In progress
Status: implementation baseline added.
- Added art persona artifacts under `/docs/art/*` (art bible, identity sheets, HUD system, governance policy).
- Added general art profile and release calendar APIs (`/v2/generals/*`).
- Added onboarding client + API flow (`/onboarding.html`, `/v2/onboarding/*`).
- Added Unicorn-ready landing route and API-backed content (`/landing/`, `/v2/landing/content`).
- Added art package governance APIs for license/originality/ranked-visual-safe checks (`/v2/assets/*`).
