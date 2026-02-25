import {
  clampToMap,
  createMap,
  findNearestObjective,
  findNearestResourceNode,
  isBlocked,
  playersPerTeamForMode,
} from "./map-runtime.js";
import {
  addResources,
  canAfford,
  computeUnderdogBounty,
  createEconomy,
  requestEmergencyLoan,
  spendResources,
  teamState,
  updateEconomyTick,
} from "./economy.js";
import { objectiveVictory, updateObjectives, initializeObjectives } from "./objectives.js";
import { updateCombat } from "./combat.js";
import {
  UNIT_ARCHETYPES,
  clearSelection,
  createUnit,
  findById,
  isCombatUnit,
  selectedUnits,
  selectUnitsInRect,
} from "./units.js";
import {
  applyFactionModifiers,
  factionLabel,
  factionUnitName,
  normalizeFactionLoadout,
  productionTuning,
} from "./factions.js";
import {
  applyGeneralModifiers,
  generalLabel,
  generalProfile,
  generalTeamTuning,
  normalizeGeneralLoadout,
  productionTuningForGeneral,
} from "./generals.js";
import { generalUnitRoster } from "./general-units.js";
import {
  abilityDisabledReason,
  abilityHudState,
  canCastAbility,
  castAbility,
  initializeAbilitySystem,
  updateAbilitySystem,
} from "./abilities.js";
import { normalizeSkinThemes, skinThemeLabel } from "./skins.js";

const TEAM_A = "teamA";
const TEAM_B = "teamB";
const STATE_HASH_INTERVAL_TICKS = 30;
const OBJECTIVE_SCORE_TARGET = 180;
const SPIKE_WINDOWS_SEC = [240, 480, 720, 960];
const SPIKE_DURATION_SEC = 50;
const ROLE_ROTATION = ["macro_anchor", "harass", "air_control", "support", "flex"];

function seededRng(seed) {
  let state = 0x811c9dc5;
  const input = String(seed || "frontline");

  for (let i = 0; i < input.length; i += 1) {
    state ^= input.charCodeAt(i);
    state = Math.imul(state, 0x01000193) >>> 0;
  }

  if (state === 0) {
    state = 0x9e3779b9;
  }

  return () => {
    state ^= state << 13;
    state ^= state >>> 17;
    state ^= state << 5;
    return (state >>> 0) / 4294967296;
  };
}

function stableSerialize(value) {
  if (Array.isArray(value)) {
    return `[${value.map((item) => stableSerialize(item)).join(",")}]`;
  }
  if (value && typeof value === "object") {
    const keys = Object.keys(value).sort();
    const pairs = keys.map((key) => `${JSON.stringify(key)}:${stableSerialize(value[key])}`);
    return `{${pairs.join(",")}}`;
  }
  if (typeof value === "number") {
    return Number.isFinite(value) ? String(Math.round(value * 1000) / 1000) : "0";
  }
  return JSON.stringify(value);
}

function hashString(text) {
  let hash = 2166136261;
  for (let i = 0; i < text.length; i += 1) {
    hash ^= text.charCodeAt(i);
    hash +=
      (hash << 1) +
      (hash << 4) +
      (hash << 7) +
      (hash << 8) +
      (hash << 24);
  }
  return (hash >>> 0).toString(16).padStart(8, "0");
}

function roleArray(slots, preferred) {
  const out = [];
  for (let i = 0; i < slots; i += 1) {
    if (i === 0) {
      out.push(preferred || ROLE_ROTATION[i]);
    } else {
      out.push(ROLE_ROTATION[(i + 1) % ROLE_ROTATION.length]);
    }
  }
  return out;
}

export function buildRoleConfig(mode, teamAPrimary = "macro_anchor", teamBPrimary = "harass") {
  const slots = playersPerTeamForMode(mode);
  return {
    teamA: roleArray(slots, teamAPrimary),
    teamB: roleArray(slots, teamBPrimary),
  };
}

function nowSpikeWindow(seconds) {
  for (const windowStart of SPIKE_WINDOWS_SEC) {
    if (seconds >= windowStart && seconds < windowStart + SPIKE_DURATION_SEC) {
      return `${Math.floor(windowStart / 60)}:00 power spike`;
    }
  }
  return "Inactive";
}

function notify(state, text, kind = "info") {
  state.notifications.push({ tick: state.tick, text, kind });
  if (state.notifications.length > 16) {
    state.notifications.shift();
  }
}

function nearestAliveHq(state, teamId, x, y, preferredSlot = null) {
  let best = null;
  let bestScore = Number.POSITIVE_INFINITY;

  for (const unit of state.units) {
    if (unit.hp <= 0 || unit.teamId !== teamId || unit.unitId !== "hq") continue;
    const dx = unit.x - x;
    const dy = unit.y - y;
    const d2 = dx * dx + dy * dy;
    const slotPenalty =
      preferredSlot !== null && unit.slotIndex !== preferredSlot
        ? state.map.height * state.map.height
        : 0;
    const score = d2 + slotPenalty;
    if (score < bestScore) {
      bestScore = score;
      best = unit;
    }
  }

  return best;
}

function nearestEnemy(state, teamId, x, y) {
  let best = null;
  let bestDistSq = Number.POSITIVE_INFINITY;

  for (const unit of state.units) {
    if (unit.hp <= 0 || unit.teamId === teamId) continue;
    const dx = unit.x - x;
    const dy = unit.y - y;
    const d2 = dx * dx + dy * dy;
    if (d2 < bestDistSq) {
      bestDistSq = d2;
      best = unit;
    }
  }

  return best;
}

function pickUnitAt(state, x, y, predicate) {
  let winner = null;
  let bestDistSq = Number.POSITIVE_INFINITY;

  for (const unit of state.units) {
    if (unit.hp <= 0 || !predicate(unit)) continue;
    const radius = unit.radius + 8;
    const dx = unit.x - x;
    const dy = unit.y - y;
    const d2 = dx * dx + dy * dy;
    if (d2 <= radius * radius && d2 < bestDistSq) {
      bestDistSq = d2;
      winner = unit;
    }
  }

  return winner;
}

