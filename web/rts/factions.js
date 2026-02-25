import { unitLabelById } from "./general-units.js";

const DEFAULT_LOADOUT = Object.freeze({
  teamA: "iron_republic",
  teamB: "dust_raiders",
});

export const FACTIONS = Object.freeze({
  iron_republic: {
    id: "iron_republic",
    label: "Iron Republic",
    description: "Durable frontline doctrine with strong armor anchors.",
    production: {
      worker: { costMultiplier: 1.0, buildTimeMultiplier: 1.0 },
      rifle: { costMultiplier: 1.0, buildTimeMultiplier: 1.0 },
      tank: { costMultiplier: 1.08, buildTimeMultiplier: 1.1 },
      hq: { costMultiplier: 1.0, buildTimeMultiplier: 1.0 },
    },
    unitNames: {
      worker: "Supply Operator",
      rifle: "Vanguard Squad",
      tank: "Siege Crawler",
      hq: "Command Citadel",
    },
    modifiers: {
      worker: { hpMultiplier: 1.0, speedMultiplier: 1.0, gatherMultiplier: 1.0 },
      rifle: { hpMultiplier: 1.05, speedMultiplier: 0.98, damageMultiplier: 1.0, rangeBonus: 0 },
      tank: { hpMultiplier: 1.1, speedMultiplier: 0.95, damageMultiplier: 1.05, rangeBonus: 0 },
      hq: { hpMultiplier: 1.08 },
    },
  },
  dust_raiders: {
    id: "dust_raiders",
    label: "Dust Raiders",
    description: "Fast pressure and map-harass style with lighter armor.",
    production: {
      worker: { costMultiplier: 0.96, buildTimeMultiplier: 0.94 },
      rifle: { costMultiplier: 0.96, buildTimeMultiplier: 0.92 },
      tank: { costMultiplier: 0.94, buildTimeMultiplier: 0.9 },
      hq: { costMultiplier: 1.0, buildTimeMultiplier: 1.0 },
    },
    unitNames: {
      worker: "Salvage Runner",
      rifle: "Sand Viper Cell",
      tank: "Marauder Tank",
      hq: "Nomad Command Post",
    },
    modifiers: {
      worker: { hpMultiplier: 0.94, speedMultiplier: 1.08, gatherMultiplier: 1.05 },
      rifle: { hpMultiplier: 0.94, speedMultiplier: 1.1, damageMultiplier: 0.96, rangeBonus: 0 },
      tank: { hpMultiplier: 0.9, speedMultiplier: 1.08, damageMultiplier: 0.92, rangeBonus: -6 },
      hq: { hpMultiplier: 0.95 },
    },
  },
  midnight_foundry: {
    id: "midnight_foundry",
    label: "Midnight Foundry",
    description: "Heavy burn-through firepower with slower field control.",
    production: {
      worker: { costMultiplier: 1.0, buildTimeMultiplier: 1.02 },
      rifle: { costMultiplier: 1.02, buildTimeMultiplier: 1.04 },
      tank: { costMultiplier: 1.1, buildTimeMultiplier: 1.12 },
      hq: { costMultiplier: 1.0, buildTimeMultiplier: 1.0 },
    },
    unitNames: {
      worker: "Forge Technician",
      rifle: "Foundry Guard",
      tank: "Anvil Destroyer",
      hq: "Foundry Nexus",
    },
    modifiers: {
      worker: { hpMultiplier: 1.0, speedMultiplier: 0.97, gatherMultiplier: 0.95 },
      rifle: { hpMultiplier: 1.02, speedMultiplier: 0.95, damageMultiplier: 1.08, rangeBonus: 4 },
      tank: { hpMultiplier: 1.06, speedMultiplier: 0.9, damageMultiplier: 1.15, rangeBonus: 8 },
      hq: { hpMultiplier: 1.02 },
    },
  },
  glacial_front: {
    id: "glacial_front",
    label: "Glacial Front",
    description: "Range-control military doctrine with disciplined pacing.",
    production: {
      worker: { costMultiplier: 1.0, buildTimeMultiplier: 1.0 },
      rifle: { costMultiplier: 1.0, buildTimeMultiplier: 1.02 },
      tank: { costMultiplier: 1.03, buildTimeMultiplier: 1.04 },
      hq: { costMultiplier: 1.0, buildTimeMultiplier: 1.0 },
    },
    unitNames: {
      worker: "Logistics Engineer",
      rifle: "Polar Marksman",
      tank: "Frost Hammer",
      hq: "Aegis Directorate",
    },
    modifiers: {
      worker: { hpMultiplier: 1.0, speedMultiplier: 0.98, gatherMultiplier: 1.0 },
      rifle: { hpMultiplier: 1.0, speedMultiplier: 0.98, damageMultiplier: 0.95, rangeBonus: 16 },
      tank: { hpMultiplier: 1.02, speedMultiplier: 0.94, damageMultiplier: 0.98, rangeBonus: 18 },
      hq: { hpMultiplier: 1.05 },
    },
  },
});

