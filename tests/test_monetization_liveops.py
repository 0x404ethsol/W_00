import unittest

from rts_pmf.economy import MonetizationItem, inspect_monetization_item
from rts_pmf.models import StoreOffer
from rts_pmf.monetization_liveops import MonetizationLiveOpsStore


class MonetizationLiveOpsTests(unittest.TestCase):
    def test_battle_pass_cadence_is_8_weeks(self) -> None:
        store = MonetizationLiveOpsStore()
        current = store.current_battle_pass("p1")
        self.assertEqual(current["season"]["durationWeeks"], 8)
        self.assertEqual(current["currencyModel"], "single_premium_currency")

    def test_free_track_claim_without_premium_purchase(self) -> None:
        store = MonetizationLiveOpsStore()
        claim = store.claim_battle_pass(
            player_id="p1",
            tier=3,
            track="free",
            earned_xp=2000,
            skill_objective_xp=100,
            premium_owned=False,
        )
        self.assertTrue(claim["claimed"])
        self.assertEqual(claim["track"], "free")

    def test_premium_track_requires_premium_ownership(self) -> None:
        store = MonetizationLiveOpsStore()
        claim = store.claim_battle_pass(
            player_id="p2",
            tier=2,
            track="premium",
            earned_xp=2000,
            premium_owned=False,
        )
        self.assertFalse(claim["claimed"])
        self.assertEqual(claim["reason"], "premium_required")

    def test_every_store_offer_is_cosmetic_non_gameplay(self) -> None:
        store = MonetizationLiveOpsStore()
        offers = store.store_offers()["offers"]
        for offer in offers:
            validation = inspect_monetization_item(
                MonetizationItem(
                    item_id=offer["offerId"],
                    item_type=offer["cosmeticType"],
                )
            )
            self.assertTrue(validation.allowed, f"offer must remain ranked-safe cosmetic: {offer['offerId']}")

    def test_blocked_offer_records_integrity_event(self) -> None:
        store = MonetizationLiveOpsStore()
        store._offers.append(  # noqa: SLF001
            StoreOffer(
                offerId="offer_illegal_stat_mod",
                cosmeticType="stat_modifier",
                factionScope="global",
                price=100,
                rarity="common",
                rotationWindow="2026-W08",
            )
        )
        purchase = store.purchase_offer(
            player_id="p3",
            offer_id="offer_illegal_stat_mod",
            quantity=1,
        )
        self.assertFalse(purchase["purchased"])
        self.assertEqual(purchase["reason"], "blocked_item_type")
        events = store.integrity_events()
        self.assertGreaterEqual(len(events), 1)
        self.assertEqual(events[-1]["violationType"], "blocked_item_type")


if __name__ == "__main__":
    unittest.main()

