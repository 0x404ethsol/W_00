import unittest

from rts_pmf.clutch_economy import EconomyState, request_emergency_loan
from rts_pmf.pacing import match_length_within_guardrail


class GuardrailTests(unittest.TestCase):
    def test_match_length_guardrail(self) -> None:
        self.assertTrue(match_length_within_guardrail(18))
        self.assertTrue(match_length_within_guardrail(24))
        self.assertFalse(match_length_within_guardrail(12))
        self.assertFalse(match_length_within_guardrail(29))

    def test_clutch_economy_loan_cap(self) -> None:
        state = EconomyState(resources=100, income_per_minute=400)
        denied = request_emergency_loan(state, 500)
        self.assertFalse(denied.approved)
        approved = request_emergency_loan(state, 250)
        self.assertTrue(approved.approved)
        self.assertGreater(state.debt, approved.granted_amount)


if __name__ == "__main__":
    unittest.main()
