import unittest

from rts_pmf.doctrine import validate_ranked_safe_mutator
from rts_pmf.economy import MonetizationItem, validate_monetization_item


class EconomyIntegrityTests(unittest.TestCase):
    def test_cosmetic_item_allowed(self) -> None:
        item = MonetizationItem(item_id="skin_01", item_type="unit_skin")
        self.assertTrue(validate_monetization_item(item))

    def test_stat_boost_item_rejected(self) -> None:
        item = MonetizationItem(
            item_id="boost_01",
            item_type="stat_modifier",
            modifies_stats=True,
        )
        self.assertFalse(validate_monetization_item(item))

    def test_matchmaking_advantage_token_rejected(self) -> None:
        item = MonetizationItem(
            item_id="queue_skip_01",
            item_type="matchmaking_advantage_token",
            modifies_matchmaking=True,
        )
        self.assertFalse(validate_monetization_item(item))

    def test_ranked_safe_mutator_guard(self) -> None:
        self.assertTrue(validate_ranked_safe_mutator("dust_front"))
        self.assertFalse(validate_ranked_safe_mutator("unknown_mutator"))


if __name__ == "__main__":
    unittest.main()
