#!/usr/bin/env python3
from __future__ import annotations

import json
from pathlib import Path
from random import Random
from typing import Dict, List


ROOT = Path(__file__).resolve().parents[2]
MAPS_DIR = ROOT / "web" / "maps"
MANIFEST_PATH = MAPS_DIR / "manifest.json"


THEMES = {
    "desert": {
        "id": "desert",
        "baseGradient": ["#8c7457", "#6d583f", "#4f3c2c"],
        "gridColor": "rgba(233, 209, 169, 0.14)",
        "obstacleGradient": ["#5d4d40", "#3f3329"],
        "waterColor": "rgba(86, 130, 153, 0.36)",
        "waterEdge": "rgba(183, 218, 236, 0.28)",
        "decalColor": "rgba(28, 19, 13, 0.22)",
    },
    "winter": {
        "id": "winter",
        "baseGradient": ["#7c8a99", "#5d6a7a", "#3f4b5a"],
        "gridColor": "rgba(215, 235, 255, 0.16)",
        "obstacleGradient": ["#607080", "#3f4f5f"],
        "waterColor": "rgba(92, 144, 177, 0.38)",
        "waterEdge": "rgba(192, 226, 245, 0.34)",
        "decalColor": "rgba(21, 29, 37, 0.2)",
    },
    "urban": {
        "id": "urban",
        "baseGradient": ["#4c5663", "#3d4654", "#2c333f"],
        "gridColor": "rgba(190, 204, 225, 0.15)",
        "obstacleGradient": ["#5a616c", "#363d47"],
        "waterColor": "rgba(78, 121, 148, 0.32)",
        "waterEdge": "rgba(180, 211, 231, 0.24)",
        "decalColor": "rgba(13, 17, 24, 0.24)",
    },
    "steppe": {
        "id": "steppe",
        "baseGradient": ["#66714c", "#4f5a3b", "#384228"],
        "gridColor": "rgba(197, 216, 172, 0.13)",
        "obstacleGradient": ["#50593f", "#353c2a"],
        "waterColor": "rgba(70, 129, 144, 0.32)",
        "waterEdge": "rgba(176, 221, 227, 0.24)",
        "decalColor": "rgba(24, 31, 17, 0.22)",
    },
}


