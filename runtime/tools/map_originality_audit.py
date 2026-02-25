#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path
import json
import sys

from rts_pmf.map_originality import load_manifest_maps, originality_report


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--maps-dir", default="web/maps")
    parser.add_argument("--manifest", default="web/maps/manifest.json")
    parser.add_argument("--candidate", required=True, help="Candidate map JSON path")
    parser.add_argument("--threshold", type=float, default=0.82)
    args = parser.parse_args()

    maps_dir = Path(args.maps_dir).resolve()
    manifest_path = Path(args.manifest).resolve()
    candidate_path = Path(args.candidate).resolve()

    if not candidate_path.exists():
        print(f"candidate not found: {candidate_path}", file=sys.stderr)
        return 1

    with candidate_path.open("r", encoding="utf-8") as handle:
        candidate = json.load(handle)

    refs = load_manifest_maps(maps_dir, manifest_path)
    refs = [m for m in refs if str(m.get("mapId")) != str(candidate.get("mapId"))]
    report = originality_report(candidate, refs, threshold=args.threshold)
    print(json.dumps(
        {
            "candidateMapId": report.candidate_map_id,
            "maxSimilarity": report.max_similarity,
            "nearestMapId": report.nearest_map_id,
            "passes": report.passes,
            "threshold": report.threshold,
        },
        indent=2,
    ))
    return 0 if report.passes else 2


if __name__ == "__main__":
    raise SystemExit(main())
