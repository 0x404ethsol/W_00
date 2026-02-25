#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Iterable, List, Tuple

ASSUMED_OBJECTS: List[Tuple[str, str]] = [
    ("AmericaCommandCenter", "Data/INI/Object/FactionBuilding.ini"),
    ("AmericaSupplyCenter", "Data/INI/Object/FactionBuilding.ini"),
    ("AmericaBarracks", "Data/INI/Object/FactionBuilding.ini"),
    ("AmericaWarFactory", "Data/INI/Object/FactionBuilding.ini"),
    ("GLACommandCenter", "Data/INI/Object/FactionBuilding.ini"),
    ("GLASupplyStash", "Data/INI/Object/FactionBuilding.ini"),
    ("GLABarracks", "Data/INI/Object/FactionBuilding.ini"),
    ("GLAArmsDealer", "Data/INI/Object/FactionBuilding.ini"),
    ("ChinaCommandCenter", "Data/INI/Object/FactionBuilding.ini"),
    ("ChinaSupplyCenter", "Data/INI/Object/FactionBuilding.ini"),
    ("ChinaBarracks", "Data/INI/Object/FactionBuilding.ini"),
    ("ChinaWarFactory", "Data/INI/Object/FactionBuilding.ini"),
    ("AmericaVehicleDozer", "Data/INI/Object/AmericaVehicle.ini"),
    ("GLAInfantryWorker", "Data/INI/Object/GLAInfantry.ini"),
    ("ChinaVehicleDozer", "Data/INI/Object/ChinaVehicle.ini"),
    ("AmericaInfantryRanger", "Data/INI/Object/AmericaInfantry.ini"),
    ("GLAInfantryRebel", "Data/INI/Object/GLAInfantry.ini"),
    ("ChinaInfantryRedguard", "Data/INI/Object/ChinaInfantry.ini"),
    ("AmericaTankCrusader", "Data/INI/Object/AmericaVehicle.ini"),
    ("GLATankScorpion", "Data/INI/Object/GLAVehicle.ini"),
    ("ChinaTankBattleMaster", "Data/INI/Object/ChinaVehicle.ini"),
]

OBJECT_KEYS = {
    "BuildCost",
    "BuildTime",
    "VisionRange",
    "ShroudClearingRange",
    "MaxHealth",
    "Locomotor",
    "KindOf",
}

CONTROLBAR_COORD_KEYS = {
    "MinMaxUL",
    "MinMaxLR",
    "GeneralUL",
    "GeneralLR",
    "UAttackUL",
    "UAttackLR",
    "OptionsUL",
    "OptionsLR",
    "WorkerUL",
    "WorkerLR",
    "ChatUL",
    "ChatLR",
    "BeaconUL",
    "BeaconLR",
    "PowerBarUL",
    "PowerBarLR",
    "MoneyUL",
    "MoneyLR",
}

CONTROLBAR_COLOR_KEYS = {
    "CommandBarBorderColor",
    "BuildUpClockColor",
    "ButtonBorderBuildColor",
    "ButtonBorderActionColor",
    "ButtonBorderUpgradeColor",
    "ButtonBorderSystemColor",
}

TACTICAL_COMMANDS = {
    "STOP",
    "SCATTER",
    "BEGIN_FORCEATTACK",
    "END_FORCEATTACK",
    "BEGIN_WAYPOINTS",
    "END_WAYPOINTS",
    "SELECT_NEXT_WORKER",
    "SELECT_PREV_WORKER",
}


def read_lines(path: Path) -> List[str]:
    if not path.exists():
        return []
    return path.read_text(encoding="utf-8", errors="ignore").splitlines()


def parse_scalar(value: str):
    token = value.strip().split()[0]
    token = token.strip()
    try:
        as_float = float(token)
    except ValueError:
        return value.strip()
    if as_float.is_integer():
        return int(as_float)
    return as_float


