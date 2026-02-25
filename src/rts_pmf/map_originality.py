from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import json
from typing import Dict, List, Tuple


def _load_json(path: Path) -> Dict[str, object]:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _node_vector(map_data: Dict[str, object]) -> List[Tuple[int, int]]:
    nodes = []
    for key in ("objectiveNodes", "resourceNodes"):
        for node in map_data.get(key, []):
            x = int(round(float(node.get("x", 0))))
            y = int(round(float(node.get("y", 0))))
            nodes.append((x, y))
    nodes.sort()
    return nodes


def _normalize_vector(vector: List[Tuple[int, int]], width: float, height: float) -> List[Tuple[float, float]]:
    width = max(1.0, float(width))
    height = max(1.0, float(height))
    normalized = []
    for x, y in vector:
        normalized.append((round(x / width, 3), round(y / height, 3)))
    normalized.sort()
    return normalized


def topology_signature(map_data: Dict[str, object]) -> Dict[str, object]:
    width = float(map_data.get("width", 1200))
    height = float(map_data.get("height", 720))
    points = _normalize_vector(_node_vector(map_data), width, height)
    obstacles = len(map_data.get("obstacles", []))
    objectives = len(map_data.get("objectiveNodes", []))
    resources = len(map_data.get("resourceNodes", []))
    return {
        "points": points,
        "obstacles": obstacles,
        "objectives": objectives,
        "resources": resources,
    }


def topology_similarity(a: Dict[str, object], b: Dict[str, object]) -> float:
    sig_a = topology_signature(a)
    sig_b = topology_signature(b)

    set_a = set(sig_a["points"])
    set_b = set(sig_b["points"])
    if not set_a and not set_b:
        point_score = 1.0
    else:
        point_score = len(set_a.intersection(set_b)) / max(1, len(set_a.union(set_b)))

    shape_score = 1.0
    for key in ("obstacles", "objectives", "resources"):
        av = int(sig_a[key])
        bv = int(sig_b[key])
        denom = max(1, max(av, bv))
        shape_score -= abs(av - bv) / (denom * 6.0)

    return max(0.0, min(1.0, point_score * 0.75 + shape_score * 0.25))


@dataclass(frozen=True)
class MapOriginalityReport:
    candidate_map_id: str
    max_similarity: float
    nearest_map_id: str
    passes: bool
    threshold: float


def originality_report(candidate: Dict[str, object], references: List[Dict[str, object]], threshold: float = 0.82) -> MapOriginalityReport:
    candidate_map_id = str(candidate.get("mapId", "candidate"))
    best_score = 0.0
    best_map = ""
    for ref in references:
        score = topology_similarity(candidate, ref)
        if score > best_score:
            best_score = score
            best_map = str(ref.get("mapId", "reference"))
    passes = best_score < threshold
    return MapOriginalityReport(
        candidate_map_id=candidate_map_id,
        max_similarity=round(best_score, 4),
        nearest_map_id=best_map,
        passes=passes,
        threshold=threshold,
    )


def load_manifest_maps(maps_dir: Path, manifest_path: Path) -> List[Dict[str, object]]:
    manifest = _load_json(manifest_path)
    out: List[Dict[str, object]] = []
    for meta in manifest.get("maps", []):
        map_id = str(meta.get("mapId", ""))
        if not map_id:
            continue
        path = maps_dir / f"{map_id}.json"
        if not path.exists():
            continue
        out.append(_load_json(path))
    return out
