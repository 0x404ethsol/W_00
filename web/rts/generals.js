const DEFAULT_PRODUCTION = Object.freeze({
  costMultiplier: 1.0,
  buildTimeMultiplier: 1.0,
});

const DEFAULT_UNIT_MOD = Object.freeze({
  hpMultiplier: 1.0,
  speedMultiplier: 1.0,
  damageMultiplier: 1.0,
  gatherMultiplier: 1.0,
  rangeBonus: 0,
});

const DEFAULT_TEAM_TUNING = Object.freeze({
  loanMultiplier: 1.0,
  loanCooldownMultiplier: 1.0,
  synergyGainMultiplier: 1.0,
  synergyDurationBonusSec: 0,
  bountyBonusFlat: 0,
  spikeBuildMultiplier: 1.0,
});

const GENERAL_DATA = Object.freeze({
  iron_republic: [
    {
      id: "bulwark_marshal",
      name: "Bulwark Marshal",
      specialization: "Armor Spearhead",
      summary: "Frontline tanks and fortress-style breakthroughs.",
      production: {
        tank: { costMultiplier: 0.92, buildTimeMultiplier: 0.9 },
        rifle: { costMultiplier: 1.05, buildTimeMultiplier: 1.04 },
      },
      modifiers: {
        tank: { hpMultiplier: 1.12, speedMultiplier: 0.94, damageMultiplier: 1.08, rangeBonus: 4 },
        rifle: { hpMultiplier: 1.03, speedMultiplier: 0.97, damageMultiplier: 1.0, rangeBonus: 0 },
      },
      team: {
        synergyGainMultiplier: 0.96,
        synergyDurationBonusSec: 1,
      },
    },
    {
      id: "sky_bastion",
      name: "Sky Bastion",
      specialization: "Air Superiority",
      summary: "Fast-response command doctrine and tactical overflight control.",
      production: {
        rifle: { costMultiplier: 0.96, buildTimeMultiplier: 0.92 },
        worker: { costMultiplier: 0.98, buildTimeMultiplier: 0.95 },
        tank: { costMultiplier: 1.04, buildTimeMultiplier: 1.05 },
      },
      modifiers: {
        worker: { hpMultiplier: 0.98, speedMultiplier: 1.06, gatherMultiplier: 1.03 },
        rifle: { hpMultiplier: 0.96, speedMultiplier: 1.1, damageMultiplier: 0.98, rangeBonus: 6 },
        tank: { hpMultiplier: 0.97, speedMultiplier: 1.02, damageMultiplier: 0.95, rangeBonus: -2 },
      },
      team: {
        synergyGainMultiplier: 1.08,
        spikeBuildMultiplier: 1.06,
      },
    },
    {
      id: "ghost_artillery",
      name: "Ghost Artillery",
      specialization: "Stealth Precision",
      summary: "Low-signature scouting and long-line precision fire.",
      production: {
        rifle: { costMultiplier: 1.0, buildTimeMultiplier: 0.97 },
        tank: { costMultiplier: 1.02, buildTimeMultiplier: 1.04 },
      },
      modifiers: {
        rifle: { hpMultiplier: 0.94, speedMultiplier: 1.04, damageMultiplier: 1.07, rangeBonus: 12 },
        tank: { hpMultiplier: 0.96, speedMultiplier: 1.0, damageMultiplier: 1.04, rangeBonus: 10 },
      },
      team: {
        loanCooldownMultiplier: 0.92,
        bountyBonusFlat: 6,
      },
    },
  ],
  dust_raiders: [
    {
      id: "sand_wraith",
      name: "Sand Wraith",
      specialization: "Stealth Harass",
      summary: "Ambush rhythms, relocation tempo, and concealment routes.",
      production: {
        rifle: { costMultiplier: 0.95, buildTimeMultiplier: 0.91 },
        worker: { costMultiplier: 0.96, buildTimeMultiplier: 0.94 },
      },
      modifiers: {
        worker: { hpMultiplier: 0.94, speedMultiplier: 1.08, gatherMultiplier: 1.04 },
        rifle: { hpMultiplier: 0.92, speedMultiplier: 1.12, damageMultiplier: 0.98, rangeBonus: 8 },
        tank: { hpMultiplier: 0.9, speedMultiplier: 1.08, damageMultiplier: 0.93, rangeBonus: 0 },
      },
      team: {
        bountyBonusFlat: 8,
        synergyGainMultiplier: 1.03,
      },
    },
    {
      id: "raptor_queen",
      name: "Raptor Queen",
      specialization: "Raid Air Wings",
      summary: "Raiding command doctrine with aggressive tempo spikes.",
      production: {
        worker: { costMultiplier: 0.97, buildTimeMultiplier: 0.93 },
        rifle: { costMultiplier: 0.94, buildTimeMultiplier: 0.9 },
        tank: { costMultiplier: 1.03, buildTimeMultiplier: 0.96 },
      },
      modifiers: {
        worker: { hpMultiplier: 0.95, speedMultiplier: 1.09, gatherMultiplier: 1.03 },
        rifle: { hpMultiplier: 0.9, speedMultiplier: 1.14, damageMultiplier: 0.95, rangeBonus: 4 },
        tank: { hpMultiplier: 0.92, speedMultiplier: 1.12, damageMultiplier: 0.9, rangeBonus: -6 },
      },
      team: {
        spikeBuildMultiplier: 1.1,
        synergyGainMultiplier: 1.08,
      },
    },
    {
      id: "scrap_khan",
      name: "Scrap Khan",
      specialization: "Light Vehicle Flood",
      summary: "Mass-production breakthroughs and salvage pressure windows.",
      production: {
        tank: { costMultiplier: 0.88, buildTimeMultiplier: 0.85 },
        worker: { costMultiplier: 1.02, buildTimeMultiplier: 1.03 },
      },
      modifiers: {
        worker: { hpMultiplier: 0.96, speedMultiplier: 1.02, gatherMultiplier: 1.0 },
        rifle: { hpMultiplier: 1.0, speedMultiplier: 1.0, damageMultiplier: 0.98, rangeBonus: 0 },
        tank: { hpMultiplier: 0.88, speedMultiplier: 1.12, damageMultiplier: 1.04, rangeBonus: -2 },
      },
      team: {
        loanMultiplier: 1.08,
        loanCooldownMultiplier: 0.96,
      },
    },
  ],
  midnight_foundry: [
    {
      id: "prism_matriarch",
      name: "Prism Matriarch",
      specialization: "Laser Scaling",
      summary: "Beam ladders and precision scaling at range.",
      production: {
        rifle: { costMultiplier: 1.03, buildTimeMultiplier: 1.01 },
        tank: { costMultiplier: 1.06, buildTimeMultiplier: 1.05 },
      },
      modifiers: {
        rifle: { hpMultiplier: 0.98, speedMultiplier: 0.97, damageMultiplier: 1.12, rangeBonus: 10 },
        tank: { hpMultiplier: 1.0, speedMultiplier: 0.94, damageMultiplier: 1.1, rangeBonus: 12 },
      },
      team: {
        synergyDurationBonusSec: 2,
      },
    },
    {
      id: "molten_fist",
      name: "Molten Fist",
      specialization: "Siege Fire",
      summary: "Heavy siege lanes with punishing structure pressure.",
      production: {
        tank: { costMultiplier: 1.02, buildTimeMultiplier: 0.96 },
      },
      modifiers: {
        worker: { hpMultiplier: 1.02, speedMultiplier: 0.96, gatherMultiplier: 0.96 },
        rifle: { hpMultiplier: 1.02, speedMultiplier: 0.94, damageMultiplier: 1.08, rangeBonus: 4 },
        tank: { hpMultiplier: 1.08, speedMultiplier: 0.9, damageMultiplier: 1.14, rangeBonus: 4 },
      },
      team: {
        bountyBonusFlat: 5,
        spikeBuildMultiplier: 1.04,
      },
    },
    {
      id: "drone_savant",
      name: "Drone Savant",
      specialization: "Autonomous Support",
      summary: "Operator-centric command network with sustained macro resilience.",
      production: {
        worker: { costMultiplier: 0.9, buildTimeMultiplier: 0.85 },
        rifle: { costMultiplier: 1.01, buildTimeMultiplier: 0.98 },
      },
      modifiers: {
        worker: { hpMultiplier: 1.06, speedMultiplier: 1.02, gatherMultiplier: 1.12 },
        rifle: { hpMultiplier: 1.0, speedMultiplier: 1.01, damageMultiplier: 1.0, rangeBonus: 2 },
        tank: { hpMultiplier: 1.0, speedMultiplier: 0.95, damageMultiplier: 0.98, rangeBonus: 2 },
      },
      team: {
        loanMultiplier: 1.12,
        loanCooldownMultiplier: 0.9,
        synergyGainMultiplier: 1.04,
      },
    },
  ],
  glacial_front: [
    {
      id: "aegis_spear",
      name: "Aegis Spear",
      specialization: "Long-Range Ground",
      summary: "Disciplined range-control and lane-lock play.",
      production: {
        rifle: { costMultiplier: 1.02, buildTimeMultiplier: 1.02 },
        tank: { costMultiplier: 1.05, buildTimeMultiplier: 1.04 },
      },
      modifiers: {
        rifle: { hpMultiplier: 1.02, speedMultiplier: 0.94, damageMultiplier: 1.02, rangeBonus: 16 },
        tank: { hpMultiplier: 1.04, speedMultiplier: 0.9, damageMultiplier: 1.02, rangeBonus: 18 },
      },
      team: {
        synergyGainMultiplier: 0.97,
        synergyDurationBonusSec: 2,
      },
    },
    {
      id: "whiteout_wing",
      name: "Whiteout Wing",
      specialization: "Air ECM",
      summary: "Tempo control through rapid maneuver and disruption windows.",
      production: {
        worker: { costMultiplier: 0.97, buildTimeMultiplier: 0.95 },
        rifle: { costMultiplier: 0.99, buildTimeMultiplier: 0.94 },
        tank: { costMultiplier: 1.0, buildTimeMultiplier: 0.97 },
      },
      modifiers: {
        worker: { hpMultiplier: 0.97, speedMultiplier: 1.06, gatherMultiplier: 1.02 },
        rifle: { hpMultiplier: 0.95, speedMultiplier: 1.1, damageMultiplier: 0.97, rangeBonus: 8 },
        tank: { hpMultiplier: 0.96, speedMultiplier: 1.08, damageMultiplier: 0.94, rangeBonus: 6 },
      },
      team: {
        spikeBuildMultiplier: 1.08,
        synergyGainMultiplier: 1.1,
      },
    },
    {
      id: "black_signal",
      name: "Black Signal",
      specialization: "Jamming + Cloak",
      summary: "Electronic warfare with opportunistic burst windows.",
      production: {
        rifle: { costMultiplier: 1.0, buildTimeMultiplier: 0.93 },
        worker: { costMultiplier: 1.0, buildTimeMultiplier: 0.98 },
      },
      modifiers: {
        worker: { hpMultiplier: 0.98, speedMultiplier: 1.04, gatherMultiplier: 1.01 },
        rifle: { hpMultiplier: 0.93, speedMultiplier: 1.08, damageMultiplier: 1.06, rangeBonus: 10 },
        tank: { hpMultiplier: 0.95, speedMultiplier: 1.02, damageMultiplier: 1.03, rangeBonus: 6 },
      },
      team: {
        bountyBonusFlat: 7,
        loanCooldownMultiplier: 0.94,
      },
    },
  ],
});