function pickResourceAt(map, x, y) {
  for (const node of map.resourceNodes) {
    if (node.amount <= 0) continue;
    const dx = node.x - x;
    const dy = node.y - y;
    const r = node.radius + 10;
    if (dx * dx + dy * dy <= r * r) {
      return node;
    }
  }
  return null;
}

function spawnPointNear(map, rng, originX, originY, clearance = 18) {
  for (let attempt = 0; attempt < 24; attempt += 1) {
    const angle = rng() * Math.PI * 2;
    const radius = 28 + rng() * 16;
    const x = originX + Math.cos(angle) * radius;
    const y = originY + Math.sin(angle) * radius;
    const clamped = clampToMap(map, x, y);
    if (!isBlocked(map, clamped.x, clamped.y, clearance)) {
      return clamped;
    }
  }

  return clampToMap(map, originX, originY);
}

function trackCommand(state, commandType, selectedIds, targetPos = null, targetUnitId = null, extra = {}) {
  state.commandStream.push({
    tick: state.tick,
    playerId: "local_player",
    selectedIds: [...selectedIds],
    commandType,
    targetPos,
    targetUnitId,
    queue: Boolean(extra.queue),
    ...extra,
  });
}

function defaultControlGroups() {
  const groups = {};
  for (let slot = 0; slot <= 9; slot += 1) {
    groups[slot] = [];
  }
  return groups;
}

function applySkinMetadata(state, unit) {
  const themeId = state.skinThemes[unit.teamId] || state.skinThemes.teamA;
  unit.skinThemeId = themeId;
  unit.skinId = `${themeId}:${unit.unitId}:slot${unit.slotIndex + 1}`;
}

function applyFactionMetadata(state, unit) {
  const factionId = state.factionLoadout[unit.teamId] || state.factionLoadout.teamA;
  applyFactionModifiers(unit, factionId);
}

function applyGeneralMetadata(state, unit) {
  const generalId = state.generalLoadout[unit.teamId] || state.generalLoadout.teamA;
  applyGeneralModifiers(unit, generalId);
}

function productionForTeam(state, teamId, archetype) {
  const unitDef = UNIT_ARCHETYPES[archetype];
  if (!unitDef) {
    return { cost: 0, buildTime: 0 };
  }

  const factionId = state.factionLoadout[teamId] || state.factionLoadout.teamA;
  const generalId = state.generalLoadout[teamId] || state.generalLoadout.teamA;
  const factionTuning = productionTuning(factionId, archetype);
  const generalTuning = productionTuningForGeneral(generalId, archetype);
  const costMultiplier = factionTuning.costMultiplier * generalTuning.costMultiplier;
  const buildTimeMultiplier = factionTuning.buildTimeMultiplier * generalTuning.buildTimeMultiplier;
  return {
    cost: Math.max(0, Math.round(unitDef.cost * costMultiplier)),
    buildTime: Math.max(0.2, Number((unitDef.buildTime * buildTimeMultiplier).toFixed(2))),
  };
}

function initializeTeams(state) {
  const { map, mode } = state;
  const slots = playersPerTeamForMode(mode);

  function spawnTeam(teamId, slotsData, isPlayerControlled) {
    for (let i = 0; i < slots; i += 1) {
      const slotSpawn = slotsData[i];
      const hqOffset = teamId === TEAM_A ? 34 : -34;
      const hq = createUnit({
        archetype: "hq",
        teamId,
        slotIndex: i,
        x: slotSpawn.x + hqOffset,
        y: slotSpawn.y,
        ownerRole: state.economy.teams[teamId].roleBySlot[i],
        isPlayerControlled,
      });
      applySkinMetadata(state, hq);
      applyFactionMetadata(state, hq);
      applyGeneralMetadata(state, hq);
      state.units.push(hq);
      state.productionByHq[hq.id] = [];
      state.hqByTeamSlot[teamId][i] = hq.id;

      const workerCount = mode === "1v1" ? 3 : 2;
      for (let w = 0; w < workerCount; w += 1) {
        const p = spawnPointNear(map, state.rng, hq.x, hq.y, 12);
        const worker = createUnit({
          archetype: "worker",
          teamId,
          slotIndex: i,
          x: p.x,
          y: p.y,
          ownerRole: state.economy.teams[teamId].roleBySlot[i],
          isPlayerControlled,
        });
        applySkinMetadata(state, worker);
        applyFactionMetadata(state, worker);
        applyGeneralMetadata(state, worker);
        const nearestNode = findNearestResourceNode(map, worker.x, worker.y);
        if (nearestNode) {
          worker.gatherTargetId = nearestNode.id;
          worker.state = "moving_to_resource";
        }
        worker.returnTargetId = hq.id;
        state.units.push(worker);
      }

      const escortSpawn = spawnPointNear(map, state.rng, hq.x, hq.y, 12);
      const rifle = createUnit({
        archetype: "rifle",
        teamId,
        slotIndex: i,
        x: escortSpawn.x,
        y: escortSpawn.y,
        ownerRole: state.economy.teams[teamId].roleBySlot[i],
        isPlayerControlled,
      });
      applySkinMetadata(state, rifle);
      applyFactionMetadata(state, rifle);
      applyGeneralMetadata(state, rifle);
      state.units.push(rifle);
    }
  }

  spawnTeam(TEAM_A, map.spawnSlots.teamA, true);
  spawnTeam(TEAM_B, map.spawnSlots.teamB, false);
}

