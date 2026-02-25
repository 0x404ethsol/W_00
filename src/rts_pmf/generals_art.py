from __future__ import annotations

from dataclasses import asdict
import re
from typing import Dict, List

from .models import GeneralAbilityDef, GeneralArtProfile, GeneralUnitDef


COUNTRIES: Dict[str, Dict[str, object]] = {
    "republic_of_karthos": {
        "countryId": "republic_of_karthos",
        "name": "Republic of Karthos",
        "capital": "Ironhaven",
        "region": "Continental industrial federation",
        "factionId": "iron_republic",
        "flagPalette": ["steel", "amber", "gunmetal"],
    },
    "zahra_nomad_sultanate": {
        "countryId": "zahra_nomad_sultanate",
        "name": "Zahra Nomad Sultanate",
        "capital": "Qadir Sprawl",
        "region": "Arid trade and salvage belts",
        "factionId": "dust_raiders",
        "flagPalette": ["sand", "rust", "charcoal"],
    },
    "vesper_foundry_collective": {
        "countryId": "vesper_foundry_collective",
        "name": "Vesper Foundry Collective",
        "capital": "Cinder Axis",
        "region": "Volcanic industrial arcologies",
        "factionId": "midnight_foundry",
        "flagPalette": ["obsidian", "copper", "ember"],
    },
    "polar_directorate_helion": {
        "countryId": "polar_directorate_helion",
        "name": "Polar Directorate of Helion",
        "capital": "White Bastion",
        "region": "Northern ice logistics corridor",
        "factionId": "glacial_front",
        "flagPalette": ["ice", "navy", "silver"],
    },
}


