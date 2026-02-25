# Zero Hour Reference Extraction Summary

This project now includes a repeatable clean-room extraction artifact generated from local reference repos.

## Generator
- Script: `/Users/0x404/Documents/Woo/runtime/tools/extract_generals_reference.py`
- Output: `/Users/0x404/Documents/Woo/docs/parity/generals_reference_extract.json`
- Default inputs:
- Patch INI data: `/tmp/zh_refs/GeneralsGamePatch/Patch104pZH/GameFilesOriginalZH`
- Engine headers/source: `/tmp/zh_refs/GeneralsGameCode/GeneralsMD/Code/GameEngine`

## Key Findings Applied
- Pathing grid constants from `AIPathfind.h`:
- `PATHFIND_CELL_SIZE = 10`
- `PATHFIND_QUEUE_LEN = 512`
- `ZONE_BLOCK_SIZE = 10`
- Control bar geometry from `ControlBarScheme.ini`:
- `ScreenCreationRes = 800x600`
- Core right-panel anchors around `x=184..220`, `y=490..592` (options/worker/chat/beacon slots)
- Power bar span around `x=259..538`, `y=470..476`
- Money display around `x=360..439`, `y=438..462`
- Command map extraction from `Data/English/CommandMap.ini`:
- Team control groups (`CTRL+0..9`, select/add variants)
- Tactical bindings (stop, scatter, force-attack, waypoints, idle worker cycling)
- Map environment overrides from edited map INIs:
- Maps parsed: `46`
- Snow-enabled maps: `12`
- Water override maps: `21`

## Extracted Gameplay Anchor Values
- Base structures (cost/build sec):
- Command Center: `2000 / 45`
- Supply (USA/GLA/China): `2000/1500/1500` and `10 sec`
- Barracks (USA/GLA/China): `600/500/500` and `10 sec`
- Vehicle factory (USA/GLA/China): `2000/2500/2000` and `15 sec`
- Worker/dozer anchors:
- USA dozer: `1000`, `5 sec`, `250 hp`
- GLA worker: `200`, `3 sec`, `100 hp`
- China dozer: `1000`, `5 sec`, `250 hp`
- Core combat anchors:
- USA ranger: `225`, `5 sec`, `180 hp`
- GLA rebel: `150`, `5 sec`, `120 hp`
- China redguard: `300`, `10 sec`, `120 hp`
- USA crusader / GLA scorpion / China battlemaster: `900/600/800`, build `10/7/10 sec`

## Runtime Usage in Web Prototype
- Multi-map runtime now loads from `/Users/0x404/Documents/Woo/web/maps/manifest.json`.
- Mode-aware map selection only shows maps that support the selected mode.
- Terrain theme profiles (desert/winter/river/urban) now render map-specific look and readability.
- Spawn slots are resolved from map profiles and auto-fallback to symmetric defaults.
