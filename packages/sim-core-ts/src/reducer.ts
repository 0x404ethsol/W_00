import { stableHash } from "./hash";
import type { FrameSnapshot, LockstepTurnCommand } from "./types";

export interface DeterministicState {
  tick: number;
  resourcesByPlayer: Record<string, number>;
  unitCountsByPlayer: Record<string, number>;
  objectiveOwnership: Record<string, string>;
  commandLog: Array<{
    turn: number;
    playerId: string;
    seq: number;
    commandType: string;
  }>;
}

export function createInitialState(): DeterministicState {
  return {
    tick: 0,
    resourcesByPlayer: {},
    unitCountsByPlayer: {},
    objectiveOwnership: {},
    commandLog: [],
  };
}

export function orderTurnCommands(commands: LockstepTurnCommand[]): LockstepTurnCommand[] {
  return [...commands].sort((a, b) => {
    if (a.seq !== b.seq) return a.seq - b.seq;
    if (a.playerId !== b.playerId) return a.playerId.localeCompare(b.playerId);
    return a.commandType.localeCompare(b.commandType);
  });
}

export function applyTurn(
  state: DeterministicState,
  turn: number,
  commands: LockstepTurnCommand[]
): DeterministicState {
  const ordered = orderTurnCommands(commands);
  const next: DeterministicState = {
    tick: state.tick + 1,
    resourcesByPlayer: { ...state.resourcesByPlayer },
    unitCountsByPlayer: { ...state.unitCountsByPlayer },
    objectiveOwnership: { ...state.objectiveOwnership },
    commandLog: [...state.commandLog],
  };

  for (const command of ordered) {
    next.commandLog.push({
      turn,
      playerId: command.playerId,
      seq: command.seq,
      commandType: command.commandType,
    });

    // Minimal deterministic accounting surface shared across client/server.
    if (command.commandType === "gather") {
      next.resourcesByPlayer[command.playerId] = (next.resourcesByPlayer[command.playerId] || 0) + 10;
    } else if (command.commandType === "produce") {
      next.unitCountsByPlayer[command.playerId] = (next.unitCountsByPlayer[command.playerId] || 0) + 1;
      next.resourcesByPlayer[command.playerId] = (next.resourcesByPlayer[command.playerId] || 0) - 10;
    } else if (command.commandType === "capture") {
      const objectiveId = String(command.payload.objectiveId || "objective");
      next.objectiveOwnership[objectiveId] = command.playerId;
    }
  }
  return next;
}

export function snapshotState(state: DeterministicState): FrameSnapshot {
  const stateHash = stableHash({
    tick: state.tick,
    resourcesByPlayer: state.resourcesByPlayer,
    unitCountsByPlayer: state.unitCountsByPlayer,
    objectiveOwnership: state.objectiveOwnership,
    commandLogLength: state.commandLog.length,
  });
  return {
    tick: state.tick,
    stateHash,
    resourcesByPlayer: { ...state.resourcesByPlayer },
    unitCountsByPlayer: { ...state.unitCountsByPlayer },
    objectiveOwnership: { ...state.objectiveOwnership },
  };
}