GENERAL_ROSTER: List[Dict[str, str]] = [
    {
        "generalId": "bulwark_marshal",
        "factionId": "iron_republic",
        "name": "Bulwark Marshal",
        "specialization": "heavy_armor",
        "summary": "Tank columns and fortified ground pressure.",
        "countryId": "republic_of_karthos",
        "originCity": "Bastion Ark",
        "voiceDialect": "karthic_core",
        "loreArcId": "arc_bulwark_line",
    },
    {
        "generalId": "sky_bastion",
        "factionId": "iron_republic",
        "name": "Sky Bastion",
        "specialization": "air_dominance",
        "summary": "Air superiority with anti-air support webs.",
        "countryId": "republic_of_karthos",
        "originCity": "Aerion Reach",
        "voiceDialect": "karthic_flight",
        "loreArcId": "arc_aerion_shadow",
    },
    {
        "generalId": "ghost_artillery",
        "factionId": "iron_republic",
        "name": "Ghost Artillery",
        "specialization": "stealth_precision",
        "summary": "Stealth reconnaissance and precision strikes.",
        "countryId": "republic_of_karthos",
        "originCity": "Night Relay",
        "voiceDialect": "karthic_blacknet",
        "loreArcId": "arc_ghost_signal",
    },
    {
        "generalId": "sand_wraith",
        "factionId": "dust_raiders",
        "name": "Sand Wraith",
        "specialization": "stealth_harass",
        "summary": "Ambush routes and information denial play.",
        "countryId": "zahra_nomad_sultanate",
        "originCity": "Dune Veil",
        "voiceDialect": "zahri_veil",
        "loreArcId": "arc_dune_whispers",
    },
    {
        "generalId": "raptor_queen",
        "factionId": "dust_raiders",
        "name": "Raptor Queen",
        "specialization": "air_raid",
        "summary": "Fast aerial harassment and retreat tempo.",
        "countryId": "zahra_nomad_sultanate",
        "originCity": "Red Mesa",
        "voiceDialect": "zahri_ridge",
        "loreArcId": "arc_raptor_storm",
    },
    {
        "generalId": "scrap_khan",
        "factionId": "dust_raiders",
        "name": "Scrap Khan",
        "specialization": "light_vehicle",
        "summary": "Light vehicle flood and salvage economy spikes.",
        "countryId": "zahra_nomad_sultanate",
        "originCity": "Iron Bazaar",
        "voiceDialect": "zahri_bazaar",
        "loreArcId": "arc_scrap_crown",
    },
    {
        "generalId": "prism_matriarch",
        "factionId": "midnight_foundry",
        "name": "Prism Matriarch",
        "specialization": "laser_scaling",
        "summary": "Laser-beam scaling and range pressure.",
        "countryId": "vesper_foundry_collective",
        "originCity": "Glass Spire",
        "voiceDialect": "vesper_prismatic",
        "loreArcId": "arc_glass_doctrine",
    },
    {
        "generalId": "molten_fist",
        "factionId": "midnight_foundry",
        "name": "Molten Fist",
        "specialization": "siege_fire",
        "summary": "Siege fire lanes and structure breakpoints.",
        "countryId": "vesper_foundry_collective",
        "originCity": "Furnace Ring",
        "voiceDialect": "vesper_molten",
        "loreArcId": "arc_ring_of_cinders",
    },
    {
        "generalId": "drone_savant",
        "factionId": "midnight_foundry",
        "name": "Drone Savant",
        "specialization": "autonomous_support",
        "summary": "Remote drones for support and map control.",
        "countryId": "vesper_foundry_collective",
        "originCity": "Relay Vault",
        "voiceDialect": "vesper_signal",
        "loreArcId": "arc_relay_singularity",
    },
    {
        "generalId": "aegis_spear",
        "factionId": "glacial_front",
        "name": "Aegis Spear",
        "specialization": "long_range_ground",
        "summary": "Disciplined range control and lane anchoring.",
        "countryId": "polar_directorate_helion",
        "originCity": "Icewall Citadel",
        "voiceDialect": "helion_command",
        "loreArcId": "arc_icewall_breach",
    },
    {
        "generalId": "whiteout_wing",
        "factionId": "glacial_front",
        "name": "Whiteout Wing",
        "specialization": "air_ecm",
        "summary": "Air control plus electronic disruption windows.",
        "countryId": "polar_directorate_helion",
        "originCity": "Frost Harbor",
        "voiceDialect": "helion_aviary",
        "loreArcId": "arc_whiteout_vector",
    },
    {
        "generalId": "black_signal",
        "factionId": "glacial_front",
        "name": "Black Signal",
        "specialization": "jamming_cloak",
        "summary": "Cloak-jam warfare with scouting punish tools.",
        "countryId": "polar_directorate_helion",
        "originCity": "Null Station",
        "voiceDialect": "helion_blackline",
        "loreArcId": "arc_null_echo",
    },
]


GENERAL_POWERS: Dict[str, Dict[str, object]] = {
    "bulwark_marshal": {
        "passive": "Reinforced Logistics",
        "activeA": "Aegis Overdrive",
        "activeB": "Siege Beacon",
    },
    "sky_bastion": {
        "passive": "Flight Corridor",
        "activeA": "Intercept Grid",
        "activeB": "Skyhammer Strike",
    },
    "ghost_artillery": {
        "passive": "Signal Fade",
        "activeA": "Ghost Mark",
        "activeB": "Shadow Volley",
    },
    "sand_wraith": {
        "passive": "Dustcloak Mobility",
        "activeA": "Mirage Decoy",
        "activeB": "Ambush Circuit",
    },
    "raptor_queen": {
        "passive": "Raid Momentum",
        "activeA": "Raptor Dive",
        "activeB": "Burn Route",
    },
    "scrap_khan": {
        "passive": "Salvage Dividend",
        "activeA": "Scrap Rush",
        "activeB": "Jury-Rig Overclock",
    },
    "prism_matriarch": {
        "passive": "Beam Coherence",
        "activeA": "Prism Lock",
        "activeB": "Lattice Surge",
    },
    "molten_fist": {
        "passive": "Thermal Pressure",
        "activeA": "Magma Shell",
        "activeB": "Furnace Quake",
    },
    "drone_savant": {
        "passive": "Drone Mesh",
        "activeA": "Swarm Dispatch",
        "activeB": "Recovery Net",
    },
    "aegis_spear": {
        "passive": "Range Discipline",
        "activeA": "Lance Focus",
        "activeB": "Overwatch Barrage",
    },
    "whiteout_wing": {
        "passive": "Whiteout Evasion",
        "activeA": "ECM Cloud",
        "activeB": "Polar Intercept",
    },
    "black_signal": {
        "passive": "Spectral Interference",
        "activeA": "Blackout Pulse",
        "activeB": "Cloak Break",
    },
}


