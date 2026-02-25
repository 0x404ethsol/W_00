import { addResources } from "./economy.js";
import { findById, isStructure } from "./units.js";
import { generalAbilityKit } from "./generals.js";

const TEAM_A = "teamA";
const TEAM_B = "teamB";
const TEAM_IDS = [TEAM_A, TEAM_B];

const DEFAULT_ACTIVE = Object.freeze({
  abilityId: "active_unknown",
  slot: "activeA",
  label: "Unknown Active",
  energyCost: 35,
  cooldownSec: 38,
  targetMode: "point",
  counterplayTags: ["scouting"],
  effectProfile: { type: "team_aura", radius: 120, durationSec: 6, speedMul: 1.04, damageMul: 1.08 },
});

function toFinite(value, fallback = 0) {
  const n = Number(value);
  return Number.isFinite(n) ? n : fallback;
}

function clamp(value, min, max) {
  return Math.max(min, Math.min(max, value));
}

function buildFallbackKit(generalId = "unknown") {
  return {
    energyRegenPerSec: 10,
    passive: {
      abilityId: `${generalId}_passive`,
      slot: "passive",
      label: "Passive",
      energyCost: 0,
      cooldownSec: 0,
      targetMode: "none",
      counterplayTags: ["scouting"],
      effectProfile: { type: "passive", modifier: "none" },
    },
    activeA: { ...DEFAULT_ACTIVE, abilityId: `${generalId}_active_a`, slot: "activeA" },
    activeB: {
      ...DEFAULT_ACTIVE,
      abilityId: `${generalId}_active_b`,
      slot: "activeB",
      cooldownSec: 62,
      energyCost: 55,
      targetMode: "area",
      effectProfile: { type: "area_strike", radius: 110, telegraphSec: 1.2, damage: 110 },
    },
  };
}

function cloneKit(kit) {
  return {
    energyRegenPerSec: toFinite(kit.energyRegenPerSec, 10),
    passive: {
      ...kit.passive,
      counterplayTags: [...(kit.passive.counterplayTags || [])],
      effectProfile: { ...(kit.passive.effectProfile || {}) },
    },
    activeA: {
      ...kit.activeA,
      counterplayTags: [...(kit.activeA.counterplayTags || [])],
      effectProfile: { ...(kit.activeA.effectProfile || {}) },
    },
    activeB: {
      ...kit.activeB,
      counterplayTags: [...(kit.activeB.counterplayTags || [])],
      effectProfile: { ...(kit.activeB.effectProfile || {}) },
    },
  };
}

function buildTeamState(generalId) {
  const source = generalAbilityKit(generalId) || buildFallbackKit(generalId);
  const kit = cloneKit(source);
  return {
    generalId,
    energy: 100,
    maxEnergy: 100,
    regenPerSec: clamp(toFinite(kit.energyRegenPerSec, 10), 6, 15),
    cooldowns: {
      activeA: 0,
      activeB: 0,
    },
    kit,
    lastCastAt: -999,
  };
}

function teamState(abilities, teamId) {
  return abilities?.teams?.[teamId] || null;
}

function clampTargetToMap(state, targetPos) {
  const x = clamp(toFinite(targetPos?.x, state.map.width / 2), 0, state.map.width);
  const y = clamp(toFinite(targetPos?.y, state.map.height / 2), 0, state.map.height);
  return { x, y };
}

function abilityForSlot(teamAbilities, slot) {
  if (!teamAbilities) return null;
  if (slot !== "activeA" && slot !== "activeB") return null;
  return teamAbilities.kit[slot] || null;
}

function bountyForKill(victim) {
  if (victim.unitId === "worker") return 20;
  if (victim.unitId === "rifle") return 30;
  if (victim.unitId === "tank") return 55;
  if (victim.unitId === "hq") return 200;
  return 18;
}

function trackAbilityKill(state, casterTeamId, victim, source) {
  addResources(state.economy, casterTeamId, bountyForKill(victim) + (state.economy.teams[casterTeamId].bountyBonus || 0));
  state.killLog.push({
    tick: state.tick,
    killerId: source,
    victimId: victim.id,
    team: casterTeamId,
    victimType: victim.unitId,
  });

  if (isStructure(victim) && victim.teamId === TEAM_A) {
    state.winner = TEAM_B;
  }
  if (isStructure(victim) && victim.teamId === TEAM_B) {
    state.winner = TEAM_A;
  }
}

function applyStrikeDamage(state, strike) {
  const enemyTeam = strike.teamId === TEAM_A ? TEAM_B : TEAM_A;
  let hits = 0;
  let kills = 0;
  const radiusSq = strike.radius * strike.radius;

  for (const unit of state.units) {
    if (unit.hp <= 0 || unit.teamId !== enemyTeam) continue;
    const dx = unit.x - strike.x;
    const dy = unit.y - strike.y;
    if (dx * dx + dy * dy > radiusSq) continue;

    const bonusVsStructure = unit.unitId === "hq" ? 0.76 : 1.0;
    const dealt = Math.max(1, Math.round(strike.damage * bonusVsStructure));
    unit.hp -= dealt;
    hits += 1;

    if (unit.hp <= 0) {
      unit.hp = 0;
      kills += 1;
      trackAbilityKill(state, strike.teamId, unit, `power_${strike.teamId}_${strike.abilityId}`);
    }
  }

  return { hits, kills };
}