function validFactionId(factionId) {
  return GENERAL_DATA[factionId] ? factionId : "iron_republic";
}

function normalizeMultiplier(value, fallback = 1.0) {
  const n = Number(value);
  if (!Number.isFinite(n)) return fallback;
  return Math.max(0.78, Math.min(1.25, n));
}

function normalizeRangeBonus(value, fallback = 0) {
  const n = Number(value);
  if (!Number.isFinite(n)) return fallback;
  return Math.max(-20, Math.min(28, Math.round(n)));
}

const ALL_GENERALS = Object.freeze(
  Object.keys(GENERAL_DATA).flatMap((factionId) =>
    GENERAL_DATA[factionId].map((general) => ({
      ...general,
      factionId,
    }))
  )
);

const GENERAL_BY_ID = Object.freeze(
  ALL_GENERALS.reduce((acc, general) => {
    acc[general.id] = general;
    return acc;
  }, {})
);

function abilityDef({
  abilityId,
  slot,
  label,
  energyCost,
  cooldownSec,
  targetMode,
  counterplayTags,
  effectProfile,
}) {
  return {
    abilityId,
    slot,
    label,
    energyCost,
    cooldownSec,
    targetMode,
    counterplayTags: [...counterplayTags],
    effectProfile: { ...effectProfile },
  };
}

