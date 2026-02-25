import { addObjectiveScore, addResources } from "./economy.js";

export const OBJECTIVE_CAPTURE_THRESHOLD = 100;
export const OBJECTIVE_INCOME_INTERVAL = 1.0;

export function initializeObjectives(map) {
  for (const obj of map.objectiveNodes) {
    obj.owner = null;
    obj.progressA = 0;
    obj.progressB = 0;
    obj.incomeTimer = 0;
  }
}

function contributionForUnit(unit) {
  if (unit.unitId === "hq") return 0;
  if (unit.unitId === "worker") return 0.6;
  if (unit.unitId === "tank") return 1.4;
  return 1.0;
}

export function updateObjectives(state, dt) {
  const { map, units, economy } = state;

  for (const obj of map.objectiveNodes) {
    let scoreA = 0;
    let scoreB = 0;

    for (const unit of units) {
      if (unit.hp <= 0) continue;
      const dx = unit.x - obj.x;
      const dy = unit.y - obj.y;
      if (dx * dx + dy * dy > obj.radius * obj.radius) {
        continue;
      }
      if (unit.teamId === "teamA") {
        scoreA += contributionForUnit(unit);
      } else {
        scoreB += contributionForUnit(unit);
      }
    }

    const delta = (scoreA - scoreB) * 18 * dt;
    if (delta > 0) {
      obj.progressA = Math.min(OBJECTIVE_CAPTURE_THRESHOLD, obj.progressA + delta);
      obj.progressB = Math.max(0, obj.progressB - delta * 0.75);
    } else if (delta < 0) {
      const inv = -delta;
      obj.progressB = Math.min(OBJECTIVE_CAPTURE_THRESHOLD, obj.progressB + inv);
      obj.progressA = Math.max(0, obj.progressA - inv * 0.75);
    }

    if (obj.progressA >= OBJECTIVE_CAPTURE_THRESHOLD) {
      obj.owner = "teamA";
      obj.progressB = 0;
    }
    if (obj.progressB >= OBJECTIVE_CAPTURE_THRESHOLD) {
      obj.owner = "teamB";
      obj.progressA = 0;
    }

    obj.incomeTimer += dt;
    if (obj.owner && obj.incomeTimer >= OBJECTIVE_INCOME_INTERVAL) {
      obj.incomeTimer = 0;
      addResources(economy, obj.owner, 12);
      addObjectiveScore(economy, obj.owner, 1);
    }
  }
}

export function objectiveVictory(economy, targetScore = 180) {
  if (economy.teams.teamA.objectiveScore >= targetScore) return "teamA";
  if (economy.teams.teamB.objectiveScore >= targetScore) return "teamB";
  return null;
}
