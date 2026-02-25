from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional
from uuid import uuid4


@dataclass
class Lobby:
    lobby_id: str
    mode: str
    host_player_id: str
    members: List[str]
    ready: Dict[str, bool] = field(default_factory=dict)


@dataclass
class MatchSession:
    match_id: str
    mode: str
    players: List[str]
    started: bool
    ended: bool = False
    tick: int = 0
    command_log: List[Dict[str, object]] = field(default_factory=list)


class SessionStore:
    def __init__(self) -> None:
        self.lobbies: Dict[str, Lobby] = {}
        self.matches: Dict[str, MatchSession] = {}

    def create_lobby(self, mode: str, host_player_id: str) -> Lobby:
        lobby_id = f"lob_{uuid4().hex[:10]}"
        lobby = Lobby(
            lobby_id=lobby_id,
            mode=mode,
            host_player_id=host_player_id,
            members=[host_player_id],
            ready={host_player_id: False},
        )
        self.lobbies[lobby_id] = lobby
        return lobby

    def join_lobby(self, lobby_id: str, player_id: str) -> Lobby:
        lobby = self.lobbies[lobby_id]
        if player_id not in lobby.members:
            lobby.members.append(player_id)
            lobby.ready[player_id] = False
        return lobby

    def ready_lobby(self, lobby_id: str, player_id: str, ready: bool) -> Lobby:
        lobby = self.lobbies[lobby_id]
        if player_id not in lobby.members:
            raise KeyError("player_not_in_lobby")
        lobby.ready[player_id] = ready
        return lobby

    def start_match(self, lobby_id: str) -> MatchSession:
        lobby = self.lobbies[lobby_id]
        if not lobby.members:
            raise ValueError("empty_lobby")
        if not all(lobby.ready.get(p, False) for p in lobby.members):
            raise ValueError("not_all_ready")

        match_id = f"mat_{uuid4().hex[:10]}"
        match = MatchSession(
            match_id=match_id,
            mode=lobby.mode,
            players=list(lobby.members),
            started=True,
        )
        self.matches[match_id] = match
        return match

    def push_command(self, match_id: str, command: Dict[str, object]) -> MatchSession:
        match = self.matches[match_id]
        if match.ended:
            raise ValueError("match_ended")
        match.command_log.append(command)
        command_tick = int(command.get("tick", match.tick))
        match.tick = max(match.tick, command_tick)
        return match

    def pull_frame(self, match_id: str, since_tick: int = -1) -> Dict[str, object]:
        match = self.matches[match_id]
        commands = [c for c in match.command_log if int(c.get("tick", -1)) > since_tick]
        return {
            "matchId": match.match_id,
            "tick": match.tick,
            "commands": commands,
            "ended": match.ended,
        }

    def end_match(self, match_id: str, winner_team: Optional[str] = None) -> MatchSession:
        match = self.matches[match_id]
        match.ended = True
        if winner_team is not None:
            match.command_log.append({"type": "match_end", "winnerTeam": winner_team, "tick": match.tick})
        return match


SESSION_STORE = SessionStore()