MAP_SPECS: List[Dict[str, object]] = [
    {
        "mapId": "dune_breaker_duel",
        "name": "Dune Breaker Duel",
        "summary": "Fast desert lanes with mirrored pressure ramps and center contest pivots.",
        "supportedModes": ["1v1"],
        "recommendedMode": "1v1",
        "tags": ["desert", "duel", "tempo"],
        "theme": "desert",
        "width": 1200,
        "height": 720,
    },
    {
        "mapId": "iron_valley_deadlock",
        "name": "Iron Valley Deadlock",
        "summary": "Heavy choke control and split-resource decisions tuned for macro duels.",
        "supportedModes": ["1v1"],
        "recommendedMode": "1v1",
        "tags": ["valley", "macro", "chokes"],
        "theme": "steppe",
        "width": 1200,
        "height": 720,
    },
    {
        "mapId": "basalt_strike_corridor",
        "name": "Basalt Strike Corridor",
        "summary": "Narrow engagement routes with high punishment for bad scouting.",
        "supportedModes": ["1v1"],
        "recommendedMode": "1v1",
        "tags": ["corridor", "duel", "control"],
        "theme": "urban",
        "width": 1200,
        "height": 720,
    },
    {
        "mapId": "sunstorm_delta",
        "name": "Sunstorm Delta",
        "summary": "Cross-lane river pressure with flank routes and contested rich nodes.",
        "supportedModes": ["1v1", "2v2"],
        "recommendedMode": "2v2",
        "tags": ["desert", "river", "mixed"],
        "theme": "desert",
        "width": 1240,
        "height": 740,
    },
    {
        "mapId": "avalanche_crown",
        "name": "Avalanche Crown",
        "summary": "Frozen ridge map favoring coordinated team pushes and objective anchors.",
        "supportedModes": ["2v2"],
        "recommendedMode": "2v2",
        "tags": ["winter", "team", "ridge"],
        "theme": "winter",
        "width": 1280,
        "height": 760,
    },
    {
        "mapId": "shattered_airfield",
        "name": "Shattered Airfield",
        "summary": "Open team engagements around runway lines and vulnerable side economies.",
        "supportedModes": ["2v2"],
        "recommendedMode": "2v2",
        "tags": ["urban", "open", "team"],
        "theme": "urban",
        "width": 1280,
        "height": 760,
    },
    {
        "mapId": "refinery_basin",
        "name": "Refinery Basin",
        "summary": "Resource-rich basin with rotating objective ownership and lane collapses.",
        "supportedModes": ["2v2", "3v3"],
        "recommendedMode": "3v3",
        "tags": ["industrial", "macro", "team"],
        "theme": "steppe",
        "width": 1320,
        "height": 800,
    },
    {
        "mapId": "blackwater_siege",
        "name": "Blackwater Siege",
        "summary": "Large river crossings and backline raid paths for coordinated 3v3 play.",
        "supportedModes": ["3v3"],
        "recommendedMode": "3v3",
        "tags": ["river", "siege", "team"],
        "theme": "winter",
        "width": 1360,
        "height": 820,
    },
    {
        "mapId": "cobalt_fjord",
        "name": "Cobalt Fjord",
        "summary": "Wide macro field with objective triangles and late-game armor routes.",
        "supportedModes": ["3v3"],
        "recommendedMode": "3v3",
        "tags": ["fjord", "macro", "team"],
        "theme": "winter",
        "width": 1360,
        "height": 820,
    },
    {
        "mapId": "frontier_arcology",
        "name": "Frontier Arcology",
        "summary": "Urban-ring battlefield with center fortress and side objective races.",
        "supportedModes": ["2v2", "3v3"],
        "recommendedMode": "2v2",
        "tags": ["urban", "ring", "team"],
        "theme": "urban",
        "width": 1320,
        "height": 800,
    },
    {
        "mapId": "canyon_trident",
        "name": "Canyon Trident",
        "summary": "Three-lane desert warzone with asymmetric pressure opportunities.",
        "supportedModes": ["1v1", "2v2"],
        "recommendedMode": "1v1",
        "tags": ["desert", "trident", "flanks"],
        "theme": "desert",
        "width": 1240,
        "height": 740,
    },
    {
        "mapId": "ember_steppe",
        "name": "Ember Steppe",
        "summary": "Open mid-map brawls with spread expansions and split objective timings.",
        "supportedModes": ["1v1", "3v3"],
        "recommendedMode": "1v1",
        "tags": ["steppe", "mixed", "tempo"],
        "theme": "steppe",
        "width": 1280,
        "height": 760,
    },
]


def classify_map_size(width: int, height: int) -> str:
    area = max(1, width * height)
    if area <= 900_000:
        return "small"
    if area <= 1_040_000:
        return "medium"
    return "large"


def _spawn_profile(width: int, height: int, slots: int) -> Dict[str, List[Dict[str, int]]]:
    team_a = []
    team_b = []
    for slot in range(slots):
        y = round(((slot + 1) * height) / (slots + 1))
        team_a.append({"slot": slot, "x": 124, "y": y})
        team_b.append({"slot": slot, "x": width - 124, "y": y})
    return {"teamA": team_a, "teamB": team_b}


