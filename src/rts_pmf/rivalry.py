from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Tuple

from .models import RivalryRecord


@dataclass
class RivalryStore:
    records: Dict[Tuple[str, str], RivalryRecord]

    def __init__(self) -> None:
        self.records = {}

    def get_or_create(self, team_id: str, opponent_team_id: str) -> RivalryRecord:
        key = (team_id, opponent_team_id)
        if key not in self.records:
            self.records[key] = RivalryRecord(
                opponentTeamId=opponent_team_id,
                matchesPlayed=0,
                wins=0,
                streak=0,
                grudgeLevel=0,
            )
        return self.records[key]


def update_rivalry(record: RivalryRecord, won: bool) -> RivalryRecord:
    matches_played = record.matchesPlayed + 1
    wins = record.wins + (1 if won else 0)

    if won:
        streak = max(1, record.streak + 1)
        grudge = max(0, record.grudgeLevel - 5)
    else:
        streak = min(-1, record.streak - 1)
        grudge = min(100, record.grudgeLevel + 12)

    return RivalryRecord(
        opponentTeamId=record.opponentTeamId,
        matchesPlayed=matches_played,
        wins=wins,
        streak=streak,
        grudgeLevel=grudge,
    )