function updateWorkerState(state, worker, dt) {
  const { map, economy } = state;
  const gatherNode = worker.gatherTargetId ? map.resourceNodes.find((r) => r.id === worker.gatherTargetId) : null;

  if (!gatherNode || gatherNode.amount <= 0) {
    const replacement = findNearestResourceNode(map, worker.x, worker.y);
    if (replacement) {
      worker.gatherTargetId = replacement.id;
      worker.state = "moving_to_resource";
    } else {
      worker.gatherTargetId = null;
      worker.state = "idle";
    }
  }

  if (worker.state === "moving_to_resource") {
    const node = map.resourceNodes.find((r) => r.id === worker.gatherTargetId && r.amount > 0);
    if (!node) {
      worker.state = "idle";
      return;
    }
    worker.targetX = node.x;
    worker.targetY = node.y;
    const dx = worker.x - node.x;
    const dy = worker.y - node.y;
    if (dx * dx + dy * dy <= (node.radius + worker.radius + 5) * (node.radius + worker.radius + 5)) {
      worker.state = "gathering";
    }
    return;
  }

  if (worker.state === "gathering") {
    const node = map.resourceNodes.find((r) => r.id === worker.gatherTargetId && r.amount > 0);
    if (!node) {
      worker.state = "idle";
      return;
    }

    const harvested = Math.min(node.amount, worker.gatherRate * dt);
    node.amount -= harvested;
    worker.carrying = Math.min(worker.carryCap, worker.carrying + harvested);

    if (worker.carrying >= worker.carryCap - 0.5 || node.amount <= 0) {
      const hq = nearestAliveHq(state, worker.teamId, worker.x, worker.y, worker.slotIndex);
      if (hq) {
        worker.returnTargetId = hq.id;
      }
      worker.state = "returning";
    }
    return;
  }

  if (worker.state === "returning") {
    const hq = worker.returnTargetId ? findById(state.units, worker.returnTargetId) : null;
    const validHq = hq && hq.hp > 0 ? hq : nearestAliveHq(state, worker.teamId, worker.x, worker.y, worker.slotIndex);
    if (!validHq) {
      worker.state = "idle";
      return;
    }

    worker.targetX = validHq.x;
    worker.targetY = validHq.y;
    worker.returnTargetId = validHq.id;

    const dx = worker.x - validHq.x;
    const dy = worker.y - validHq.y;
    if (dx * dx + dy * dy <= (validHq.radius + 10) * (validHq.radius + 10)) {
      const payout = Math.round(worker.carrying);
      if (payout > 0) {
        addResources(economy, worker.teamId, payout);
      }
      worker.carrying = 0;

      const node = map.resourceNodes.find((r) => r.id === worker.gatherTargetId && r.amount > 0);
      if (node) {
        worker.state = "moving_to_resource";
      } else {
        const replacement = findNearestResourceNode(map, worker.x, worker.y);
        if (replacement) {
          worker.gatherTargetId = replacement.id;
          worker.state = "moving_to_resource";
        } else {
          worker.state = "idle";
        }
      }
    }
  }
}

function moveUnit(state, unit, dt) {
  if (unit.moveSpeed <= 0 || unit.hp <= 0) return;

  const dx = unit.targetX - unit.x;
  const dy = unit.targetY - unit.y;
  const distance = Math.hypot(dx, dy);
  if (distance < 1.5) return;

  const speed = unit.moveSpeed * (unit.speedBonus || 1.0) * (unit.abilitySpeedBonus || 1.0);
  const step = Math.min(distance, speed * dt);
  const nx = unit.x + (dx / distance) * step;
  const ny = unit.y + (dy / distance) * step;

  if (!isBlocked(state.map, nx, ny, unit.radius)) {
    unit.x = nx;
    unit.y = ny;
    return;
  }

  const ax = unit.x + Math.sign(dx || 1) * step;
  if (!isBlocked(state.map, ax, unit.y, unit.radius)) {
    unit.x = ax;
    return;
  }

  const ay = unit.y + Math.sign(dy || 1) * step;
  if (!isBlocked(state.map, unit.x, ay, unit.radius)) {
    unit.y = ay;
    return;
  }

  const perpX = -dy / (distance || 1);
  const perpY = dx / (distance || 1);

  const sideA = {
    x: unit.x + perpX * step,
    y: unit.y + perpY * step,
  };
  if (!isBlocked(state.map, sideA.x, sideA.y, unit.radius)) {
    unit.x = sideA.x;
    unit.y = sideA.y;
    return;
  }

  const sideB = {
    x: unit.x - perpX * step,
    y: unit.y - perpY * step,
  };
  if (!isBlocked(state.map, sideB.x, sideB.y, unit.radius)) {
    unit.x = sideB.x;
    unit.y = sideB.y;
  }
}

function updateMovement(state, dt) {
  for (const unit of state.units) {
    if (unit.hp <= 0) continue;

    if (unit.manualTargetId) {
      const target = findById(state.units, unit.manualTargetId);
      if (target && target.hp > 0) {
        unit.targetX = target.x;
        unit.targetY = target.y;
      } else {
        unit.manualTargetId = null;
      }
    }

    moveUnit(state, unit, dt);
  }
}

function updateProduction(state, dt) {
  for (const [hqId, queue] of Object.entries(state.productionByHq)) {
    if (queue.length === 0) continue;
    const hq = findById(state.units, hqId);
    if (!hq || hq.hp <= 0) continue;

    const leadOrder = queue[0];
    const teamTuning = state.generalTeamTuning[leadOrder.teamId] || state.generalTeamTuning.teamA;
    const buildMultiplier = state.spikeActive ? 1.12 * teamTuning.spikeBuildMultiplier : 1.0;
    queue[0].remaining -= dt * buildMultiplier;
    if (queue[0].remaining > 0) continue;

    const done = queue.shift();
    const spawn = spawnPointNear(state.map, state.rng, hq.x, hq.y, 10);
    const unit = createUnit({
      archetype: done.archetype,
      teamId: done.teamId,
      slotIndex: done.slotIndex,
      x: spawn.x,
      y: spawn.y,
      ownerRole: done.ownerRole,
      isPlayerControlled: done.teamId === TEAM_A,
    });
    applySkinMetadata(state, unit);
    applyFactionMetadata(state, unit);
    applyGeneralMetadata(state, unit);
    if (unit.unitId === "worker") {
      unit.returnTargetId = hqId;
      const near = findNearestResourceNode(state.map, unit.x, unit.y);
      if (near) {
        unit.gatherTargetId = near.id;
        unit.state = "moving_to_resource";
      }
    }

    state.units.push(unit);

    if (done.teamId === TEAM_A) {
      const factionId = state.factionLoadout[done.teamId] || state.factionLoadout.teamA;
      const label = factionUnitName(factionId, done.archetype);
      notify(state, `${label} ready from lane ${done.slotIndex + 1}`);
    }
  }
}