function makeAbilityKit({
  passiveId,
  passiveLabel,
  activeAId,
  activeALabel,
  activeAEffect,
  activeBId,
  activeBLabel,
  activeBEffect,
  energyRegenPerSec = 10,
}) {
  return Object.freeze({
    energyRegenPerSec,
    passive: abilityDef({
      abilityId: passiveId,
      slot: "passive",
      label: passiveLabel,
      energyCost: 0,
      cooldownSec: 0,
      targetMode: "none",
      counterplayTags: ["scouting", "tech_switch"],
      effectProfile: { type: "passive", modifier: "always_on" },
    }),
    activeA: abilityDef({
      abilityId: activeAId,
      slot: "activeA",
      label: activeALabel,
      energyCost: 35,
      cooldownSec: 38,
      targetMode: "point",
      counterplayTags: ["disengage", "scout_timing"],
      effectProfile: activeAEffect,
    }),
    activeB: abilityDef({
      abilityId: activeBId,
      slot: "activeB",
      label: activeBLabel,
      energyCost: 55,
      cooldownSec: 62,
      targetMode: "area",
      counterplayTags: ["spread", "mobility", "telegraph_react"],
      effectProfile: activeBEffect,
    }),
  });
}

const GENERAL_ABILITY_KITS = Object.freeze({
  bulwark_marshal: makeAbilityKit({
    passiveId: "reinforced_logistics",
    passiveLabel: "Reinforced Logistics",
    activeAId: "aegis_overdrive",
    activeALabel: "Aegis Overdrive",
    activeAEffect: { type: "team_aura", radius: 128, durationSec: 8, speedMul: 1.08, damageMul: 1.16 },
    activeBId: "siege_beacon",
    activeBLabel: "Siege Beacon",
    activeBEffect: { type: "area_strike", radius: 98, telegraphSec: 1.2, damage: 125 },
    energyRegenPerSec: 9.5,
  }),
  sky_bastion: makeAbilityKit({
    passiveId: "flight_corridor",
    passiveLabel: "Flight Corridor",
    activeAId: "intercept_grid",
    activeALabel: "Intercept Grid",
    activeAEffect: { type: "jam_field", radius: 132, durationSec: 7, enemyDamageMul: 0.84, enemyRangeBonus: -16 },
    activeBId: "skyhammer_strike",
    activeBLabel: "Skyhammer Strike",
    activeBEffect: { type: "area_strike", radius: 112, telegraphSec: 1.25, damage: 118 },
    energyRegenPerSec: 10.4,
  }),
  ghost_artillery: makeAbilityKit({
    passiveId: "signal_fade",
    passiveLabel: "Signal Fade",
    activeAId: "ghost_mark",
    activeALabel: "Ghost Mark",
    activeAEffect: { type: "team_aura", radius: 118, durationSec: 8, speedMul: 1.04, damageMul: 1.2, rangeBonus: 8 },
    activeBId: "shadow_volley",
    activeBLabel: "Shadow Volley",
    activeBEffect: { type: "area_strike", radius: 106, telegraphSec: 1.35, damage: 132 },
    energyRegenPerSec: 10.1,
  }),
  sand_wraith: makeAbilityKit({
    passiveId: "dustcloak_mobility",
    passiveLabel: "Dustcloak Mobility",
    activeAId: "mirage_decoy",
    activeALabel: "Mirage Decoy",
    activeAEffect: { type: "team_aura", radius: 128, durationSec: 7, speedMul: 1.16, damageMul: 1.02 },
    activeBId: "ambush_circuit",
    activeBLabel: "Ambush Circuit",
    activeBEffect: { type: "area_strike", radius: 96, telegraphSec: 1.2, damage: 122 },
    energyRegenPerSec: 10.6,
  }),
  raptor_queen: makeAbilityKit({
    passiveId: "raid_momentum",
    passiveLabel: "Raid Momentum",
    activeAId: "raptor_dive",
    activeALabel: "Raptor Dive",
    activeAEffect: { type: "team_aura", radius: 134, durationSec: 7, speedMul: 1.13, damageMul: 1.12 },
    activeBId: "burn_route",
    activeBLabel: "Burn Route",
    activeBEffect: { type: "area_strike", radius: 110, telegraphSec: 1.2, damage: 116 },
    energyRegenPerSec: 10.3,
  }),
  scrap_khan: makeAbilityKit({
    passiveId: "salvage_dividend",
    passiveLabel: "Salvage Dividend",
    activeAId: "scrap_rush",
    activeALabel: "Scrap Rush",
    activeAEffect: { type: "team_aura", radius: 126, durationSec: 8, speedMul: 1.1, damageMul: 1.1 },
    activeBId: "jury_rig_overclock",
    activeBLabel: "Jury-Rig Overclock",
    activeBEffect: { type: "repair_field", radius: 120, durationSec: 7, healPerSec: 18, damageMul: 1.05 },
    energyRegenPerSec: 9.8,
  }),
  prism_matriarch: makeAbilityKit({
    passiveId: "beam_coherence",
    passiveLabel: "Beam Coherence",
    activeAId: "prism_lock",
    activeALabel: "Prism Lock",
    activeAEffect: { type: "team_aura", radius: 130, durationSec: 8, speedMul: 1.0, damageMul: 1.22, rangeBonus: 10 },
    activeBId: "lattice_surge",
    activeBLabel: "Lattice Surge",
    activeBEffect: { type: "area_strike", radius: 114, telegraphSec: 1.35, damage: 124 },
    energyRegenPerSec: 9.7,
  }),
  molten_fist: makeAbilityKit({
    passiveId: "thermal_pressure",
    passiveLabel: "Thermal Pressure",
    activeAId: "magma_shell",
    activeALabel: "Magma Shell",
    activeAEffect: { type: "team_aura", radius: 124, durationSec: 8, speedMul: 0.96, damageMul: 1.24 },
    activeBId: "furnace_quake",
    activeBLabel: "Furnace Quake",
    activeBEffect: { type: "area_strike", radius: 120, telegraphSec: 1.4, damage: 142 },
    energyRegenPerSec: 9.4,
  }),
  drone_savant: makeAbilityKit({
    passiveId: "drone_mesh",
    passiveLabel: "Drone Mesh",
    activeAId: "swarm_dispatch",
    activeALabel: "Swarm Dispatch",
    activeAEffect: { type: "repair_field", radius: 126, durationSec: 8, healPerSec: 16, speedMul: 1.06 },
    activeBId: "recovery_net",
    activeBLabel: "Recovery Net",
    activeBEffect: { type: "jam_field", radius: 120, durationSec: 7, enemyDamageMul: 0.82, enemyRangeBonus: -20 },
    energyRegenPerSec: 10.0,
  }),
  aegis_spear: makeAbilityKit({
    passiveId: "range_discipline",
    passiveLabel: "Range Discipline",
    activeAId: "lance_focus",
    activeALabel: "Lance Focus",
    activeAEffect: { type: "team_aura", radius: 128, durationSec: 8, speedMul: 0.98, damageMul: 1.18, rangeBonus: 12 },
    activeBId: "overwatch_barrage",
    activeBLabel: "Overwatch Barrage",
    activeBEffect: { type: "area_strike", radius: 114, telegraphSec: 1.3, damage: 130 },
    energyRegenPerSec: 9.8,
  }),
  whiteout_wing: makeAbilityKit({
    passiveId: "whiteout_evasion",
    passiveLabel: "Whiteout Evasion",
    activeAId: "ecm_cloud",
    activeALabel: "ECM Cloud",
    activeAEffect: { type: "jam_field", radius: 134, durationSec: 7, enemyDamageMul: 0.8, enemyRangeBonus: -18 },
    activeBId: "polar_intercept",
    activeBLabel: "Polar Intercept",
    activeBEffect: { type: "area_strike", radius: 108, telegraphSec: 1.2, damage: 118 },
    energyRegenPerSec: 10.2,
  }),
  black_signal: makeAbilityKit({
    passiveId: "spectral_interference",
    passiveLabel: "Spectral Interference",
    activeAId: "blackout_pulse",
    activeALabel: "Blackout Pulse",
    activeAEffect: { type: "jam_field", radius: 130, durationSec: 8, enemyDamageMul: 0.78, enemyRangeBonus: -22 },
    activeBId: "cloak_break",
    activeBLabel: "Cloak Break",
    activeBEffect: { type: "area_strike", radius: 110, telegraphSec: 1.3, damage: 128 },
    energyRegenPerSec: 10.1,
  }),
});

