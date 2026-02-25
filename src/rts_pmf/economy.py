from __future__ import annotations

from dataclasses import dataclass
from typing import List

from .models import DEFAULT_ECONOMY_POLICY, EconomyIntegrityPolicy


@dataclass(frozen=True)
class MonetizationItem:
    item_id: str
    item_type: str
    modifies_stats: bool = False
    modifies_timing: bool = False
    modifies_visibility: bool = False
    modifies_economy: bool = False
    modifies_matchmaking: bool = False
    modifies_pathing: bool = False


@dataclass(frozen=True)
class MonetizationValidation:
    allowed: bool
    reasons: List[str]


def inspect_monetization_item(
    item: MonetizationItem,
    policy: EconomyIntegrityPolicy = DEFAULT_ECONOMY_POLICY,
) -> MonetizationValidation:
    reasons: List[str] = []

    if item.item_type in policy.blockedItemTypes:
        reasons.append("blocked_item_type")
    if item.modifies_stats:
        reasons.append("modifies_stats")
    if item.modifies_timing:
        reasons.append("modifies_timing")
    if item.modifies_visibility:
        reasons.append("modifies_visibility")
    if item.modifies_economy:
        reasons.append("modifies_economy")
    if item.modifies_matchmaking:
        reasons.append("modifies_matchmaking")
    if item.modifies_pathing:
        reasons.append("modifies_pathing")

    allowed = policy.allows_item(
        item_type=item.item_type,
        modifies_stats=item.modifies_stats,
        modifies_timing=item.modifies_timing,
        modifies_visibility=item.modifies_visibility,
        modifies_economy=item.modifies_economy,
        modifies_matchmaking=item.modifies_matchmaking,
        modifies_pathing=item.modifies_pathing,
    )
    return MonetizationValidation(allowed=allowed, reasons=reasons)


def validate_monetization_item(
    item: MonetizationItem,
    policy: EconomyIntegrityPolicy = DEFAULT_ECONOMY_POLICY,
) -> bool:
    return inspect_monetization_item(item, policy).allowed


def policy_snapshot() -> EconomyIntegrityPolicy:
    return DEFAULT_ECONOMY_POLICY
