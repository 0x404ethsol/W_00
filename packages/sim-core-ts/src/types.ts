export type CommandType =
  | "move"
  | "attack"
  | "capture"
  | "gather"
  | "produce"
  | "loan"
  | "synergy";

export interface LockstepTurnCommand {
  matchId: string;
  turn: number;
  playerId: string;
  seq: number;
  commandType: CommandType;
  payload: Record<string, unknown>;
  checksum?: string;
}

export interface FrameSnapshot {
  tick: number;
  stateHash: string;
  resourcesByPlayer: Record<string, number>;
  unitCountsByPlayer: Record<string, number>;
  objectiveOwnership: Record<string, string>;
}

export interface MatchRuntimeConfig {
  tickRate: number;
  turnMs: number;
  commandDelayTurns: number;
  hashEveryTicks: number;
  rulesChecksum: string;
  mapId: string;
  weatherProfile: string;
}

export interface TurnBundle {
  turn: number;
  acceptedCommands: LockstepTurnCommand[];
  droppedCommands: LockstepTurnCommand[];
  authoritativeHash: string;
}

export interface DesyncReport {
  matchId: string;
  turn: number;
  clientHash: string;
  serverHash: string;
  divergenceClass: string;
  replayRef: string;
}
