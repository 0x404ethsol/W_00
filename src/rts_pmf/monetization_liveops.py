from __future__ import annotations

from dataclasses import asdict
import os
from typing import Dict, List

from .economy import MonetizationItem, inspect_monetization_item, policy_snapshot
from .models import BattlePassSeason, IntegrityAuditEvent, StoreOffer


PREMIUM_CURRENCY = "premium_credits"
DEFAULT_BALANCE = 4800
XP_PER_TIER = 500


class MonetizationLiveOpsStore:
    def __init__(self) -> None:
        self._season = BattlePassSeason(
            seasonId="alpha_s01",
            durationWeeks=8,
            freeTrack=[
                {"tier": 1, "rewardId": "free_banner_s01", "type": "banner"},
                {"tier": 2, "rewardId": "free_profile_vfx_s01", "type": "profile_vfx"},
                {"tier": 3, "rewardId": "free_hud_theme_s01", "type": "hud_theme"},
                {"tier": 4, "rewardId": "free_lore_dossier_1", "type": "lore_dossier"},
                {"tier": 5, "rewardId": "free_unit_skin_s01", "type": "unit_skin"},
                {"tier": 6, "rewardId": "free_lore_dossier_2", "type": "lore_dossier"},
                {"tier": 7, "rewardId": "free_team_banner_s01", "type": "team_identity"},
                {"tier": 8, "rewardId": "free_announcer_pack_s01", "type": "announcer"},
            ],
            premiumTrack=[
                {"tier": 1, "rewardId": "premium_unit_skin_1", "type": "unit_skin"},
                {"tier": 2, "rewardId": "premium_building_skin_1", "type": "building_skin"},
                {"tier": 3, "rewardId": "premium_vfx_theme_1", "type": "vfx_theme"},
                {"tier": 4, "rewardId": "premium_lore_motion_1", "type": "lore_motion"},
                {"tier": 5, "rewardId": "premium_announcer_1", "type": "announcer"},
                {"tier": 6, "rewardId": "premium_hud_theme_1", "type": "hud_theme"},
                {"tier": 7, "rewardId": "premium_team_identity_1", "type": "team_identity"},
                {"tier": 8, "rewardId": "premium_finisher_vfx_1", "type": "finisher_vfx"},
            ],
            loreDrops=[
                {"dropId": "ops_briefing_week_1", "title": "Red Frontier Protocol"},
                {"dropId": "ops_briefing_week_3", "title": "Ash Meridian Flashpoint"},
                {"dropId": "ops_briefing_week_5", "title": "Foundry Split Doctrine"},
                {"dropId": "ops_briefing_week_7", "title": "Glacial Blackline Incident"},
            ],
        )
        self._offers: List[StoreOffer] = [
            StoreOffer(
                offerId="offer_unit_skin_alpha",
                cosmeticType="unit_skin",
                factionScope="iron_republic",
                price=1200,
                rarity="epic",
                rotationWindow="2026-W08",
            ),
            StoreOffer(
                offerId="offer_building_skin_alpha",
                cosmeticType="building_skin",
                factionScope="dust_raiders",
                price=1300,
                rarity="epic",
                rotationWindow="2026-W08",
            ),
            StoreOffer(
                offerId="offer_hud_theme_core",
                cosmeticType="hud_theme",
                factionScope="global",
                price=900,
                rarity="rare",
                rotationWindow="2026-W08",
            ),
            StoreOffer(
                offerId="offer_announcer_ops",
                cosmeticType="announcer_pack",
                factionScope="global",
                price=1100,
                rarity="epic",
                rotationWindow="2026-W08",
            ),
            StoreOffer(
                offerId="offer_team_identity_prime",
                cosmeticType="team_identity",
                factionScope="global",
                price=800,
                rarity="rare",
                rotationWindow="2026-W08",
            ),
            StoreOffer(
                offerId="offer_event_vfx",
                cosmeticType="vfx_theme",
                factionScope="global",
                price=1000,
                rarity="rare",
                rotationWindow="2026-W08",
            ),
        ]
        self._player_state: Dict[str, Dict[str, object]] = {}
        self._integrity_events: List[IntegrityAuditEvent] = []

    def _state_for(self, player_id: str) -> Dict[str, object]:
        if player_id not in self._player_state:
            self._player_state[player_id] = {
                "xp": 0,
                "balance": DEFAULT_BALANCE,
                "claimedFree": set(),
                "claimedPremium": set(),
            }
        return self._player_state[player_id]

    def _max_tier(self) -> int:
        return min(len(self._season.freeTrack), len(self._season.premiumTrack))

    def _tier_for_xp(self, xp: int) -> int:
        unlocked = max(1, (max(0, xp) // XP_PER_TIER) + 1)
        return min(unlocked, self._max_tier())

    def _record_violation(
        self,
        *,
        player_id: str,
        match_id: str,
        item_id: str,
        violation_type: str,
        action_taken: str,
    ) -> IntegrityAuditEvent:
        event = IntegrityAuditEvent(
            playerId=player_id,
            matchId=match_id,
            itemId=item_id,
            violationType=violation_type,
            actionTaken=action_taken,
        )
        self._integrity_events.append(event)
        if len(self._integrity_events) > 1000:
            self._integrity_events.pop(0)
        return event

    def current_battle_pass(self, player_id: str | None = None) -> Dict[str, object]:
        response = {
            "season": asdict(self._season),
            "currencyModel": "single_premium_currency",
            "premiumCurrency": PREMIUM_CURRENCY,
            "xpPerTier": XP_PER_TIER,
        }
        if player_id:
            state = self._state_for(player_id)
            response["progress"] = {
                "playerId": player_id,
                "xp": int(state["xp"]),
                "unlockedTier": self._tier_for_xp(int(state["xp"])),
                "claimedFree": sorted(list(state["claimedFree"])),
                "claimedPremium": sorted(list(state["claimedPremium"])),
                "balance": int(state["balance"]),
            }
        return response

    def claim_battle_pass(
        self,
        *,
        player_id: str,
        tier: int,
        track: str,
        earned_xp: int = 0,
        skill_objective_xp: int = 0,
        premium_owned: bool = False,
    ) -> Dict[str, object]:
        if track not in {"free", "premium"}:
            raise ValueError("invalid_track")
        if tier < 1:
            raise ValueError("invalid_tier")

        state = self._state_for(player_id)
        gained = max(0, int(earned_xp)) + max(0, int(skill_objective_xp))
        state["xp"] = int(state["xp"]) + gained
        unlocked = self._tier_for_xp(int(state["xp"]))

        if tier > unlocked:
            return {
                "claimed": False,
                "reason": "tier_locked",
                "playerId": player_id,
                "tier": tier,
                "track": track,
                "unlockedTier": unlocked,
            }

        if track == "premium" and not premium_owned:
            return {
                "claimed": False,
                "reason": "premium_required",
                "playerId": player_id,
                "tier": tier,
                "track": track,
                "unlockedTier": unlocked,
            }

        claimed_key = "claimedFree" if track == "free" else "claimedPremium"
        claimed_set = state[claimed_key]
        if tier in claimed_set:
            return {
                "claimed": False,
                "reason": "already_claimed",
                "playerId": player_id,
                "tier": tier,
                "track": track,
                "unlockedTier": unlocked,
            }

        track_list = self._season.freeTrack if track == "free" else self._season.premiumTrack
        if tier > len(track_list):
            raise ValueError("tier_out_of_bounds")
        reward = dict(track_list[tier - 1])
        claimed_set.add(tier)
        return {
            "claimed": True,
            "playerId": player_id,
            "tier": tier,
            "track": track,
            "reward": reward,
            "unlockedTier": unlocked,
            "xp": int(state["xp"]),
            "balance": int(state["balance"]),
        }

    def store_offers(self) -> Dict[str, object]:
        return {
            "currencyModel": "single_premium_currency",
            "premiumCurrency": PREMIUM_CURRENCY,
            "offers": [asdict(offer) for offer in self._offers],
        }

    def purchase_offer(
        self,
        *,
        player_id: str,
        offer_id: str,
        quantity: int = 1,
        currency: str = PREMIUM_CURRENCY,
    ) -> Dict[str, object]:
        qty = max(1, int(quantity))
        if qty > 20:
            raise ValueError("quantity_too_high")

        offer = next((item for item in self._offers if item.offerId == offer_id), None)
        if offer is None:
            raise ValueError("offer_not_found")

        if currency != PREMIUM_CURRENCY:
            event = self._record_violation(
                player_id=player_id,
                match_id="store",
                item_id=offer_id,
                violation_type="unsupported_currency",
                action_taken="purchase_denied",
            )
            return {
                "purchased": False,
                "reason": "unsupported_currency",
                "integrityEvent": asdict(event),
            }

        validation = inspect_monetization_item(
            MonetizationItem(item_id=offer.offerId, item_type=offer.cosmeticType),
            policy_snapshot(),
        )
        if not validation.allowed:
            event = self._record_violation(
                player_id=player_id,
                match_id="store",
                item_id=offer.offerId,
                violation_type="blocked_item_type",
                action_taken="purchase_blocked_globally",
            )
            return {
                "purchased": False,
                "reason": "blocked_item_type",
                "integrityEvent": asdict(event),
                "validationReasons": validation.reasons,
            }

        state = self._state_for(player_id)
        total = int(offer.price) * qty
        if int(state["balance"]) < total:
            return {
                "purchased": False,
                "reason": "insufficient_funds",
                "required": total,
                "balance": int(state["balance"]),
            }

        state["balance"] = int(state["balance"]) - total
        return {
            "purchased": True,
            "playerId": player_id,
            "offer": asdict(offer),
            "quantity": qty,
            "totalPrice": total,
            "currency": PREMIUM_CURRENCY,
            "remainingBalance": int(state["balance"]),
        }

    def integrity_policy(self) -> Dict[str, object]:
        secret_configured = bool(os.environ.get("RTS_PMF_SKIN_SIGNING_SECRET", "").strip())
        return {
            "economyPolicy": asdict(policy_snapshot()),
            "battlePassCadenceWeeks": 8,
            "rewardFocus": "cosmetics_and_lore",
            "currencyModel": "single_premium_currency",
            "rankedSkinSignatureRequired": True,
            "signatureVerificationActive": secret_configured,
        }

    def integrity_events(self, limit: int = 50) -> List[Dict[str, object]]:
        return [asdict(e) for e in self._integrity_events[-max(1, int(limit)):]]


LIVEOPS_STORE = MonetizationLiveOpsStore()