def _build_map(spec: Dict[str, object]) -> Dict[str, object]:
    map_id = str(spec["mapId"])
    width = int(spec["width"])
    height = int(spec["height"])
    theme_id = str(spec["theme"])
    rng = Random(map_id)

    obstacles = []
    for idx in range(6):
        w = rng.randint(86, 190)
        h = rng.randint(66, 142)
        x = int((width * 0.3) + ((idx % 3) * width * 0.15) + rng.randint(-24, 24))
        y = int((height * 0.15) + ((idx // 3) * height * 0.37) + rng.randint(-28, 28))
        obstacles.append({"x": max(40, min(width - w - 40, x)), "y": max(40, min(height - h - 40, y)), "w": w, "h": h})

    resource_nodes = [
        {"id": "res_a_safe_top", "x": 180, "y": int(height * 0.24), "amount": 4400, "radius": 24},
        {"id": "res_a_safe_bot", "x": 210, "y": int(height * 0.76), "amount": 4400, "radius": 24},
        {"id": "res_b_safe_top", "x": width - 180, "y": int(height * 0.24), "amount": 4400, "radius": 24},
        {"id": "res_b_safe_bot", "x": width - 210, "y": int(height * 0.76), "amount": 4400, "radius": 24},
        {"id": "res_mid_top", "x": int(width * 0.5), "y": int(height * 0.24), "amount": 3600, "radius": 24},
        {"id": "res_mid_bot", "x": int(width * 0.5), "y": int(height * 0.76), "amount": 3600, "radius": 24},
    ]

    objective_nodes = [
        {"id": "obj_top", "x": int(width * 0.5), "y": int(height * 0.14), "radius": 46},
        {"id": "obj_mid", "x": int(width * 0.5), "y": int(height * 0.5), "radius": 60},
        {"id": "obj_bot", "x": int(width * 0.5), "y": int(height * 0.86), "radius": 46},
    ]

    water_bodies = []
    if "river" in spec["tags"] or "fjord" in spec["tags"]:
        water_bodies.append(
            {
                "x": int(width * 0.12),
                "y": int(height * 0.45),
                "w": int(width * 0.76),
                "h": int(height * 0.12),
                "rotation": 0.03 if rng.random() > 0.5 else -0.03,
            }
        )

    scrub = [
        {"x": int(width * 0.2), "y": int(height * 0.2), "rx": 84, "ry": 50},
        {"x": int(width * 0.8), "y": int(height * 0.78), "rx": 98, "ry": 58},
        {"x": int(width * 0.5), "y": int(height * 0.5), "rx": 190, "ry": 120},
    ]

    profiles: Dict[str, Dict[str, List[Dict[str, int]]]] = {}
    for mode in spec["supportedModes"]:
        slots = {"1v1": 1, "2v2": 2, "3v3": 3}[mode]
        profiles[mode] = _spawn_profile(width, height, slots)

    return {
        "mapId": map_id,
        "name": spec["name"],
        "description": f"{spec['summary']} Original clean-room homage pacing.",
        "width": width,
        "height": height,
        "size": classify_map_size(width, height),
        "terrainLayers": ["base", "water", "obstacles", "resource", "objective"],
        "passabilityGrid": {"cellSize": 10},
        "terrainTheme": THEMES[theme_id],
        "waterBodies": water_bodies,
        "scrubPatches": scrub,
        "obstacles": obstacles,
        "resourceNodes": resource_nodes,
        "objectiveNodes": objective_nodes,
        "spawnProfiles": profiles,
    }


def main() -> int:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    existing = {str(entry["mapId"]): entry for entry in manifest.get("maps", [])}

    for spec in MAP_SPECS:
        map_payload = _build_map(spec)
        map_id = str(spec["mapId"])
        (MAPS_DIR / f"{map_id}.json").write_text(json.dumps(map_payload, indent=2) + "\n", encoding="utf-8")
        existing[map_id] = {
            "mapId": map_id,
            "name": spec["name"],
            "summary": spec["summary"],
            "supportedModes": spec["supportedModes"],
            "recommendedMode": spec["recommendedMode"],
            "size": classify_map_size(int(spec["width"]), int(spec["height"])),
            "tags": spec["tags"],
        }

    ordered_ids = list(existing.keys())
    manifest["version"] = max(2, int(manifest.get("version", 1)))
    manifest["maps"] = [existing[map_id] for map_id in ordered_ids]
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(MAP_SPECS)} generated maps and updated manifest to {len(manifest['maps'])} total maps")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