function queueProduction(state, teamId, archetype, slotIndex = 0, recordCommand = true) {
  const unitDef = UNIT_ARCHETYPES[archetype];
  if (!unitDef || archetype === "hq") {
    return { ok: false, reason: "invalid_unit" };
  }

  const production = productionForTeam(state, teamId, archetype);
  const effectiveCost = production.cost;
  const effectiveBuildTime = production.buildTime;

  if (!canAfford(state.economy, teamId, effectiveCost)) {
    return { ok: false, reason: "insufficient_resources" };
  }

  const hq = nearestAliveHq(state, teamId, teamId === TEAM_A ? 0 : state.map.width, state.map.height / 2, slotIndex);
  if (!hq) {
    return { ok: false, reason: "hq_destroyed" };
  }

  if (!spendResources(state.economy, teamId, effectiveCost)) {
    return { ok: false, reason: "spend_failed" };
  }

  state.productionByHq[hq.id].push({
    archetype,
    remaining: effectiveBuildTime,
    teamId,
    slotIndex: hq.slotIndex,
    ownerRole: state.economy.teams[teamId].roleBySlot[hq.slotIndex] || "flex",
  });

  if (recordCommand && teamId === TEAM_A) {
    trackCommand(state, "produce", [], null, null, {
      produced: archetype,
      lane: hq.slotIndex,
      cost: effectiveCost,
      buildTime: effectiveBuildTime,
    });
  }

  return {
    ok: true,
    lane: hq.slotIndex,
    queueDepth: state.productionByHq[hq.id].length,
  };
}

function issueMove(units, position) {
  for (const unit of units) {
    if (unit.hp <= 0 || unit.unitId === "hq") continue;
    unit.targetX = position.x;
    unit.targetY = position.y;
    unit.manualTargetId = null;
    if (unit.unitId === "worker") {
      unit.gatherTargetId = null;
      unit.state = "moving";
    }
  }
}

function issueAttack(units, target) {
  for (const unit of units) {
    if (unit.hp <= 0 || unit.unitId === "hq") continue;
    unit.manualTargetId = target.id;
    unit.targetX = target.x;
    unit.targetY = target.y;
    if (unit.unitId === "worker") {
      unit.gatherTargetId = null;
      unit.state = "moving";
    }
  }
}

function issueGather(units, resource) {
  for (const unit of units) {
    if (unit.hp <= 0 || unit.unitId !== "worker") continue;
    unit.gatherTargetId = resource.id;
    unit.state = "moving_to_resource";
    unit.manualTargetId = null;
    unit.targetX = resource.x;
    unit.targetY = resource.y;
  }
}

