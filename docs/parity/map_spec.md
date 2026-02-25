# Map Runtime Spec

## Source Taxonomy Inputs
- `GameClient/TerrainVisual*`, `MapUtil*`
- `GameLogic/PartitionManager*`, `PolygonTrigger*`

## Web MapDef
```text
MapDef
- mapId
- width, height
- size (`small` | `medium` | `large`)
- terrainLayers
- passabilityGrid
- resourceNodes[]
- objectiveNodes[]
- spawnSlots[]
```

## Current Prototype Constraints
- Data-driven map pool loaded from `/Users/0x404/Documents/Woo/web/maps/manifest.json`.
- Current pool: 16 maps (4 hand-authored + 12 generated alpha pack variants).
- Obstacle rectangles are treated as non-passable cells.
- Resource nodes are finite-value with worker gather actions.
- Objectives are radius-based capture circles.
- Spawn slots resolve from map `spawnProfiles` per mode (`1v1`, `2v2`, `3v3`) with automatic symmetric fallback.
- Terrain themes expose color/decal/water profiles to mimic classic RTS readability in browser runtime.
- Map originality gate available via `/Users/0x404/Documents/Woo/src/rts_pmf/map_originality.py` and `/Users/0x404/Documents/Woo/runtime/tools/map_originality_audit.py`.

## Source-Guided Inputs Applied
- `Data/INI/ControlBarScheme.ini`: HUD geometry ratios and command-panel anchoring.
- `Data/INI/Object/FactionBuilding.ini`: economy pacing anchors (`CommandCenter`, `Supply`, `Barracks`, `WarFactory` timing/cost bands).
- `Data/INI/Object/*Infantry.ini`, `*Vehicle.ini`: baseline unit cost/build-time/health envelopes for clean-room archetype tuning.
- `Code/GameEngine/Include/GameLogic/AIPathfind.h`: pathing cell model (`PATHFIND_CELL_SIZE = 10`) and zone-block structure reference.
- `Maps/*/map.ini`: environment tags (water transparency, snow profile) for map mood variants.

## Acceptance
1. Units cannot path through blocked cells.
2. Workers can reach resource nodes and return safely.
3. Objectives can be contested and ownership flips with presence.
4. Spawn layouts are mode-correct and symmetric enough for testing.
5. Map selection only offers valid maps for selected mode and falls back safely if map files fail to load.
6. Map selection supports size buckets (`small`, `medium`, `large`) with fallback to any-size where needed.
