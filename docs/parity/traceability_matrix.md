# Source-to-Implementation Traceability Matrix

| Source Subsystem (Reference) | Web Module | Acceptance Test |
| --- | --- | --- |
| GameLogic Locomotor + AIPathfind | `web/rts/sim-core.js`, `web/rts/map-runtime.js` | Units navigate around blocked zones and reach orders |
| GameLogic Production + Worker + Supply | `web/rts/economy.js`, `web/rts/units.js` | Worker gather/return loop and production costs verified |
| GameLogic Damage + Armor + FireWeapon | `web/rts/combat.js` | Counter interactions and unit deaths behave per archetype design |
| GameClient ControlBar + Selection | `web/rts/input.js`, `web/game.html` | Selection box, right-click orders, production hotkeys |
| Data/INI map + object + controlbar references | `runtime/tools/extract_generals_reference.py`, `docs/parity/generals_reference_extract.json`, `web/maps/*.json` | Source-guided constants/material are regenerated and reflected in runtime map pool/HUD layout |
| GameNetwork FrameData + NetCommand | `src/rts_pmf/replay.py`, `src/rts_pmf/parity.py`, `src/rts_pmf/session.py` | Replay determinism, parity report, lobby/match command flow |
| PMF Queue Health + Competitive Modes | `src/rts_pmf/matchmaking.py`, `src/rts_pmf/queue_health.py`, `web/game.js` | Mode setup (`1v1`,`2v2`,`3v3`) and quality metrics exposed |