function updateTeamBai(state, dt) {
  const ai = state.aiTeamB;
  ai.productionTimer -= dt;
  ai.tacticalTimer -= dt;
  ai.powerTimer -= dt;
  const style = ai.style || "balanced";

  const teamWorkers = state.units.filter((u) => u.hp > 0 && u.teamId === TEAM_B && u.unitId === "worker");
  const teamRifles = state.units.filter((u) => u.hp > 0 && u.teamId === TEAM_B && u.unitId === "rifle");
  const teamTanks = state.units.filter((u) => u.hp > 0 && u.teamId === TEAM_B && u.unitId === "tank");
  const generalRoster = generalUnitRoster(state.generalLoadout.teamB);
  const generalUnitIds = new Set(generalRoster.map((unit) => unit.id));
  const teamSpecial = state.units.filter((u) => u.hp > 0 && u.teamId === TEAM_B && generalUnitIds.has(u.unitId));

  if (ai.productionTimer <= 0) {
    const desiredWorkers = playersPerTeamForMode(state.mode) * 2;
    let pick = "rifle";

    if (teamWorkers.length < desiredWorkers) {
      pick = "worker";
    } else if (teamTanks.length < Math.max(2, Math.floor(teamRifles.length / 2))) {
      pick = "tank";
    } else if (state.rng() > 0.65) {
      pick = "tank";
    }

    if (style.includes("armor") || style.includes("vehicle") || style.includes("siege")) {
      if (teamWorkers.length >= desiredWorkers - 1 && state.rng() > 0.35) {
        pick = "tank";
      }
    } else if (style.includes("stealth") || style.includes("jam")) {
      pick = state.rng() > 0.8 ? "tank" : "rifle";
    } else if (style.includes("support")) {
      if (teamWorkers.length < desiredWorkers + 1 && state.rng() > 0.35) {
        pick = "worker";
      }
    } else if (style.includes("air")) {
      pick = state.rng() > 0.72 ? "tank" : "rifle";
    }

    if (generalRoster.length > 0 && teamWorkers.length >= desiredWorkers - 1) {
      let specialChance = 0.22;
      if (style.includes("air") || style.includes("stealth")) specialChance = 0.34;
      if (style.includes("vehicle") || style.includes("armor") || style.includes("siege")) specialChance = 0.38;
      if (teamSpecial.length < 4) specialChance += 0.12;

      if (state.rng() < specialChance) {
        const sortedByTier = [...generalRoster].sort((a, b) => a.cost - b.cost);
        let candidate = sortedByTier[0];
        const credits = state.economy.teams.teamB.resources;
        for (const unit of sortedByTier) {
          if (credits >= unit.cost * 1.1) {
            candidate = unit;
          }
        }
        pick = candidate.id;
      }
    }

    const queueResult = queueProduction(state, TEAM_B, pick, Math.floor(state.rng() * playersPerTeamForMode(state.mode)), false);
    if (queueResult.ok) {
      const base = style.includes("air") || style.includes("stealth") ? 2.0 : 2.4;
      ai.productionTimer = base + state.rng() * 2.2;
    } else {
      ai.productionTimer = 1.2;
    }
  }

  if (ai.tacticalTimer <= 0) {
    ai.tacticalTimer = style.includes("stealth") ? 0.7 : 0.9;

    for (const worker of teamWorkers) {
      if (!worker.gatherTargetId || worker.state === "idle") {
        const node = findNearestResourceNode(state.map, worker.x, worker.y);
        if (node) {
          worker.gatherTargetId = node.id;
          worker.state = "moving_to_resource";
        }
      }
    }

    const objective = findNearestObjective(
      state.map,
      Math.max(0, state.map.width - 80),
      state.map.height / 2
    );

    for (const unit of [...teamRifles, ...teamTanks]) {
      const closestEnemy = nearestEnemy(state, TEAM_B, unit.x, unit.y);
      if (closestEnemy && Math.hypot(closestEnemy.x - unit.x, closestEnemy.y - unit.y) < 240) {
        unit.manualTargetId = closestEnemy.id;
        unit.targetX = closestEnemy.x;
        unit.targetY = closestEnemy.y;
      } else if (objective && objective.owner !== TEAM_B && !style.includes("armor")) {
        unit.manualTargetId = null;
        unit.targetX = objective.x;
        unit.targetY = objective.y;
      } else {
        const enemyHq = nearestAliveHq(state, TEAM_A, unit.x, unit.y);
        if (enemyHq) {
          unit.manualTargetId = enemyHq.id;
          unit.targetX = enemyHq.x;
          unit.targetY = enemyHq.y;
        }
      }
    }
  }

  if (ai.powerTimer <= 0) {
    const objective = findNearestObjective(
      state.map,
      Math.max(0, state.map.width - 100),
      state.map.height / 2
    );
    const enemyLead = nearestEnemy(state, TEAM_B, state.map.width * 0.7, state.map.height / 2);
    const focus = enemyLead
      ? { x: enemyLead.x, y: enemyLead.y }
      : objective
        ? { x: objective.x, y: objective.y }
        : { x: state.map.width * 0.55, y: state.map.height * 0.5 };

    const preferredSlot = style.includes("support") || style.includes("jam") ? "activeA" : state.rng() > 0.5 ? "activeB" : "activeA";
    const fallbackSlot = preferredSlot === "activeA" ? "activeB" : "activeA";
    let castResult = castAbility(state, TEAM_B, preferredSlot, focus, null);
    if (!castResult.ok) {
      castResult = castAbility(state, TEAM_B, fallbackSlot, focus, null);
    }

    if (castResult.ok) {
      notify(
        state,
        `Enemy ${castResult.slot === "activeA" ? "tactical" : "strike"} power detected`,
        "warning"
      );
      ai.powerTimer = castResult.slot === "activeB" ? 11 + state.rng() * 6 : 8 + state.rng() * 4;
    } else {
      ai.powerTimer = 2.6;
    }
  }
}

function updateSynergy(state, dt) {
  if (playersPerTeamForMode(state.mode) < 2) {
    return;
  }

  while (state.synergy.killCursor < state.killLog.length) {
    const kill = state.killLog[state.synergy.killCursor];
    state.synergy.killCursor += 1;
    const meter = state.synergy[kill.team];
    if (!meter) continue;

    let gain = 8;
    if (kill.victimType === "rifle") gain = 12;
    if (kill.victimType === "tank") gain = 22;
    if (kill.victimType === "hq") gain = 40;
    const teamTuning = state.generalTeamTuning[kill.team] || state.generalTeamTuning.teamA;
    meter.value = Math.min(100, meter.value + gain * teamTuning.synergyGainMultiplier);
  }

  const ownedA = state.map.objectiveNodes.filter((o) => o.owner === TEAM_A).length;
  const ownedB = state.map.objectiveNodes.filter((o) => o.owner === TEAM_B).length;

  const teamATuning = state.generalTeamTuning.teamA;
  const teamBTuning = state.generalTeamTuning.teamB;
  state.synergy.teamA.value = Math.min(
    100,
    state.synergy.teamA.value + ownedA * dt * 1.4 * teamATuning.synergyGainMultiplier
  );
  state.synergy.teamB.value = Math.min(
    100,
    state.synergy.teamB.value + ownedB * dt * 1.4 * teamBTuning.synergyGainMultiplier
  );

  for (const teamId of [TEAM_A, TEAM_B]) {
    const meter = state.synergy[teamId];
    const active = state.time < meter.activeUntil;

    if (active) {
      for (const unit of state.units) {
        if (unit.hp <= 0 || unit.teamId !== teamId) continue;
        if (unit.unitId === "hq") continue;
        unit.speedBonus = unit.unitId === "worker" ? 1.09 : 1.18;
        unit.damageBonus = isCombatUnit(unit) ? 1.34 : 1.0;
      }
    } else {
      for (const unit of state.units) {
        if (unit.hp <= 0 || unit.teamId !== teamId) continue;
        unit.speedBonus = 1.0;
        unit.damageBonus = 1.0;
      }
    }
  }

  const teamB = state.synergy.teamB;
  if (teamB.value >= 100 && state.time >= teamB.cooldownUntil) {
    triggerSynergy(state, TEAM_B, false);
  }
}

function trimSelections(state) {
  for (const unit of state.units) {
    if (unit.selected && (unit.hp <= 0 || unit.teamId !== TEAM_A || !unit.isPlayerControlled)) {
      unit.selected = false;
    }
  }
}