const ALL_IDS = Object.keys(FACTIONS);

function normalizeFactionId(factionId) {
  if (factionId && FACTIONS[factionId]) {
    return factionId;
  }
  return DEFAULT_LOADOUT.teamA;
}

function normalizeMultiplier(value, fallback = 1.0) {
  const n = Number(value);
  if (!Number.isFinite(n)) return fallback;
  return Math.max(0.5, Math.min(1.5, n));
}

function normalizeBonus(value, fallback = 0) {
  const n = Number(value);
  if (!Number.isFinite(n)) return fallback;
  return Math.max(-40, Math.min(80, n));
}

export function listFactions() {
  return ALL_IDS.map((id) => ({
    id,
    label: FACTIONS[id].label,
    description: FACTIONS[id].description,
  }));
}

export function factionLabel(factionId) {
  return FACTIONS[normalizeFactionId(factionId)].label;
}

export function normalizeFactionLoadout(loadout = {}) {
  return {
    teamA: normalizeFactionId(loadout.teamA || DEFAULT_LOADOUT.teamA),
    teamB: normalizeFactionId(loadout.teamB || DEFAULT_LOADOUT.teamB),
  };
}

export function productionTuning(factionId, unitId) {
  const faction = FACTIONS[normalizeFactionId(factionId)];
  const tuning = faction.production[unitId] || { costMultiplier: 1.0, buildTimeMultiplier: 1.0 };
  return {
    costMultiplier: normalizeMultiplier(tuning.costMultiplier, 1.0),
    buildTimeMultiplier: normalizeMultiplier(tuning.buildTimeMultiplier, 1.0),
  };
}

export function factionUnitName(factionId, unitId) {
  const faction = FACTIONS[normalizeFactionId(factionId)];
  return faction.unitNames[unitId] || unitLabelById(unitId);
}

export function applyFactionModifiers(unit, factionId) {
  const faction = FACTIONS[normalizeFactionId(factionId)];
  const mod = faction.modifiers[unit.unitId] || {};

  const hpMultiplier = normalizeMultiplier(mod.hpMultiplier, 1.0);
  const speedMultiplier = normalizeMultiplier(mod.speedMultiplier, 1.0);
  const damageMultiplier = normalizeMultiplier(mod.damageMultiplier, 1.0);
  const gatherMultiplier = normalizeMultiplier(mod.gatherMultiplier, 1.0);
  const rangeBonus = normalizeBonus(mod.rangeBonus, 0);

  unit.factionId = faction.id;
  unit.displayName = factionUnitName(faction.id, unit.unitId);
  unit.maxHp = Math.max(1, Math.round(unit.maxHp * hpMultiplier));
  unit.hp = unit.maxHp;
  unit.moveSpeed = Math.max(0, Number((unit.moveSpeed * speedMultiplier).toFixed(2)));
  unit.attackDamage = Math.max(0, Math.round(unit.attackDamage * damageMultiplier));
  unit.attackRange = Math.max(0, Math.round(unit.attackRange + rangeBonus));
  if (unit.gatherRate > 0) {
    unit.gatherRate = Number((unit.gatherRate * gatherMultiplier).toFixed(2));
  }
}