GENERAL_UNITS: Dict[str, List[Dict[str, object]]] = {
    "bulwark_marshal": [
        {"unitId": "rampart_apc", "techTier": 1, "role": "frontline_transport", "cost": 120, "buildTime": 7.5, "counterClass": "anti_infantry"},
        {"unitId": "cerberus_mbt", "techTier": 2, "role": "main_battle_tank", "cost": 250, "buildTime": 12.0, "counterClass": "anti_armor"},
        {"unitId": "bastion_flak_carriage", "techTier": 2, "role": "anti_air", "cost": 210, "buildTime": 11.0, "counterClass": "anti_air"},
        {"unitId": "atlas_juggernaut", "techTier": 3, "role": "assault_superheavy", "cost": 420, "buildTime": 18.0, "counterClass": "siege_breaker"},
    ],
    "sky_bastion": [
        {"unitId": "talon_vtol_scout", "techTier": 1, "role": "air_scout", "cost": 110, "buildTime": 7.0, "counterClass": "recon"},
        {"unitId": "helix_gunship", "techTier": 2, "role": "gunship", "cost": 220, "buildTime": 11.0, "counterClass": "anti_light"},
        {"unitId": "stormhawk_bomber", "techTier": 2, "role": "air_siege", "cost": 260, "buildTime": 12.5, "counterClass": "anti_structure"},
        {"unitId": "cyclone_sam_carrier", "techTier": 3, "role": "air_denial", "cost": 350, "buildTime": 16.0, "counterClass": "anti_air"},
    ],
    "ghost_artillery": [
        {"unitId": "specter_recon_bike", "techTier": 1, "role": "recon_harass", "cost": 95, "buildTime": 6.5, "counterClass": "vision_control"},
        {"unitId": "wraith_mortar_team", "techTier": 2, "role": "indirect_fire", "cost": 180, "buildTime": 10.0, "counterClass": "zone_control"},
        {"unitId": "mirage_howitzer", "techTier": 2, "role": "siege_artillery", "cost": 270, "buildTime": 13.0, "counterClass": "anti_structure"},
        {"unitId": "eclipse_rail_battery", "techTier": 3, "role": "precision_siege", "cost": 390, "buildTime": 17.0, "counterClass": "long_range"},
    ],
    "sand_wraith": [
        {"unitId": "jackal_raider", "techTier": 1, "role": "fast_harass", "cost": 90, "buildTime": 6.0, "counterClass": "flanker"},
        {"unitId": "veil_sniper_cell", "techTier": 2, "role": "pick_off", "cost": 170, "buildTime": 9.5, "counterClass": "anti_light"},
        {"unitId": "scorpion_technical", "techTier": 2, "role": "ambush_vehicle", "cost": 210, "buildTime": 10.5, "counterClass": "hit_and_run"},
        {"unitId": "sandshade_assault_crawler", "techTier": 3, "role": "stealth_assault", "cost": 330, "buildTime": 15.0, "counterClass": "frontline_break"},
    ],
    "raptor_queen": [
        {"unitId": "kite_rotorcraft", "techTier": 1, "role": "air_harass", "cost": 105, "buildTime": 6.8, "counterClass": "harass"},
        {"unitId": "raptor_strike_vtol", "techTier": 2, "role": "strike_air", "cost": 225, "buildTime": 10.8, "counterClass": "anti_infantry"},
        {"unitId": "mantis_rocket_truck", "techTier": 2, "role": "mobile_rocket", "cost": 205, "buildTime": 10.0, "counterClass": "anti_air"},
        {"unitId": "dust_talon_heavy_bomber", "techTier": 3, "role": "heavy_bomber", "cost": 370, "buildTime": 16.5, "counterClass": "anti_structure"},
    ],
    "scrap_khan": [
        {"unitId": "hyena_buggy", "techTier": 1, "role": "raider_buggy", "cost": 80, "buildTime": 5.8, "counterClass": "harass"},
        {"unitId": "rustback_assault_car", "techTier": 2, "role": "assault_vehicle", "cost": 165, "buildTime": 9.2, "counterClass": "anti_light"},
        {"unitId": "forge_ram_tankette", "techTier": 2, "role": "swarm_tankette", "cost": 175, "buildTime": 9.8, "counterClass": "anti_armor"},
        {"unitId": "khanbreaker_mobile_forge", "techTier": 3, "role": "siege_support", "cost": 340, "buildTime": 15.5, "counterClass": "siege_breaker"},
    ],
    "prism_matriarch": [
        {"unitId": "lancer_trooper", "techTier": 1, "role": "beam_infantry", "cost": 110, "buildTime": 7.2, "counterClass": "anti_light"},
        {"unitId": "prism_walker", "techTier": 2, "role": "beam_skirmisher", "cost": 215, "buildTime": 11.2, "counterClass": "mid_range"},
        {"unitId": "refraction_tank", "techTier": 2, "role": "beam_tank", "cost": 255, "buildTime": 12.2, "counterClass": "anti_armor"},
        {"unitId": "aurora_beam_platform", "techTier": 3, "role": "beam_siege", "cost": 395, "buildTime": 17.2, "counterClass": "long_range"},
    ],
    "molten_fist": [
        {"unitId": "ember_sapper", "techTier": 1, "role": "demolition", "cost": 105, "buildTime": 7.0, "counterClass": "anti_structure"},
        {"unitId": "pyre_siege_tank", "techTier": 2, "role": "flame_siege", "cost": 245, "buildTime": 12.0, "counterClass": "anti_structure"},
        {"unitId": "crucible_flame_carrier", "techTier": 2, "role": "flame_support", "cost": 220, "buildTime": 11.4, "counterClass": "anti_infantry"},
        {"unitId": "inferno_drill_colossus", "techTier": 3, "role": "super_siege", "cost": 430, "buildTime": 18.2, "counterClass": "siege_breaker"},
    ],
    "drone_savant": [
        {"unitId": "scout_drone_pod", "techTier": 1, "role": "recon_drone", "cost": 95, "buildTime": 6.5, "counterClass": "recon"},
        {"unitId": "repair_drone_rig", "techTier": 2, "role": "field_repair", "cost": 185, "buildTime": 10.0, "counterClass": "sustain"},
        {"unitId": "hunter_drone_carrier", "techTier": 2, "role": "drone_offense", "cost": 235, "buildTime": 11.8, "counterClass": "anti_light"},
        {"unitId": "overseer_command_array", "techTier": 3, "role": "drone_command", "cost": 360, "buildTime": 16.2, "counterClass": "macro_support"},
    ],
    "aegis_spear": [
        {"unitId": "pike_infantry", "techTier": 1, "role": "line_infantry", "cost": 115, "buildTime": 7.3, "counterClass": "anti_light"},
        {"unitId": "aegis_ifv", "techTier": 2, "role": "support_ifv", "cost": 205, "buildTime": 10.7, "counterClass": "anti_infantry"},
        {"unitId": "spearhead_rail_tank", "techTier": 2, "role": "rail_tank", "cost": 265, "buildTime": 12.7, "counterClass": "anti_armor"},
        {"unitId": "glacier_bastion_gun", "techTier": 3, "role": "long_range_emplacement", "cost": 390, "buildTime": 17.5, "counterClass": "long_range"},
    ],
    "whiteout_wing": [
        {"unitId": "snowhawk_fighter", "techTier": 1, "role": "air_interceptor", "cost": 110, "buildTime": 6.9, "counterClass": "anti_air"},
        {"unitId": "whiteout_gunship", "techTier": 2, "role": "air_gunship", "cost": 220, "buildTime": 10.9, "counterClass": "anti_light"},
        {"unitId": "frostline_missile_sled", "techTier": 2, "role": "missile_support", "cost": 215, "buildTime": 10.4, "counterClass": "anti_air"},
        {"unitId": "aurora_storm_carrier", "techTier": 3, "role": "ecm_carrier", "cost": 375, "buildTime": 16.8, "counterClass": "disruption"},
    ],
    "black_signal": [
        {"unitId": "shade_operative", "techTier": 1, "role": "infiltration", "cost": 100, "buildTime": 6.6, "counterClass": "stealth"},
        {"unitId": "null_jammer_truck", "techTier": 2, "role": "jamming_support", "cost": 195, "buildTime": 10.1, "counterClass": "disruption"},
        {"unitId": "phantom_rail_apc", "techTier": 2, "role": "stealth_transport", "cost": 225, "buildTime": 11.1, "counterClass": "flanker"},
        {"unitId": "obsidian_command_node", "techTier": 3, "role": "command_disruptor", "cost": 365, "buildTime": 16.0, "counterClass": "ecm"},
    ],
}