def parse_object_block(file_path: Path, object_name: str) -> Dict[str, object]:
    lines = read_lines(file_path)
    starts: List[Tuple[int, str]] = []
    for idx, line in enumerate(lines):
        stripped = line.strip()
        object_decl = re.match(r"^Object\s+([A-Za-z0-9_]+)$", stripped)
        if object_decl:
            starts.append((idx, object_decl.group(1)))

    candidates: List[Dict[str, object]] = []
    for index, (start_line, name) in enumerate(starts):
        if name != object_name:
            continue
        end_line = starts[index + 1][0] if index + 1 < len(starts) else len(lines)
        block = lines[start_line + 1 : end_line]
        parsed: Dict[str, object] = {
            "object": object_name,
            "sourceFile": str(file_path),
        }

        for raw in block:
            match = re.match(r"^\s*([A-Za-z0-9_]+)\s*=\s*(.+?)(?:\s*;.*)?$", raw)
            if not match:
                continue
            key = match.group(1)
            value = match.group(2)
            if key in OBJECT_KEYS and key not in parsed:
                parsed[key] = parse_scalar(value)

        candidates.append(parsed)

    if candidates:
        def score(candidate: Dict[str, object]) -> Tuple[int, int, int]:
            key_count = sum(1 for key in OBJECT_KEYS if key in candidate)
            has_cost = int("BuildCost" in candidate)
            has_health = int("MaxHealth" in candidate)
            return (key_count, has_cost, has_health)

        return sorted(candidates, key=score, reverse=True)[0]

    return {
        "object": object_name,
        "sourceFile": str(file_path),
        "missing": True,
    }


def extract_core_objects(patch_root: Path) -> List[Dict[str, object]]:
    out = []
    for object_name, relative_file in ASSUMED_OBJECTS:
        file_path = patch_root / relative_file
        out.append(parse_object_block(file_path, object_name))
    return out


def parse_map_ini(map_ini: Path) -> Dict[str, object]:
    details: Dict[str, object] = {
        "map": map_ini.parent.name,
    }
    for line in read_lines(map_ini):
        stripped = line.strip()
        if stripped.startswith("SnowEnabled"):
            details["SnowEnabled"] = stripped.split("=", maxsplit=1)[1].strip().lower()
        if stripped.startswith("TransparentWaterMinOpacity"):
            details["TransparentWaterMinOpacity"] = parse_scalar(
                stripped.split("=", maxsplit=1)[1]
            )
        if stripped.startswith("TransparentWaterDepth"):
            details["TransparentWaterDepth"] = parse_scalar(stripped.split("=", maxsplit=1)[1])
    return details


def extract_map_overrides(patch_root: Path) -> Dict[str, object]:
    candidate_roots = [
        patch_root / "GameFilesEdited/Maps",
        patch_root.parent / "GameFilesEdited/Maps",
    ]

    maps_root = None
    for candidate in candidate_roots:
        if candidate.exists():
            maps_root = candidate
            break

    if maps_root is None:
        return {
            "mapCount": 0,
            "entries": [],
            "snowEnabledMaps": 0,
            "waterOverrideMaps": 0,
        }

    if not maps_root.exists():
        return {
            "mapCount": 0,
            "entries": [],
            "snowEnabledMaps": 0,
            "waterOverrideMaps": 0,
        }

    entries = []
    for map_ini in sorted(maps_root.glob("*/map.ini")):
        entries.append(parse_map_ini(map_ini))

    snow_enabled = sum(1 for entry in entries if str(entry.get("SnowEnabled", "")).startswith("yes"))
    water_overrides = sum(
        1
        for entry in entries
        if "TransparentWaterMinOpacity" in entry or "TransparentWaterDepth" in entry
    )

    return {
        "mapCount": len(entries),
        "entries": entries,
        "snowEnabledMaps": snow_enabled,
        "waterOverrideMaps": water_overrides,
    }


def parse_controlbar_schemes(path: Path) -> Dict[str, object]:
    lines = read_lines(path)
    schemes: Dict[str, Dict[str, object]] = {}
    current = None
    nested_parts = 0

    for raw in lines:
        stripped = raw.strip()
        if stripped.startswith("ControlBarScheme "):
            current = stripped.split(maxsplit=1)[1]
            schemes[current] = {}
            nested_parts = 0
            continue

        if current is None:
            continue

        if stripped in {"ImagePart", "AnimatingPart"}:
            nested_parts += 1
            continue

        if stripped == "End":
            if nested_parts > 0:
                nested_parts -= 1
            else:
                current = None
            continue

        if nested_parts > 0:
            continue

        screen_match = re.match(r"^ScreenCreationRes\s+X:(-?\d+)\s+Y:(-?\d+)$", stripped)
        if screen_match:
            schemes[current]["ScreenCreationRes"] = {
                "x": int(screen_match.group(1)),
                "y": int(screen_match.group(2)),
            }
            continue

        point_match = re.match(r"^([A-Za-z0-9_]+)\s+X:(-?\d+)\s+Y:(-?\d+)$", stripped)
        if point_match:
            key = point_match.group(1)
            if key in CONTROLBAR_COORD_KEYS:
                schemes[current][key] = {
                    "x": int(point_match.group(2)),
                    "y": int(point_match.group(3)),
                }
            continue

        color_match = re.match(r"^([A-Za-z0-9_]+)\s+R:(\d+)\s+G:(\d+)\s+B:(\d+)\s+A:(\d+)", stripped)
        if color_match:
            key = color_match.group(1)
            if key in CONTROLBAR_COLOR_KEYS:
                schemes[current][key] = {
                    "r": int(color_match.group(2)),
                    "g": int(color_match.group(3)),
                    "b": int(color_match.group(4)),
                    "a": int(color_match.group(5)),
                }

    filtered = {
        name: values
        for name, values in schemes.items()
        if name in {"America8x6", "GLA8x6", "China8x6"}
    }

    return filtered


