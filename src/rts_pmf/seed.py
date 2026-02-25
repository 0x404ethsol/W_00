from __future__ import annotations

import hashlib
from dataclasses import asdict
from random import Random
from typing import List

from .models import MatchSeed, QueueMode, QueueRequest


MAP_POOL = {
    QueueMode.ONE_V_ONE: ["classic_plateau", "river_choke"],
    QueueMode.TWO_V_TWO: ["twin_front", "crossfire_valley"],
    QueueMode.THREE_V_THREE: ["delta_crucible", "iron_triage"],
}

SPAWN_LAYOUT_BY_MODE = {
    QueueMode.ONE_V_ONE: "mirror_duel",
    QueueMode.TWO_V_TWO: "paired_wings",
    QueueMode.THREE_V_THREE: "tri_lane",
}


def _checksum(parts: List[str]) -> str:
    digest = hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()
    return digest[:16]


def generate_match_seed(
    *,
    mode: QueueMode,
    queue_requests: List[QueueRequest],
    objective_set_id: str,
    weather_profile: str,
    rules_checksum: str,
) -> MatchSeed:
    vetoes = {v for req in queue_requests for v in req.mapVetoes}
    pool = [m for m in MAP_POOL[mode] if m not in vetoes]
    if not pool:
        pool = MAP_POOL[mode][:]

    seed_material = [mode.value, objective_set_id, weather_profile, rules_checksum] + sorted(
        req.playerId for req in queue_requests
    )
    seeded_rng = Random(_checksum(seed_material))
    map_id = seeded_rng.choice(pool)

    return MatchSeed(
        mode=mode,
        mapId=map_id,
        spawnLayout=SPAWN_LAYOUT_BY_MODE[mode],
        objectiveSetId=objective_set_id,
        weatherProfile=weather_profile,
        rulesChecksum=rules_checksum,
    )


def serialize_seed(seed: MatchSeed) -> dict:
    return asdict(seed)