GENERAL_ART_PROFILES: List[GeneralArtProfile] = [
    GeneralArtProfile(
        generalId=item["generalId"],
        factionId=item["factionId"],
        portraitStyleId=f"{item['factionId']}_portrait_v1",
        voicePackId=f"{item['generalId']}_voice_v1",
        vfxThemeId=f"{item['specialization']}_vfx_v1",
        hudAccentId=f"{item['factionId']}_hud_v1",
        silhouetteClass=f"{item['specialization']}_silhouette",
        countryId=item["countryId"],
        originCity=item["originCity"],
        voiceDialect=item["voiceDialect"],
        loreArcId=item["loreArcId"],
    )
    for item in GENERAL_ROSTER
]


def _ability_row(general_id: str, ability_id: str, slot: str, cooldown: float, energy: float, target_mode: str) -> GeneralAbilityDef:
    return GeneralAbilityDef(
        generalId=general_id,
        abilityId=ability_id,
        slot=slot,
        cooldownSec=cooldown,
        energyCost=energy,
        targetMode=target_mode,
        effectTags=["tempo", "combat", "general_identity"] if slot != "passive" else ["passive", "doctrine"],
        counterTags=["scout", "disengage", "timing_punish"] if slot != "passive" else ["tech_switch"],
    )


def _slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_")


