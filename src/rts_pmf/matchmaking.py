from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations
from statistics import mean
from typing import Dict, Iterable, List, Tuple

from .models import QueueMode, QueueRequest, RoleIntent


@dataclass
class TeamAssignment:
    player_ids: List[str]
    roles: List[RoleIntent]
    average_mmr: float


@dataclass
class MatchAssemblyResult:
    mode: QueueMode
    team_a: TeamAssignment
    team_b: TeamAssignment
    mmr_gap: float
    role_coverage_score: float
    quality_score: float


DEFAULT_MMR = 1500


def _player_mmr(
    player_id: str,
    mode: QueueMode,
    mmr_by_player: Dict[str, Dict[QueueMode, int]],
) -> int:
    return mmr_by_player.get(player_id, {}).get(mode, DEFAULT_MMR)


def update_mode_mmr(
    *,
    current_rating: int,
    opponent_average: float,
    won: bool,
    k_factor: int = 28,
) -> int:
    expected = 1.0 / (1.0 + 10 ** ((opponent_average - current_rating) / 400.0))
    actual = 1.0 if won else 0.0
    next_rating = current_rating + k_factor * (actual - expected)
    return round(next_rating)


def _role_coverage(roles: Iterable[RoleIntent], team_size: int) -> float:
    role_set = set(roles)
    if team_size == 1:
        return 1.0
    target_unique = min(team_size, 3)
    return min(1.0, len(role_set) / target_unique)


def _party_key(request: QueueRequest) -> str:
    return request.partyId or f"solo::{request.playerId}"


def _group_by_party(requests: List[QueueRequest]) -> Dict[str, List[QueueRequest]]:
    grouped: Dict[str, List[QueueRequest]] = {}
    for req in requests:
        grouped.setdefault(_party_key(req), []).append(req)
    return grouped


def _flatten(groups: List[List[QueueRequest]]) -> List[QueueRequest]:
    out: List[QueueRequest] = []
    for group in groups:
        out.extend(group)
    return out


def _teams_respect_party_constraints(team_a: List[QueueRequest], team_b: List[QueueRequest]) -> bool:
    by_player = {r.playerId: _party_key(r) for r in team_a + team_b}
    team_a_ids = {r.playerId for r in team_a}
    team_b_ids = {r.playerId for r in team_b}

    parties: Dict[str, set[str]] = {}
    for player_id, party in by_player.items():
        parties.setdefault(party, set()).add(player_id)

    for members in parties.values():
        if not (members.issubset(team_a_ids) or members.issubset(team_b_ids)):
            return False
    return True


def assemble_match(
    *,
    requests: List[QueueRequest],
    mode: QueueMode,
    mmr_by_player: Dict[str, Dict[QueueMode, int]],
) -> MatchAssemblyResult:
    required = mode.team_size * 2
    mode_requests = [r for r in requests if r.mode == mode]
    if len(mode_requests) < required:
        raise ValueError(f"not enough players for {mode.value}: need {required}")

    groups = list(_group_by_party(mode_requests).values())
    valid_groups = [g for g in groups if len(g) <= mode.team_size]
    if not valid_groups:
        raise ValueError("no valid party groups available")

    best: Tuple[float, List[QueueRequest], List[QueueRequest]] | None = None

    # Search combinations of party-groups that exactly fill two teams.
    for r in range(1, len(valid_groups) + 1):
        for combo in combinations(valid_groups, r):
            selected = _flatten(list(combo))
            if len(selected) != required:
                continue

            # Partition selected players into team A + team B.
            for team_a_combo in combinations(selected, mode.team_size):
                team_a = list(team_a_combo)
                team_b = [p for p in selected if p not in team_a]

                if len(team_b) != mode.team_size:
                    continue
                if not _teams_respect_party_constraints(team_a, team_b):
                    continue

                team_a_mmr = mean(_player_mmr(p.playerId, mode, mmr_by_player) for p in team_a)
                team_b_mmr = mean(_player_mmr(p.playerId, mode, mmr_by_player) for p in team_b)
                mmr_gap = abs(team_a_mmr - team_b_mmr)

                role_score = (
                    _role_coverage((p.roleIntent for p in team_a), mode.team_size)
                    + _role_coverage((p.roleIntent for p in team_b), mode.team_size)
                ) / 2

                quality = max(0.0, 100.0 - mmr_gap) * 0.75 + role_score * 25.0

                if best is None or quality > best[0]:
                    best = (quality, team_a, team_b)

    if best is None:
        raise ValueError("could not assemble a valid match from current queue")

    quality, team_a_players, team_b_players = best
    team_a_mmr = mean(_player_mmr(p.playerId, mode, mmr_by_player) for p in team_a_players)
    team_b_mmr = mean(_player_mmr(p.playerId, mode, mmr_by_player) for p in team_b_players)
    mmr_gap = abs(team_a_mmr - team_b_mmr)

    team_a = TeamAssignment(
        player_ids=[p.playerId for p in team_a_players],
        roles=[p.roleIntent for p in team_a_players],
        average_mmr=team_a_mmr,
    )
    team_b = TeamAssignment(
        player_ids=[p.playerId for p in team_b_players],
        roles=[p.roleIntent for p in team_b_players],
        average_mmr=team_b_mmr,
    )

    role_coverage = (_role_coverage(team_a.roles, mode.team_size) + _role_coverage(team_b.roles, mode.team_size)) / 2

    return MatchAssemblyResult(
        mode=mode,
        team_a=team_a,
        team_b=team_b,
        mmr_gap=mmr_gap,
        role_coverage_score=role_coverage,
        quality_score=quality,
    )