def parse_command_map(path: Path) -> Dict[str, object]:
    lines = read_lines(path)
    commands = []
    current = None

    for raw in lines:
        stripped = raw.strip()
        if stripped.startswith("CommandMap "):
            current = {
                "id": stripped.split(maxsplit=1)[1],
            }
            continue

        if current is None:
            continue

        if stripped == "End":
            commands.append(current)
            current = None
            continue

        match = re.match(r"^([A-Za-z0-9_]+)\s*=\s*(.+)$", stripped)
        if match:
            key = match.group(1)
            value = match.group(2).strip()
            if key in {"Key", "Modifiers", "Category", "UseableIn"}:
                current[key] = value

    team_shortcuts = [
        cmd
        for cmd in commands
        if cmd["id"].startswith("CREATE_TEAM")
        or cmd["id"].startswith("SELECT_TEAM")
        or cmd["id"].startswith("ADD_TEAM")
    ]
    tactical_shortcuts = [cmd for cmd in commands if cmd["id"] in TACTICAL_COMMANDS]

    return {
        "totalCommands": len(commands),
        "teamShortcuts": team_shortcuts,
        "tacticalShortcuts": tactical_shortcuts,
    }


def parse_pathfind_constants(path: Path) -> Dict[str, object]:
    lines = read_lines(path)
    constants: Dict[str, object] = {}

    for line in lines:
        define_match = re.match(r"^#define\s+(PATHFIND_[A-Z_]+)\s+([0-9.]+f?)", line.strip())
        if define_match:
            key = define_match.group(1)
            raw_value = define_match.group(2)
            constants[key] = parse_scalar(raw_value.replace("f", ""))

        queue_match = re.search(r"PATHFIND_QUEUE_LEN\s*=\s*(\d+)", line)
        if queue_match:
            constants["PATHFIND_QUEUE_LEN"] = int(queue_match.group(1))

        zone_match = re.search(r"ZONE_BLOCK_SIZE\s*=\s*(\d+)", line)
        if zone_match:
            constants["ZONE_BLOCK_SIZE"] = int(zone_match.group(1))

    return constants


def build_reference_extract(patch_root: Path, code_root: Path) -> Dict[str, object]:
    patch_root = patch_root.resolve()
    code_root = code_root.resolve()

    controlbar_path = patch_root / "Data/INI/ControlBarScheme.ini"
    command_map_path = patch_root / "Data/English/CommandMap.ini"
    ai_pathfind_header = code_root / "Include/GameLogic/AIPathfind.h"

    return {
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "sourceRoots": {
            "patchRoot": str(patch_root),
            "codeRoot": str(code_root),
        },
        "mapOverrides": extract_map_overrides(patch_root),
        "controlBarSchemes": parse_controlbar_schemes(controlbar_path),
        "commandMap": parse_command_map(command_map_path),
        "pathfindConstants": parse_pathfind_constants(ai_pathfind_header),
        "coreObjects": extract_core_objects(patch_root),
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Extract clean-room reference metadata from Generals/Zero Hour source and INI assets."
    )
    parser.add_argument(
        "--patch-root",
        default="/tmp/zh_refs/GeneralsGamePatch/Patch104pZH/GameFilesOriginalZH",
        help="Path to Patch104pZH/GameFilesOriginalZH",
    )
    parser.add_argument(
        "--code-root",
        default="/tmp/zh_refs/GeneralsGameCode/GeneralsMD/Code/GameEngine",
        help="Path to GeneralsMD Code/GameEngine",
    )
    parser.add_argument(
        "--output",
        default="/Users/0x404/Documents/Woo/docs/parity/generals_reference_extract.json",
        help="Output JSON path",
    )

    args = parser.parse_args()

    patch_root = Path(args.patch_root)
    code_root = Path(args.code_root)
    output = Path(args.output)

    extract = build_reference_extract(patch_root, code_root)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(extract, indent=2), encoding="utf-8")
    print(f"wrote {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