GENERAL_ABILITY_DEFS: List[GeneralAbilityDef] = []
for general_id, row in GENERAL_POWERS.items():
    GENERAL_ABILITY_DEFS.extend(
        [
            _ability_row(general_id, _slug(str(row["passive"])), "passive", 0.0, 0.0, "none"),
            _ability_row(general_id, _slug(str(row["activeA"])), "activeA", 38.0, 35.0, "point"),
            _ability_row(general_id, _slug(str(row["activeB"])), "activeB", 62.0, 55.0, "area"),
        ]
    )


GENERAL_UNIT_DEFS: List[GeneralUnitDef] = []
for general_id, units in GENERAL_UNITS.items():
    for unit in units:
        GENERAL_UNIT_DEFS.append(
            GeneralUnitDef(
                generalId=general_id,
                unitId=str(unit["unitId"]),
                techTier=int(unit["techTier"]),
                role=str(unit["role"]),
                cost=int(unit["cost"]),
                buildTime=float(unit["buildTime"]),
                counterClass=str(unit["counterClass"]),
            )
        )


def generals_catalog() -> Dict[str, object]:
    by_faction: Dict[str, List[Dict[str, str]]] = {}
    for entry in GENERAL_ROSTER:
        by_faction.setdefault(entry["factionId"], []).append(dict(entry))
    return {
        "totalGenerals": len(GENERAL_ROSTER),
        "factionCount": len(by_faction),
        "generalsPerFaction": 3,
        "byFaction": by_faction,
    }


