from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List

from .models import DoctrineLoadout


@dataclass(frozen=True)
class DoctrinePerk:
    perk_id: str
    description: str
    combat_modifier_percent: float = 0.0
    eco_modifier_percent: float = 0.0
    tactical_utility: bool = True


@dataclass(frozen=True)
class DoctrineDefinition:
    doctrine_id: str
    perks: Dict[str, DoctrinePerk]
    max_choices: int


@dataclass(frozen=True)
class SeasonalMutator:
    mutator_id: str
    description: str
    symmetric: bool
    max_numeric_effect_percent: float


DOCTRINE_CATALOG: Dict[str, DoctrineDefinition] = {
    "precision_strike": DoctrineDefinition(
        doctrine_id="precision_strike",
        max_choices=2,
        perks={
            "faster_scan": DoctrinePerk("faster_scan", "Radar scan cooldown -8%", tactical_utility=True),
            "faster_drone_redeploy": DoctrinePerk(
                "faster_drone_redeploy",
                "Recon drone redeploy -10%",
                tactical_utility=True,
            ),
            "target_paint": DoctrinePerk("target_paint", "Temporary vision mark utility", tactical_utility=True),
        },
    ),
    "fortify_front": DoctrineDefinition(
        doctrine_id="fortify_front",
        max_choices=2,
        perks={
            "repair_drones": DoctrinePerk("repair_drones", "Repair utility drones", tactical_utility=True),
            "sensor_mesh": DoctrinePerk("sensor_mesh", "Improved flank detection", tactical_utility=True),
            "rapid_sandbags": DoctrinePerk("rapid_sandbags", "Faster cover setup", tactical_utility=True),
        },
    ),
}

RANKED_SAFE_MUTATORS: Dict[str, SeasonalMutator] = {
    "dust_front": SeasonalMutator(
        mutator_id="dust_front",
        description="Periodic dust gust lowers long-range vision by 6% for both teams.",
        symmetric=True,
        max_numeric_effect_percent=6.0,
    ),
    "signal_interference": SeasonalMutator(
        mutator_id="signal_interference",
        description="Radar pulses are 8% less frequent for all players.",
        symmetric=True,
        max_numeric_effect_percent=8.0,
    ),
}


def validate_doctrine_loadout(loadout: DoctrineLoadout) -> List[str]:
    errors: List[str] = []
    definition = DOCTRINE_CATALOG.get(loadout.doctrineId)
    if definition is None:
        return ["unknown_doctrine"]

    if len(loadout.perkChoices) > definition.max_choices:
        errors.append("too_many_perk_choices")

    for perk in loadout.perkChoices:
        selected = definition.perks.get(perk)
        if selected is None:
            errors.append(f"invalid_perk:{perk}")
            continue

        # Hard integrity guardrail for ranked-safe doctrine: no hard combat/eco boosts.
        if selected.combat_modifier_percent > 0.0:
            errors.append(f"forbidden_combat_modifier:{perk}")
        if selected.eco_modifier_percent > 0.0:
            errors.append(f"forbidden_economy_modifier:{perk}")

    return errors


def validate_ranked_safe_mutator(mutator_id: str) -> bool:
    mutator = RANKED_SAFE_MUTATORS.get(mutator_id)
    if mutator is None:
        return False
    if not mutator.symmetric:
        return False
    if mutator.max_numeric_effect_percent > 10.0:
        return False
    return True
