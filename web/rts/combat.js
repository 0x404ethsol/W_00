import { addResources } from "./economy.js";
import { findById, getArmorMultiplier, isStructure } from "./units.js";

function pushCombatEvent(state, event) {
  if (!Array.isArray(state.combatEvents)) return;
  state.combatEvents.push(event);
  if (state.combatEvents.length > 320) {
    state.combatEvents.splice(0, state.combatEvents.length - 320);
  }
}

function nearestEnemyInRange(units, self) {
  const range = Math.max(0, self.attackRange + (self.abilityRangeBonus || 0));
  const rangeSq = range * range;
  let best = null;
  let bestDistSq = Number.POSITIVE_INFINITY;

  for (const u of units) {
    if (u.hp <= 0 || u.teamId === self.teamId) continue;
    const dx = u.x - self.x;
    const dy = u.y - self.y;
    const d2 = dx * dx + dy * dy;
    if (d2 <= rangeSq && d2 < bestDistSq) {
      bestDistSq = d2;
      best = u;
    }
  }
  return best;
}

function bountyForKill(victim) {
  if (victim.unitId === "worker") return 20;
  if (victim.unitId === "rifle") return 30;
  if (victim.unitId === "tank") return 55;
  if (victim.unitId === "hq") return 200;
  return 15;
}

export function updateCombat(state, dt) {
  const { units, economy, killLog } = state;

  for (const unit of units) {
    if (unit.hp <= 0) continue;
    if (unit.attackDamage <= 0 || unit.attackRange <= 0) continue;

    unit.attackTimer = Math.max(0, unit.attackTimer - dt);
    if (unit.attackTimer > 0) continue;

    let target = null;
    if (unit.manualTargetId) {
      const manual = findById(units, unit.manualTargetId);
      if (manual && manual.hp > 0 && manual.teamId !== unit.teamId) {
        const dx = manual.x - unit.x;
        const dy = manual.y - unit.y;
        const effectiveRange = Math.max(0, unit.attackRange + (unit.abilityRangeBonus || 0));
        if (dx * dx + dy * dy <= effectiveRange * effectiveRange) {
          target = manual;
        }
      }
    }

    if (!target) {
      target = nearestEnemyInRange(units, unit);
    }
    if (!target) continue;

    const armorMul = getArmorMultiplier(unit.unitId, target.armorType);
    const abilityDamageBonus = Number.isFinite(unit.abilityDamageBonus) ? unit.abilityDamageBonus : 1.0;
    const dmg = Math.max(1, Math.round(unit.attackDamage * armorMul * unit.damageBonus * abilityDamageBonus));
    const hpBefore = target.hp;
    target.hp -= dmg;
    unit.attackTimer = unit.attackCooldown;

    pushCombatEvent(state, {
      tick: state.tick,
      teamId: unit.teamId,
      attackerId: unit.id,
      attackerUnitId: unit.unitId,
      targetId: target.id,
      targetUnitId: target.unitId,
      fromX: Number(unit.x.toFixed(2)),
      fromY: Number(unit.y.toFixed(2)),
      toX: Number(target.x.toFixed(2)),
      toY: Number(target.y.toFixed(2)),
      damage: dmg,
      hpBefore: Math.max(0, Math.round(hpBefore)),
      killed: target.hp <= 0,
    });

    if (target.hp <= 0) {
      target.hp = 0;
      const killerTeam = unit.teamId;
      const killerBonus = economy.teams[killerTeam].bountyBonus || 0;
      addResources(economy, killerTeam, bountyForKill(target) + killerBonus);
      killLog.push({
        tick: state.tick,
        killerId: unit.id,
        victimId: target.id,
        team: killerTeam,
        victimType: target.unitId,
      });

      if (isStructure(target) && target.teamId === "teamA") {
        state.winner = "teamB";
      }
      if (isStructure(target) && target.teamId === "teamB") {
        state.winner = "teamA";
      }
    }
  }
}