def general_art_profiles() -> Dict[str, object]:
    return {
        "profiles": [asdict(p) for p in GENERAL_ART_PROFILES],
        "catalog": generals_catalog(),
    }


def general_powers_catalog() -> Dict[str, object]:
    by_general: Dict[str, List[Dict[str, object]]] = {}
    for power in GENERAL_ABILITY_DEFS:
        by_general.setdefault(power.generalId, []).append(asdict(power))
    return {
        "powerModel": "1_passive_plus_2_active",
        "abilities": [asdict(item) for item in GENERAL_ABILITY_DEFS],
        "byGeneral": by_general,
    }


def general_units_catalog() -> Dict[str, object]:
    by_general: Dict[str, List[Dict[str, object]]] = {}
    for unit in GENERAL_UNIT_DEFS:
        by_general.setdefault(unit.generalId, []).append(asdict(unit))
    return {
        "uniqueUnitsPerGeneral": 4,
        "units": [asdict(item) for item in GENERAL_UNIT_DEFS],
        "byGeneral": by_general,
    }


def lore_countries_catalog() -> Dict[str, object]:
    return {
        "countries": list(COUNTRIES.values()),
        "count": len(COUNTRIES),
    }


def lore_general_card(general_id: str) -> Dict[str, object]:
    profile = next((item for item in GENERAL_ROSTER if item["generalId"] == general_id), None)
    if profile is None:
        raise ValueError("unknown_general")
    country = COUNTRIES[profile["countryId"]]
    powers = [asdict(item) for item in GENERAL_ABILITY_DEFS if item.generalId == general_id]
    units = [asdict(item) for item in GENERAL_UNIT_DEFS if item.generalId == general_id]
    return {
        "general": profile,
        "country": country,
        "powers": powers,
        "units": units,
        "loreCard": {
            "headline": f"{profile['name']} of {profile['originCity']}",
            "arcId": profile["loreArcId"],
            "voiceDialect": profile["voiceDialect"],
            "fantasy": profile["summary"],
        },
    }


def general_release_calendar() -> Dict[str, object]:
    return {
        "seasonCadenceWeeks": 8,
        "releaseModel": "one_general_per_season",
        "rankedAccessPolicy": "global_unlock_date",
        "earlyAccessPolicy": "unranked_and_custom_only",
        "upcoming": [
            {
                "seasonId": "alpha_s02",
                "generalId": "dust_raiders_void_lancer",
                "earlyAccessAt": "2026-04-16",
                "globalRankedUnlockAt": "2026-04-30",
            },
            {
                "seasonId": "alpha_s03",
                "generalId": "iron_republic_arc_sentinel",
                "earlyAccessAt": "2026-06-11",
                "globalRankedUnlockAt": "2026-06-25",
            },
        ],
    }


def landing_content() -> Dict[str, object]:
    return {
        "theme": "competitive_rts_power",
        "hero": {
            "title": "Command At Scale",
            "subtitle": "Authentic old-school RTS tension with modern speed, visuals, and team play.",
            "tagline": "4 factions. 12 generals. 1v1 / 2v2 / 3v3 ladder.",
        },
        "cta": {
            "primary": {"label": "Play Skirmish", "href": "/game.html"},
            "secondary": {"label": "Start Commander Trials", "href": "/onboarding.html"},
            "tertiary": {"label": "Open Command Console", "href": "/"},
        },
        "pillars": [
            {"id": "ranked", "label": "Deterministic Ranked Lockstep"},
            {"id": "factions", "label": "Original-IP Factions + General Specialists"},
            {"id": "integrity", "label": "No Pay-to-Win. Cosmetics + Lore Only"},
            {"id": "maps", "label": "Small / Medium / Large Competitive Maps"},
        ],
        "countries": list(COUNTRIES.values()),
        "catalog": generals_catalog(),
    }
