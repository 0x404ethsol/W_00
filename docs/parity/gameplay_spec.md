# Gameplay Parity Spec (Clean-Room)

This document captures behavior targets inspired by Generals/Zero Hour engine categories, without copying original code.

## Source Taxonomy Inputs
- `GameLogic/Locomotor*`, `AIPathfind*`
- `GameLogic/Module/ProductionUpdate*`, `WorkerAIUpdate*`, `Supply*`
- `GameLogic/Damage*`, `Armor*`, `FireWeaponUpdate*`
- `GameClient/ControlBar*`, `SelectionXlat*`, `InGameUI*`

## Web Runtime Targets
- Fixed-tick simulation loop (30 ticks/s browser runtime target).
- Unit archetypes: `worker`, `rifle`, `tank`, `hq`.
- Faction layer with parity-safe stat envelopes and production tuning:
  - `iron_republic`
  - `dust_raiders`
  - `midnight_foundry`
  - `glacial_front`
- Economy loop: gather -> return -> spend on production.
- Combat loop: target acquisition -> cooldown -> damage/armor resolution -> death rewards.
- Objective loop: contested capture zones grant periodic income and score pressure.
- Control groups on full `0-9` slots for macro/micro throughput.

## Behavior Targets
1. Command response latency <= 120ms perceived at 60 FPS.
2. Worker return cycles stay stable under moderate unit congestion.
3. Combat time-to-kill windows:
- rifle vs rifle: medium (6-10 seconds in open field)
- tank vs rifle: short (3-5 seconds)
- tank vs tank: medium-long (7-12 seconds)
4. Objective capture requires team presence and contest lockout.
5. Match completion pathways:
- HQ destruction, or
- objective score threshold.

## Competitive Modes
- `1v1`: no synergy ultimate, strict duel pacing.
- `2v2` and `3v3`: role intent slots and synergy meter/ultimate.
- Anti-snowball: underdog bounty and emergency loan access.

## Acceptance
- Playable map with all loops functional from a browser session.
- Full match can be completed without API/server errors.
