import { playersPerTeamForMode } from "./map-runtime.js";

export function createEconomy(mode, roleConfig) {
  const slots = playersPerTeamForMode(mode);

  const teams = {
    teamA: {
      resources: 500,
      debt: 0,
      objectiveScore: 0,
      roleBySlot: roleConfig.teamA.slice(0, slots),
      loanCooldown: 0,
      bountyBonus: 0,
    },
    teamB: {
      resources: 500,
      debt: 0,
      objectiveScore: 0,
      roleBySlot: roleConfig.teamB.slice(0, slots),
      loanCooldown: 0,
      bountyBonus: 0,
    },
  };

  return {
    mode,
    playersPerTeam: slots,
    teams,
    elapsed: 0,
  };
}

export function teamState(economy, teamId) {
  return economy.teams[teamId];
}

export function canAfford(economy, teamId, cost) {
  return teamState(economy, teamId).resources >= cost;
}

export function spendResources(economy, teamId, cost) {
  const team = teamState(economy, teamId);
  if (team.resources < cost) {
    return false;
  }
  team.resources -= cost;
  return true;
}

export function addResources(economy, teamId, amount) {
  const team = teamState(economy, teamId);
  team.resources += amount;
}

export function addObjectiveScore(economy, teamId, amount) {
  const team = teamState(economy, teamId);
  team.objectiveScore += amount;
}

export function requestEmergencyLoan(economy, teamId, amount = 140) {
  const team = teamState(economy, teamId);
  if (team.loanCooldown > 0) {
    return { approved: false, reason: "loan_cooldown" };
  }
  if (team.debt > 320) {
    return { approved: false, reason: "debt_too_high" };
  }

  team.resources += amount;
  team.debt += Math.round(amount * 1.4);
  team.loanCooldown = 40;
  return { approved: true, amount, debt: team.debt };
}

export function updateEconomyTick(economy, dt) {
  economy.elapsed += dt;
  for (const team of Object.values(economy.teams)) {
    if (team.loanCooldown > 0) {
      team.loanCooldown = Math.max(0, team.loanCooldown - dt);
    }

    // Gradual debt repayment tax.
    if (team.debt > 0) {
      const tax = Math.min(team.debt, Math.round(3 * dt));
      team.debt -= tax;
      team.resources = Math.max(0, team.resources - tax);
    }
  }
}

export function computeUnderdogBounty(economy) {
  const a = economy.teams.teamA.resources + economy.teams.teamA.objectiveScore * 4;
  const b = economy.teams.teamB.resources + economy.teams.teamB.objectiveScore * 4;

  economy.teams.teamA.bountyBonus = 0;
  economy.teams.teamB.bountyBonus = 0;

  if (a - b > 300) {
    economy.teams.teamB.bountyBonus = 24;
  } else if (b - a > 300) {
    economy.teams.teamA.bountyBonus = 24;
  }
}