function cleanupCorpses(state) {
  for (const unit of state.units) {
    if (unit.hp <= 0 && unit.deadAt == null) {
      unit.deadAt = state.time;
    }
  }

  state.units = state.units.filter((unit) => {
    if (unit.hp > 0) return true;
    if (unit.unitId === "hq") return true;
    return state.time - (unit.deadAt || state.time) < 10;
  });
}

function updateVictory(state) {
  if (state.winner) return;

  const objectiveWin = objectiveVictory(state.economy, OBJECTIVE_SCORE_TARGET);
  if (objectiveWin) {
    state.winner = objectiveWin;
    return;
  }

  const hqA = state.units.some((u) => u.hp > 0 && u.teamId === TEAM_A && u.unitId === "hq");
  const hqB = state.units.some((u) => u.hp > 0 && u.teamId === TEAM_B && u.unitId === "hq");

  if (!hqA && hqB) {
    state.winner = TEAM_B;
    return;
  }
  if (!hqB && hqA) {
    state.winner = TEAM_A;
    return;
  }

  if (state.time >= 32 * 60) {
    const scoreA = state.economy.teams.teamA.objectiveScore;
    const scoreB = state.economy.teams.teamB.objectiveScore;
    if (scoreA === scoreB) {
      const resA = state.economy.teams.teamA.resources;
      const resB = state.economy.teams.teamB.resources;
      state.winner = resA >= resB ? TEAM_A : TEAM_B;
    } else {
      state.winner = scoreA > scoreB ? TEAM_A : TEAM_B;
    }
  }
}

function captureFrameHash(state) {
  const resourcesByPlayer = {
    teamA: state.economy.teams.teamA.resources,
    teamB: state.economy.teams.teamB.resources,
  };
  const unitCountsByPlayer = {
    teamA: 0,
    teamB: 0,
  };

  for (const unit of state.units) {
    if (unit.hp <= 0) continue;
    unitCountsByPlayer[unit.teamId] += 1;
  }

  const objectiveOwnership = {};
  for (const objective of state.map.objectiveNodes) {
    objectiveOwnership[objective.id] = objective.owner || "neutral";
  }

  const abilityState = {
    teamA: {
      energy: Math.round((state.abilities?.teams?.teamA?.energy || 0) * 100) / 100,
      cooldownA: Math.round((state.abilities?.teams?.teamA?.cooldowns?.activeA || 0) * 100) / 100,
      cooldownB: Math.round((state.abilities?.teams?.teamA?.cooldowns?.activeB || 0) * 100) / 100,
    },
    teamB: {
      energy: Math.round((state.abilities?.teams?.teamB?.energy || 0) * 100) / 100,
      cooldownA: Math.round((state.abilities?.teams?.teamB?.cooldowns?.activeA || 0) * 100) / 100,
      cooldownB: Math.round((state.abilities?.teams?.teamB?.cooldowns?.activeB || 0) * 100) / 100,
    },
    activeEffects: state.abilities?.activeEffects?.length || 0,
    pendingStrikes: state.abilities?.pendingStrikes?.length || 0,
  };

  const snapshot = {
    tick: state.tick,
    resourcesByPlayer,
    unitCountsByPlayer,
    objectiveOwnership,
    abilityState,
  };

  const stateHash = hashString(stableSerialize(snapshot));
  const frame = {
    tick: state.tick,
    stateHash,
    resourcesByPlayer,
    unitCountsByPlayer,
    objectiveOwnership,
    abilityState,
  };
  state.frameSnapshots.push(frame);
  state.pendingHashes.push(stateHash);

  if (state.frameSnapshots.length > 256) {
    state.frameSnapshots.shift();
  }
}

function triggerSynergy(state, teamId, track = true) {
  const meter = state.synergy[teamId];
  if (!meter) return { ok: false, reason: "invalid_team" };
  if (playersPerTeamForMode(state.mode) < 2) {
    return { ok: false, reason: "mode_not_team" };
  }
  if (meter.value < 100) {
    return { ok: false, reason: "meter_not_full" };
  }
  if (state.time < meter.cooldownUntil) {
    return { ok: false, reason: "cooldown" };
  }

  const teamTuning = state.generalTeamTuning[teamId] || state.generalTeamTuning.teamA;
  const duration = Math.max(8, Math.min(22, 14 + teamTuning.synergyDurationBonusSec));
  meter.value = 0;
  meter.activeUntil = state.time + duration;
  meter.cooldownUntil = state.time + 54;

  if (track && teamId === TEAM_A) {
    trackCommand(state, "synergy", [], null, null, { teamId });
  }

  notify(state, `${teamId === TEAM_A ? "Team" : "Enemy"} synergy surge activated`, "info");
  return { ok: true };
}

