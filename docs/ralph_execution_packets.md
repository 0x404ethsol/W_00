# Ralph Execution Packets (Addendum)

## Packet Status

1. `P12` Art bible and faction visual contract
- Status: implemented baseline docs in `/docs/art/art_bible.md`.

2. `P13` Asset ingestion, license gate, originality scoring
- Status: implemented baseline service in `/src/rts_pmf/asset_pipeline.py` and API routes `/v2/assets/*`.

3. `P14` HUD design system uplift and tokenization
- Status: implemented spec baseline in `/docs/art/hud_design_system.md`; runtime HUD remains in `/web/game.css`.

4. `P15` Onboarding backend + client flow
- Status: implemented in `/src/rts_pmf/onboarding.py` and `/web/onboarding.*`.

5. `P16` Unicorn landing integration
- Status: implemented integration shell in `/web/landing/*` with content API `/v2/landing/content`.

6. `P17` VFX and explosion quality pass
- Status: baseline implemented in gameplay runtime with hit/impact/explosion FX, debris bursts, scorched decals, camera kick feedback, atmosphere particles, and HQ collapse visuals in `/web/game.js` plus combat event emission in `/web/rts/combat.js`; high-fidelity art-driven pass still pending.

7. `P18` General spotlight and seasonal presentation
- Status: implemented baseline general catalog and release calendar via `/src/rts_pmf/generals_art.py`.

8. `P19` Ability framework (core)
- Status: implemented core; backend power contracts and `/v2/match/power-cast` validation added, frontend deterministic cast runtime shipped in `/web/rts/abilities.js` and `/web/rts/sim-core.js`.

9. `P20` General unit expansion wave 1
- Status: implemented playable wave-1 runtime for first six generals with four unique units each in `/web/rts/general-units.js`, `/web/rts/units.js`, `/web/game.*`, and AI production hooks in `/web/rts/sim-core.js`.

10. `P21` General unit expansion wave 2
- Status: implemented gameplay runtime for remaining six generals with four unique units each in `/web/rts/general-units.js`, integrated into production/HUD/AI flows through `/web/rts/units.js`, `/web/rts/sim-core.js`, and `/web/game.js`; parity and counterplay balancing pass remains.

11. `P22` WebGL 3D battlefield migration
- Status: baseline implemented under `/web/rts/render3d/` with runtime toggle and fallback to 2D renderer in `/web/game.js`; local Three.js bundle staged at `/web/vendor/three.module.js` with CDN fallback for resilient startup, plus biome-aware map lighting/fog profiles, ambient prop depth pass, unit silhouette classing, air hover motion, renderer context-loss recovery hooks, and recursive GPU resource disposal hardening.

12. `P23` HUD/UX competitive overhaul
- Status: in progress; command panel includes `Q/E` power cards, targeting reticle, cooldown radial, disabled reason hints, and per-general command-card identity wiring in `/web/game.*`, plus HUD chrome/readability uplift in `/web/game.css`, deterministic automation hooks (`window.render_game_to_text`, `window.advanceTime`) for gameplay regression runs, and onboarding power modules in `/src/rts_pmf/onboarding.py`.

13. `P24` Country/lore canonization
- Status: implemented with expanded profile fields and lore docs in `/docs/lore/*`; API surface added for country and general lore cards.

14. `P25` Map program (+6 maps)
- Status: implemented map content and manifest registration for `sable_knife_duel`, `frostwire_reach`, `twin_refinery_line`, `obsidian_trade_route`, `helion_broken_crescent`, `vesper_storm_gate`; procedural biome ambiance/map-dressing runtime added in `/web/rts/map-runtime.js` and `/web/game.js`.

15. `P26` Balance, integrity, release
- Status: in progress; baseline power matrix authored in `/docs/balance/general_power_matrix.yaml`, final sim telemetry slices and competitive gates pending.