function byGeneralId(generalId) {
  return GENERAL_BY_ID[generalId] || null;
}

export function generalsForFaction(factionId) {
  return GENERAL_DATA[validFactionId(factionId)].map((item) => ({
    id: item.id,
    name: item.name,
    specialization: item.specialization,
    summary: item.summary,
  }));
}

export function listGenerals() {
  return ALL_GENERALS.map((general) => ({ ...general }));
}

export function normalizeGeneralLoadout(loadout = {}, factionLoadout = {}) {
  const teamAFaction = validFactionId(factionLoadout.teamA || "iron_republic");
  const teamBFaction = validFactionId(factionLoadout.teamB || "dust_raiders");
  const teamAPool = generalsForFaction(teamAFaction);
  const teamBPool = generalsForFaction(teamBFaction);

  const teamAValid = teamAPool.some((g) => g.id === loadout.teamA);
  const teamBValid = teamBPool.some((g) => g.id === loadout.teamB);

  return {
    teamA: teamAValid ? loadout.teamA : teamAPool[0].id,
    teamB: teamBValid ? loadout.teamB : teamBPool[0].id,
  };
}

export function generalLabel(factionId, generalId) {
  const hit = generalsForFaction(factionId).find((g) => g.id === generalId);
  return hit ? hit.name : generalsForFaction(factionId)[0].name;
}