function applyAuraEffect(unit, effect) {
  const speedMul = clamp(toFinite(effect.speedMul, 1), 0.72, 1.45);
  const damageMul = clamp(toFinite(effect.damageMul, 1), 0.72, 1.5);
  const rangeBonus = clamp(Math.round(toFinite(effect.rangeBonus, 0)), -40, 40);

  unit.abilitySpeedBonus *= speedMul;
  unit.abilityDamageBonus *= damageMul;
  unit.abilityRangeBonus += rangeBonus;
}

function applyJamEffect(unit, effect) {
  const enemyDamageMul = clamp(toFinite(effect.enemyDamageMul, 0.86), 0.6, 1.0);
  const enemyRangeBonus = clamp(Math.round(toFinite(effect.enemyRangeBonus, -12)), -50, 0);

  unit.abilityDamageBonus *= enemyDamageMul;
  unit.abilityRangeBonus += enemyRangeBonus;
}

function applyRepairEffect(unit, effect, dt) {
  applyAuraEffect(unit, effect);
  const healPerSec = clamp(toFinite(effect.healPerSec, 0), 0, 40);
  if (healPerSec > 0) {
    unit.hp = Math.min(unit.maxHp, unit.hp + healPerSec * dt);
  }
}

export function initializeAbilitySystem(generalLoadout) {
  return {
    teams: {
      teamA: buildTeamState(generalLoadout.teamA),
      teamB: buildTeamState(generalLoadout.teamB),
    },
    activeEffects: [],
    pendingStrikes: [],
    castCounter: 0,
  };
}

export function abilityDisabledReason(reason) {
  switch (reason) {
    case "cooldown":
      return "Cooling down";
    case "insufficient_energy":
      return "Insufficient energy";
    case "target_pos_required":
      return "Target position required";
    case "target_unit_required":
      return "Target unit required";
    case "invalid_slot":
      return "Invalid ability slot";
    case "unknown_team":
      return "Unknown team";
    default:
      return "Unavailable";
  }
}

export function canCastAbility(state, teamId, slot, targetPos = null, targetUnitId = null, opts = {}) {
  const teamAbilities = teamState(state.abilities, teamId);
  if (!teamAbilities) {
    return { ok: false, reason: "unknown_team" };
  }

  const ability = abilityForSlot(teamAbilities, slot);
  if (!ability) {
    return { ok: false, reason: "invalid_slot" };
  }

  const cooldown = toFinite(teamAbilities.cooldowns[slot], 0);
  if (cooldown > 0.001) {
    return { ok: false, reason: "cooldown", cooldownRemaining: cooldown, ability };
  }

  if (teamAbilities.energy + 0.0001 < toFinite(ability.energyCost, 0)) {
    return {
      ok: false,
      reason: "insufficient_energy",
      needed: toFinite(ability.energyCost, 0),
      available: teamAbilities.energy,
      ability,
    };
  }

  const ignoreTarget = Boolean(opts.ignoreTargetCheck);
  if (!ignoreTarget && (ability.targetMode === "point" || ability.targetMode === "area") && (!targetPos || !Number.isFinite(Number(targetPos.x)) || !Number.isFinite(Number(targetPos.y)))) {
    return { ok: false, reason: "target_pos_required", ability };
  }

  if (!ignoreTarget && ability.targetMode === "unit" && !targetUnitId) {
    return { ok: false, reason: "target_unit_required", ability };
  }

  return {
    ok: true,
    ability,
    energyAfterCast: Math.max(0, teamAbilities.energy - toFinite(ability.energyCost, 0)),
  };
}

export function abilityHudState(state, teamId) {
  const teamAbilities = teamState(state.abilities, teamId);
  if (!teamAbilities) {
    return null;
  }

  const out = {
    energy: teamAbilities.energy,
    maxEnergy: teamAbilities.maxEnergy,
    generalId: teamAbilities.generalId,
    passive: teamAbilities.kit.passive,
    activeA: null,
    activeB: null,
  };

  for (const slot of ["activeA", "activeB"]) {
    const ability = teamAbilities.kit[slot];
    const check = canCastAbility(state, teamId, slot, null, null, { ignoreTargetCheck: true });
    out[slot] = {
      ...ability,
      cooldownRemaining: Math.max(0, teamAbilities.cooldowns[slot]),
      ready: check.ok,
      disabledReason: check.ok ? null : check.reason,
    };
  }

  return out;
}

