import { GENERAL_UNIT_ARCHETYPES } from "./general-units.js";

let NEXT_UNIT_ID = 1;

const GENERAL_UNIT_ARCHETYPES_BY_ID = GENERAL_UNIT_ARCHETYPES.reduce((acc, unit) => {
  acc[unit.id] = unit;
  return acc;
}, {});

export const UNIT_ARCHETYPES = {
  worker: {
    id: "worker",
    role: "economy",
    hp: 120,
    armorType: "light",
    moveSpeed: 72,
    attackDamage: 8,
    attackRange: 42,
    attackCooldown: 1.1,
    gatherRate: 20,
    carryCap: 80,
    cost: 60,
    buildTime: 5,
    radius: 9,
  },
  rifle: {
    id: "rifle",
    role: "anti_infantry",
    hp: 180,
    armorType: "light",
    moveSpeed: 80,
    attackDamage: 18,
    attackRange: 125,
    attackCooldown: 1.0,
    cost: 90,
    buildTime: 7,
    radius: 10,
  },
  tank: {
    id: "tank",
    role: "anti_armor",
    hp: 420,
    armorType: "heavy",
    moveSpeed: 52,
    attackDamage: 52,
    attackRange: 155,
    attackCooldown: 1.5,
    cost: 180,
    buildTime: 11,
    radius: 13,
  },
  hq: {
    id: "hq",
    role: "structure",
    hp: 2500,
    armorType: "structure",
    moveSpeed: 0,
    attackDamage: 0,
    attackRange: 0,
    attackCooldown: 0,
    cost: 0,
    buildTime: 0,
    radius: 22,
  },
  ...GENERAL_UNIT_ARCHETYPES_BY_ID,
};

const TEAM_PALETTE = {
  teamA: ["#5fc7ff", "#77f5b5", "#b4a7ff"],
  teamB: ["#ff6f6f", "#ffa45b", "#f5cf63"],
};

export function slotColor(teamId, slotIndex) {
  const palette = TEAM_PALETTE[teamId] || ["#cccccc"];
  return palette[slotIndex % palette.length];
}

export function createUnit({
  archetype,
  teamId,
  slotIndex,
  x,
  y,
  ownerRole = "flex",
  isPlayerControlled = false,
  skinThemeId = null,
  skinId = null,
}) {
  const def = UNIT_ARCHETYPES[archetype];
  if (!def) {
    throw new Error(`unknown archetype: ${archetype}`);
  }

  return {
    id: `u_${NEXT_UNIT_ID++}`,
    unitId: def.id,
    role: def.role,
    ownerRole,
    teamId,
    slotIndex,
    isPlayerControlled,
    x,
    y,
    targetX: x,
    targetY: y,
    moveSpeed: def.moveSpeed,
    hp: def.hp,
    maxHp: def.hp,
    armorType: def.armorType,
    attackDamage: def.attackDamage,
    attackRange: def.attackRange,
    attackCooldown: def.attackCooldown,
    attackTimer: 0,
    gatherRate: def.gatherRate || 0,
    carryCap: def.carryCap || 0,
    carrying: 0,
    gatherTargetId: null,
    returnTargetId: null,
    manualTargetId: null,
    state: archetype === "worker" ? "idle" : "combat_idle",
    selected: false,
    radius: def.radius,
    buildCost: def.cost,
    buildTime: def.buildTime,
    damageBonus: 1.0,
    speedBonus: 1.0,
    abilityDamageBonus: 1.0,
    abilitySpeedBonus: 1.0,
    abilityRangeBonus: 0,
    skinThemeId,
    skinId,
  };
}

export function isCombatUnit(unit) {
  return unit.unitId !== "worker" && unit.unitId !== "hq";
}

export function isStructure(unit) {
  return unit.unitId === "hq";
}

export function distance(a, b) {
  return Math.hypot(a.x - b.x, a.y - b.y);
}

export function distanceSq(a, b) {
  const dx = a.x - b.x;
  const dy = a.y - b.y;
  return dx * dx + dy * dy;
}

export function getArmorMultiplier(attackerId, targetArmorType) {
  if (attackerId === "rifle") {
    if (targetArmorType === "light") return 1.0;
    if (targetArmorType === "heavy") return 0.55;
    if (targetArmorType === "structure") return 0.35;
  }
  if (attackerId === "tank") {
    if (targetArmorType === "light") return 1.35;
    if (targetArmorType === "heavy") return 1.0;
    if (targetArmorType === "structure") return 0.85;
  }
  return 1.0;
}

export function findById(units, id) {
  return units.find((u) => u.id === id) || null;
}

export function clearSelection(units) {
  for (const u of units) {
    u.selected = false;
  }
}

export function selectUnitsInRect(units, rect) {
  const selected = [];
  for (const u of units) {
    if (u.teamId !== "teamA" || !u.isPlayerControlled) {
      continue;
    }
    if (u.unitId === "hq") {
      continue;
    }
    if (u.x >= rect.x1 && u.x <= rect.x2 && u.y >= rect.y1 && u.y <= rect.y2) {
      u.selected = true;
      selected.push(u);
    }
  }
  return selected;
}

export function selectedUnits(units) {
  return units.filter((u) => u.selected);
}
