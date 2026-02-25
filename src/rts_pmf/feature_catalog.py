from __future__ import annotations

from dataclasses import dataclass
from typing import List


@dataclass(frozen=True)
class FeatureCard:
    name: str
    pillar: str
    retention_effect: str
    ranked_safe: bool


CORE_ADDICTIVE_SYSTEMS: List[FeatureCard] = [
    FeatureCard("power_spike_windows", "match_pacing", "forces comeback windows and timing races", True),
    FeatureCard("commander_doctrine_draft", "pre_match_strategy", "adds novelty and mindgames per queue", True),
    FeatureCard("map_objective_layer", "macro_decision_density", "prevents passive turtling", True),
    FeatureCard("team_synergy_ultimates", "social_clutch", "creates coordinated high moments", True),
    FeatureCard("execution_score_style_xp", "mastery", "turns losses into progress", True),
    FeatureCard("rivalry_system", "social_competition", "drives rematch compulsion", True),
    FeatureCard("replay_to_lesson", "skill_growth", "reduces churn after losses", True),
    FeatureCard("seasonal_tactical_mutators", "meta_refresh", "resets strategy novelty each season", True),
    FeatureCard("team_roles_in_queue", "coordination", "improves team cohesion before load", True),
    FeatureCard("clutch_economy_mechanics", "comeback_tension", "retains hope in losing states", True),
]

HIGH_UPSIDE_ADDITIONS: List[FeatureCard] = [
    FeatureCard("draftable_weather_fronts", "map_dynamics", "varied read-and-react flow", True),
    FeatureCard("fog_deception_structures", "information_warfare", "expands scouting mindgames", True),
    FeatureCard("mercenary_contracts", "risk_reward", "mid-match strategic pivots", True),
    FeatureCard("tactical_pause_tokens", "team_comms", "reduces coordination failures", True),
    FeatureCard("base_blueprint_templates", "execution_qol", "improves flow under pressure", True),
    FeatureCard("regional_voice_packs", "identity_cosmetics", "deepens emotional attachment", True),
    FeatureCard("dynamic_bounty_system", "anti_snowball", "targets runaway threats", True),
    FeatureCard("last_stand_protocol", "comeback", "late-game dramatic recoveries", True),
    FeatureCard("micro_challenge_mode", "training", "practice loops increase retention", True),
    FeatureCard("spectator_prediction_meta", "community", "boosts watchability and engagement", True),
    FeatureCard("weekly_faction_quests", "weekly_return", "predictable return cadence", True),
    FeatureCard("anti_smurf_confidence_model", "fairness", "protects onboarding and rank trust", True),
    FeatureCard("squad_identity_system", "social_bonding", "team persistence across sessions", True),
    FeatureCard("ranked_map_veto_and_weights", "agency", "reduces frustration and churn", True),
    FeatureCard("in_client_scrim_rooms", "competitive_scene", "supports grassroots competition", True),
    FeatureCard("shot_caller_tools", "team_coordination", "increases tactical clarity", True),
    FeatureCard("skill_linked_battle_pass", "non_p2w_progression", "reward skillful play", True),
    FeatureCard("legacy_mode_playlist", "nostalgia", "captures old-school segment", True),
    FeatureCard("event_weekend_3v3_tournaments", "seasonal_peaks", "drives urgency spikes", True),
    FeatureCard("ai_training_partner", "practice_companion", "faster mastery between queues", True),
]