export async function createSimulation({
  mode = "2v2",
  roleConfig = buildRoleConfig(mode),
  skinThemes = {},
  factionLoadout = {},
  generalLoadout = {},
  seed = `seed-${Date.now()}`,
  mapId = null,
} = {}) {
  const map = await createMap(mode, mapId);
  const economy = createEconomy(mode, roleConfig);
  initializeObjectives(map);

  const normalizedFactions = normalizeFactionLoadout(factionLoadout);
  const normalizedGenerals = normalizeGeneralLoadout(generalLoadout, normalizedFactions);
  const aiGeneralProfile = generalProfile(normalizedGenerals.teamB);
  const state = {
    mode,
    map,
    economy,
    units: [],
    tick: 0,
    time: 0,
    winner: null,
    killLog: [],
    commandStream: [],
    frameSnapshots: [],
    pendingHashes: [],
    notifications: [],
    powerEvents: [],
    combatEvents: [],
    skinThemes: normalizeSkinThemes(skinThemes),
    factionLoadout: normalizedFactions,
    generalLoadout: normalizedGenerals,
    abilities: initializeAbilitySystem(normalizedGenerals),
    recentAbilityImpacts: [],
    generalTeamTuning: {
      teamA: generalTeamTuning(normalizedGenerals.teamA),
      teamB: generalTeamTuning(normalizedGenerals.teamB),
    },
    productionByHq: {},
    hqByTeamSlot: { teamA: {}, teamB: {} },
    controlGroups: defaultControlGroups(),
    rng: seededRng(seed),
    spikeWindowLabel: "Inactive",
    spikeActive: false,
    aiTeamB: {
      productionTimer: 2.6,
      tacticalTimer: 0.8,
      powerTimer: 5.2,
      style: String(aiGeneralProfile?.specialization || "balanced").toLowerCase(),
    },
    synergy: {
      teamA: { value: playersPerTeamForMode(mode) >= 2 ? 28 : 0, activeUntil: 0, cooldownUntil: 0 },
      teamB: { value: playersPerTeamForMode(mode) >= 2 ? 25 : 0, activeUntil: 0, cooldownUntil: 0 },
      killCursor: 0,
    },
    matchId: `local_${Date.now().toString(36)}_${Math.floor(Math.random() * 9999).toString(16)}`,
  };

  initializeTeams(state);
  notify(state, "Match started. Scout lanes and secure objectives.");
  notify(
    state,
    `Skin themes: ${skinThemeLabel(state.skinThemes.teamA)} vs ${skinThemeLabel(state.skinThemes.teamB)}.`
  );
  notify(
    state,
    `Factions: ${factionLabel(state.factionLoadout.teamA)} vs ${factionLabel(state.factionLoadout.teamB)}.`
  );
  notify(
    state,
    `Generals: ${generalLabel(state.factionLoadout.teamA, state.generalLoadout.teamA)} vs ${generalLabel(state.factionLoadout.teamB, state.generalLoadout.teamB)}.`
  );

  function queueProductionForPlayer(archetype) {
    const result = queueProduction(state, TEAM_A, archetype, 0, true);
    if (!result.ok) {
      const message =
        result.reason === "insufficient_resources"
          ? "Insufficient resources"
          : result.reason === "hq_destroyed"
            ? "No active HQ"
            : "Cannot produce now";
      notify(state, message, "error");
    }
    return result;
  }

  function requestLoanForPlayer() {
    const teamTuning = state.generalTeamTuning.teamA || { loanMultiplier: 1.0, loanCooldownMultiplier: 1.0 };
    const requestedAmount = Math.max(60, Math.round(140 * teamTuning.loanMultiplier));
    const loan = requestEmergencyLoan(state.economy, TEAM_A, requestedAmount);
    if (loan.approved) {
      const team = teamState(state.economy, TEAM_A);
      team.loanCooldown = Math.max(6, Number((team.loanCooldown * teamTuning.loanCooldownMultiplier).toFixed(2)));
      trackCommand(state, "loan", [], null, null, { amount: loan.amount });
      notify(state, `Emergency loan approved (+${loan.amount}, debt ${loan.debt})`);
    } else if (loan.reason === "loan_cooldown") {
      notify(state, "Loan unavailable: cooldown", "error");
    } else {
      notify(state, "Loan unavailable: debt limit reached", "error");
    }
    return loan;
  }

  function clearPlayerSelection() {
    clearSelection(state.units);
  }

  function selectAt(x, y, additive = false) {
    if (!additive) {
      clearSelection(state.units);
    }

    const picked = pickUnitAt(
      state,
      x,
      y,
      (unit) => unit.teamId === TEAM_A && unit.isPlayerControlled
    );

    if (picked) {
      picked.selected = true;
      return [picked.id];
    }

    return [];
  }

  function selectInRectangle(rect, additive = false) {
    if (!additive) {
      clearSelection(state.units);
    }
    const normalized = {
      x1: Math.min(rect.x1, rect.x2),
      y1: Math.min(rect.y1, rect.y2),
      x2: Math.max(rect.x1, rect.x2),
      y2: Math.max(rect.y1, rect.y2),
    };
    return selectUnitsInRect(state.units, normalized).map((u) => u.id);
  }

  function getSelectedUnits() {
    return selectedUnits(state.units).filter((unit) => unit.hp > 0 && unit.teamId === TEAM_A);
  }

  function saveControlGroup(slot) {
    const ids = getSelectedUnits().map((u) => u.id);
    state.controlGroups[slot] = ids;
    if (ids.length > 0) {
      notify(state, `Control group ${slot} saved (${ids.length} units)`);
    }
  }

  function recallControlGroup(slot) {
    const ids = state.controlGroups[slot] || [];
    clearSelection(state.units);
    let selected = 0;
    for (const id of ids) {
      const unit = findById(state.units, id);
      if (unit && unit.hp > 0 && unit.teamId === TEAM_A) {
        unit.selected = true;
        selected += 1;
      }
    }

    if (selected > 0) {
      notify(state, `Control group ${slot} recalled (${selected} units)`);
    }
  }

  function issueContextOrder(x, y, queue = false) {
    const selected = getSelectedUnits();
    if (selected.length === 0) {
      return { ok: false, reason: "no_selection" };
    }

    const point = clampToMap(state.map, x, y);
    const targetEnemy = pickUnitAt(state, point.x, point.y, (unit) => unit.teamId === TEAM_B);
    const targetResource = pickResourceAt(state.map, point.x, point.y);

    if (targetEnemy) {
      issueAttack(selected, targetEnemy);
      trackCommand(state, "attack", selected.map((u) => u.id), point, targetEnemy.id, { queue });
      return { ok: true, type: "attack" };
    }

    if (targetResource) {
      const workerSelection = selected.filter((u) => u.unitId === "worker");
      if (workerSelection.length > 0) {
        issueGather(workerSelection, targetResource);
        const movers = selected.filter((u) => u.unitId !== "worker");
        if (movers.length > 0) {
          issueMove(movers, point);
        }
        trackCommand(state, "gather", workerSelection.map((u) => u.id), point, null, {
          queue,
          resourceId: targetResource.id,
        });
        return { ok: true, type: "gather" };
      }
    }

    issueMove(selected, point);
    trackCommand(state, "move", selected.map((u) => u.id), point, null, { queue });
    return { ok: true, type: "move" };
  }

  function triggerPlayerSynergy() {
    const result = triggerSynergy(state, TEAM_A, true);
    if (!result.ok) {
      if (result.reason === "meter_not_full") {
        notify(state, "Synergy meter not full", "error");
      } else if (result.reason === "cooldown") {
        notify(state, "Synergy on cooldown", "error");
      }
    }
    return result;
  }

  function canCastPlayerAbility(slot, targetPos = null, targetUnitId = null, options = {}) {
    return canCastAbility(state, TEAM_A, slot, targetPos, targetUnitId, options);
  }

  function castPlayerAbility(slot, targetPos = null, targetUnitId = null) {
    const result = castAbility(state, TEAM_A, slot, targetPos, targetUnitId);
    if (!result.ok) {
      notify(state, `Ability unavailable: ${abilityDisabledReason(result.reason)}`, "error");
      return result;
    }

    trackCommand(state, "power_cast", [], result.targetPos, result.targetUnitId, {
      slot: result.slot,
      abilityId: result.abilityId,
      energyLeft: Number(result.energyLeft.toFixed(2)),
      cooldownSec: Number(result.cooldownSec.toFixed(2)),
    });
    notify(state, `${result.abilityId.replaceAll("_", " ")} deployed`, "info");
    return result;
  }

  function playerAbilityHud() {
    return abilityHudState(state, TEAM_A);
  }

  function pullNotifications() {
    const copy = [...state.notifications];
    state.notifications.length = 0;
    return copy;
  }

  function pullPowerEvents() {
    const out = [...state.powerEvents];
    state.powerEvents.length = 0;
    return out;
  }

  function pullCombatEvents() {
    const out = [...state.combatEvents];
    state.combatEvents.length = 0;
    return out;
  }

  function consumeStateHashes() {
    const out = [...state.pendingHashes];
    state.pendingHashes.length = 0;
    return out;
  }

  function buildReplayPayload() {
    return {
      header: {
        simVersion: "0.3.0",
        mapHash: state.map.mapId,
        rulesChecksum: "frontline-proto-rules",
        seed,
        mode: state.mode,
      },
      commands: state.commandStream.map((cmd, index) => ({
        tick: cmd.tick,
        playerId: cmd.playerId,
        commandType: cmd.commandType,
        payload: {
          selectedIds: cmd.selectedIds,
          targetPos: cmd.targetPos,
          targetUnitId: cmd.targetUnitId,
          produced: cmd.produced,
          lane: cmd.lane,
          cost: cmd.cost,
          buildTime: cmd.buildTime,
          amount: cmd.amount,
          teamId: cmd.teamId,
          resourceId: cmd.resourceId,
          slot: cmd.slot,
          abilityId: cmd.abilityId,
          energyLeft: cmd.energyLeft,
          cooldownSec: cmd.cooldownSec,
        },
        localSequence: index + 1,
      })),
      metadata: {
        duration: Number(state.time.toFixed(2)),
        winner: state.winner,
        mode: state.mode,
        skinThemes: state.skinThemes,
        factionLoadout: state.factionLoadout,
        generalLoadout: state.generalLoadout,
        abilities: {
          teamA: abilityHudState(state, TEAM_A),
          teamB: abilityHudState(state, TEAM_B),
        },
      },
    };
  }

  function tick(dt) {
    if (state.winner) {
      return;
    }

    state.tick += 1;
    state.time += dt;
    state.spikeWindowLabel = nowSpikeWindow(state.time);
    state.spikeActive = state.spikeWindowLabel !== "Inactive";

    updateEconomyTick(state.economy, dt);
    computeUnderdogBounty(state.economy);
    state.economy.teams.teamA.bountyBonus += state.generalTeamTuning.teamA.bountyBonusFlat;
    state.economy.teams.teamB.bountyBonus += state.generalTeamTuning.teamB.bountyBonusFlat;

    for (const unit of state.units) {
      if (unit.hp <= 0 || unit.unitId !== "worker") continue;
      updateWorkerState(state, unit, dt);
    }

    updateTeamBai(state, dt);
    updateProduction(state, dt);
    updateMovement(state, dt);
    const abilityTick = updateAbilitySystem(state, dt);
    if (abilityTick.strikeEvents.length > 0) {
      for (const strike of abilityTick.strikeEvents) {
        state.recentAbilityImpacts.push({
          ...strike,
          expiresAt: state.time + 1.25,
        });
        state.powerEvents.push({
          tick: state.tick,
          ...strike,
        });
        if (strike.teamId === TEAM_A) {
          notify(state, `Power impact confirmed (${strike.hits} hit${strike.hits === 1 ? "" : "s"})`, "info");
        } else {
          notify(state, "Enemy power impact detected", "warning");
        }
      }
    }
    state.recentAbilityImpacts = state.recentAbilityImpacts.filter((item) => item.expiresAt > state.time);

    updateCombat(state, dt);
    updateObjectives(state, dt);

    updateSynergy(state, dt);
    trimSelections(state);
    cleanupCorpses(state);
    updateVictory(state);

    if (state.tick % STATE_HASH_INTERVAL_TICKS === 0) {
      captureFrameHash(state);
    }
  }

  return {
    state,
    tick,
    queueProductionForPlayer,
    requestLoanForPlayer,
    clearPlayerSelection,
    selectAt,
    selectInRectangle,
    getSelectedUnits,
    issueContextOrder,
    triggerPlayerSynergy,
    canCastPlayerAbility,
    castPlayerAbility,
    playerAbilityHud,
    saveControlGroup,
    recallControlGroup,
    pullNotifications,
    pullPowerEvents,
    pullCombatEvents,
    consumeStateHashes,
    buildReplayPayload,
  };
}