export function productionTuningForGeneral(generalId, unitId) {
  const general = byGeneralId(generalId);
  if (!general) return { ...DEFAULT_PRODUCTION };

  const tuning = general.production?.[unitId] || DEFAULT_PRODUCTION;
  return {
    costMultiplier: normalizeMultiplier(tuning.costMultiplier, 1.0),
    buildTimeMultiplier: normalizeMultiplier(tuning.buildTimeMultiplier, 1.0),
  };
}

export function applyGeneralModifiers(unit, generalId) {
  const general = byGeneralId(generalId);
  if (!general) return;

  const mod = general.modifiers?.[unit.unitId] || DEFAULT_UNIT_MOD;
  const hpMultiplier = normalizeMultiplier(mod.hpMultiplier, 1.0);
  const speedMultiplier = normalizeMultiplier(mod.speedMultiplier, 1.0);
  const damageMultiplier = normalizeMultiplier(mod.damageMultiplier, 1.0);
  const gatherMultiplier = normalizeMultiplier(mod.gatherMultiplier, 1.0);
  const rangeBonus = normalizeRangeBonus(mod.rangeBonus, 0);

  unit.generalId = general.id;
  unit.generalName = general.name;
  unit.maxHp = Math.max(1, Math.round(unit.maxHp * hpMultiplier));
  unit.hp = unit.maxHp;
  unit.moveSpeed = Math.max(0, Number((unit.moveSpeed * speedMultiplier).toFixed(2)));
  unit.attackDamage = Math.max(0, Math.round(unit.attackDamage * damageMultiplier));
  unit.attackRange = Math.max(0, Math.round(unit.attackRange + rangeBonus));
  if (unit.gatherRate > 0) {
    unit.gatherRate = Number((unit.gatherRate * gatherMultiplier).toFixed(2));
  }
}