export function castAbility(state, teamId, slot, targetPos = null, targetUnitId = null) {
  const check = canCastAbility(state, teamId, slot, targetPos, targetUnitId);
  if (!check.ok) {
    return check;
  }

  const teamAbilities = teamState(state.abilities, teamId);
  const ability = check.ability;
  teamAbilities.energy = Math.max(0, teamAbilities.energy - toFinite(ability.energyCost, 0));
  teamAbilities.cooldowns[slot] = toFinite(ability.cooldownSec, 0);
  teamAbilities.lastCastAt = state.time;

  const effect = { ...ability.effectProfile };
  const clampedTarget = clampTargetToMap(state, targetPos || { x: state.map.width / 2, y: state.map.height / 2 });
  const castId = `cast_${state.tick}_${state.abilities.castCounter++}`;

  if (effect.type === "area_strike") {
    const telegraphSec = clamp(toFinite(effect.telegraphSec, 1.2), 1.0, 2.6);
    state.abilities.pendingStrikes.push({
      id: castId,
      teamId,
      slot,
      abilityId: ability.abilityId,
      x: clampedTarget.x,
      y: clampedTarget.y,
      radius: clamp(toFinite(effect.radius, 100), 40, 220),
      damage: clamp(Math.round(toFinite(effect.damage, 110)), 25, 240),
      resolveAt: state.time + telegraphSec,
      telegraphSec,
    });
  } else {
    state.abilities.activeEffects.push({
      id: castId,
      teamId,
      slot,
      abilityId: ability.abilityId,
      type: effect.type,
      x: clampedTarget.x,
      y: clampedTarget.y,
      radius: clamp(toFinite(effect.radius, 120), 40, 240),
      speedMul: toFinite(effect.speedMul, 1),
      damageMul: toFinite(effect.damageMul, 1),
      rangeBonus: Math.round(toFinite(effect.rangeBonus, 0)),
      enemyDamageMul: toFinite(effect.enemyDamageMul, 1),
      enemyRangeBonus: Math.round(toFinite(effect.enemyRangeBonus, 0)),
      healPerSec: toFinite(effect.healPerSec, 0),
      endsAt: state.time + clamp(toFinite(effect.durationSec, 7), 2, 18),
    });
  }

  return {
    ok: true,
    slot,
    abilityId: ability.abilityId,
    targetPos: clampedTarget,
    targetUnitId: targetUnitId || null,
    cooldownSec: toFinite(ability.cooldownSec, 0),
    energyLeft: teamAbilities.energy,
  };
}

export function updateAbilitySystem(state, dt) {
  if (!state.abilities) {
    return { strikeEvents: [] };
  }

  for (const teamId of TEAM_IDS) {
    const teamAbilities = state.abilities.teams[teamId];
    teamAbilities.energy = clamp(teamAbilities.energy + teamAbilities.regenPerSec * dt, 0, teamAbilities.maxEnergy);
    teamAbilities.cooldowns.activeA = Math.max(0, teamAbilities.cooldowns.activeA - dt);
    teamAbilities.cooldowns.activeB = Math.max(0, teamAbilities.cooldowns.activeB - dt);
  }

  const strikeEvents = [];
  for (const strike of state.abilities.pendingStrikes) {
    if (state.time < strike.resolveAt) {
      continue;
    }
    const result = applyStrikeDamage(state, strike);
    strikeEvents.push({
      teamId: strike.teamId,
      abilityId: strike.abilityId,
      x: strike.x,
      y: strike.y,
      radius: strike.radius,
      hits: result.hits,
      kills: result.kills,
    });
    strike._resolved = true;
  }
  state.abilities.pendingStrikes = state.abilities.pendingStrikes.filter((item) => !item._resolved);

  for (const unit of state.units) {
    unit.abilitySpeedBonus = 1;
    unit.abilityDamageBonus = 1;
    unit.abilityRangeBonus = 0;
  }

  state.abilities.activeEffects = state.abilities.activeEffects.filter((effect) => effect.endsAt > state.time);

  for (const effect of state.abilities.activeEffects) {
    const radiusSq = effect.radius * effect.radius;
    for (const unit of state.units) {
      if (unit.hp <= 0) continue;
      const dx = unit.x - effect.x;
      const dy = unit.y - effect.y;
      if (dx * dx + dy * dy > radiusSq) continue;

      if (effect.type === "team_aura") {
        if (unit.teamId === effect.teamId) {
          applyAuraEffect(unit, effect);
        }
      } else if (effect.type === "jam_field") {
        if (unit.teamId !== effect.teamId) {
          applyJamEffect(unit, effect);
        }
      } else if (effect.type === "repair_field") {
        if (unit.teamId === effect.teamId) {
          applyRepairEffect(unit, effect, dt);
        }
      }
    }
  }

  return { strikeEvents };
}

export function movePendingStrikeForAbility(state, teamId, slot, targetPos) {
  const pending = state.abilities?.pendingStrikes || [];
  for (const strike of pending) {
    if (strike.teamId !== teamId || strike.slot !== slot) continue;
    const nextTarget = clampTargetToMap(state, targetPos);
    strike.x = nextTarget.x;
    strike.y = nextTarget.y;
    return true;
  }
  return false;
}

export function findUnitForAbility(state, unitId) {
  if (!unitId) return null;
  return findById(state.units, unitId);
}