export function generalTeamTuning(generalId) {
  const general = byGeneralId(generalId);
  const team = general?.team || DEFAULT_TEAM_TUNING;
  return {
    loanMultiplier: normalizeMultiplier(team.loanMultiplier, 1.0),
    loanCooldownMultiplier: normalizeMultiplier(team.loanCooldownMultiplier, 1.0),
    synergyGainMultiplier: normalizeMultiplier(team.synergyGainMultiplier, 1.0),
    synergyDurationBonusSec: Math.max(-4, Math.min(6, Math.round(Number(team.synergyDurationBonusSec || 0)))),
    bountyBonusFlat: Math.max(0, Math.min(16, Math.round(Number(team.bountyBonusFlat || 0)))),
    spikeBuildMultiplier: normalizeMultiplier(team.spikeBuildMultiplier, 1.0),
  };
}

export function generalProfile(generalId) {
  const general = byGeneralId(generalId);
  if (!general) return null;
  return {
    id: general.id,
    factionId: general.factionId,
    name: general.name,
    specialization: general.specialization,
    summary: general.summary,
  };
}

export function generalAbilityKit(generalId) {
  const kit = GENERAL_ABILITY_KITS[generalId];
  if (!kit) return null;
  return {
    energyRegenPerSec: kit.energyRegenPerSec,
    passive: { ...kit.passive, counterplayTags: [...kit.passive.counterplayTags], effectProfile: { ...kit.passive.effectProfile } },
    activeA: { ...kit.activeA, counterplayTags: [...kit.activeA.counterplayTags], effectProfile: { ...kit.activeA.effectProfile } },
    activeB: { ...kit.activeB, counterplayTags: [...kit.activeB.counterplayTags], effectProfile: { ...kit.activeB.effectProfile } },
  };
}
